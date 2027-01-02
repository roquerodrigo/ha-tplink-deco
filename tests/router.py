"""Stand-in for the router, at the edge of the library that talks to it."""

import json
import threading
from contextlib import contextmanager
from dataclasses import replace
from typing import TYPE_CHECKING
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from tplink_deco_api import (
    ApiError,
    AuthenticationError,
    ClientDevice,
    Device,
    Performance,
    TransportError,
)
from tplink_deco_api.endpoints import admin_url, login_url

from .factories import make_client, make_node

if TYPE_CHECKING:
    from collections.abc import Callable, Generator

    type Failure = Callable[[str], Exception]

HOST = "192.0.2.1"
OTHER_HOST = "192.0.2.2"
USERNAME = "test-admin"
PASSWORD = "test-password"
TOKEN = "test-session-token"

MASTER_MAC = "02:00:00:00:00:A0"
SATELLITE_MAC = "02:00:00:00:00:B0"
PHONE_MAC = "02:00:00:00:00:01"
PRINTER_MAC = "02:00:00:00:00:02"
TABLET_MAC = "02:00:00:00:00:03"


def http_status(status: int) -> Failure:
    def failure(url: str) -> Exception:
        error = TransportError(f"Failed to POST {url}: HTTP {status}", status)
        error.__cause__ = HTTPError(url, status, "", {}, None)
        return error

    return failure


def unreachable(reason: OSError) -> Failure:
    def failure(url: str) -> Exception:
        error = TransportError(f"Failed to POST {url}: {reason}")
        error.__cause__ = URLError(reason)
        return error

    return failure


def broken_connection(cause: Exception) -> Failure:
    def failure(url: str) -> Exception:
        error = TransportError(f"Failed to POST {url}: {cause!r}")
        error.__cause__ = cause
        return error

    return failure


def api_error(code: int) -> Failure:
    return lambda _url: ApiError(code)


def html_page() -> Failure:
    """The library lets the error of the JSON decoder through."""

    def failure(url: str) -> Exception:
        try:
            json.loads(f"<html>{url}</html>")
        except json.JSONDecodeError as error:
            return error
        raise AssertionError

    return failure


class FakeRouter:
    """Router that keeps one session, so each login ends the previous one."""

    def __init__(self) -> None:
        self.clients: list[ClientDevice] = [
            make_client(mac=PHONE_MAC, ip="192.0.2.11", name="Phone"),
            make_client(
                mac=PRINTER_MAC,
                ip="192.0.2.12",
                name="Printer",
                connection_type="wired",
                interface="iot",
                down_speed=30,
                up_speed=10,
                online=False,
            ),
        ]
        self.nodes: list[Device] = [
            make_node(
                mac=MASTER_MAC,
                device_ip=HOST,
                nickname="Deco 1",
                bssid_2g="02:00:00:00:00:A2",
                bssid_5g="02:00:00:00:00:A5",
            ),
            make_node(
                mac=SATELLITE_MAC,
                role="slave",
                device_ip="192.0.2.3",
                nickname="Deco 2",
                bssid_2g="02:00:00:00:00:B2",
                bssid_5g="02:00:00:00:00:B5",
                bssid_sta_2g="02:00:00:00:00:A2",
                bssid_sta_5g="02:00:00:00:00:A5",
                inet_status="offline",
            ),
        ]
        # Where each client is; an online one that is not here is on the main node.
        self.attached: dict[str, str] = {}
        self.performance = Performance(cpu_usage=0.42, mem_usage=0.65)
        self.failures: dict[str, Failure] = {}
        self.rejection: Failure = http_status(403)
        self.logins = 0
        self.reads: list[str] = []
        self.hosts: list[str] = []
        self.timeouts: list[float] = []
        self.most_reads_at_once = 0
        self.may_answer = threading.Event()
        self.may_answer.set()
        self.was_asked = threading.Event()
        self.current_token: str | None = None
        self._open_reads = 0

    @contextmanager
    def on_the_network(self) -> Generator[None]:
        with patch(
            "custom_components.tplink_deco.api.client.DecoClient",
            lambda *args, **kwargs: FakeSession(self, *args, **kwargs),
        ):
            yield

    def answer[Answer](self, name: str, url: str, answer: Answer) -> Answer:
        self._open_reads += 1
        self.most_reads_at_once = max(self.most_reads_at_once, self._open_reads)
        self.was_asked.set()
        try:
            assert self.may_answer.wait(10)
            if failure := self.failures.get(name):
                raise failure(url)
            return answer
        finally:
            self._open_reads -= 1

    def clients_of(self, node: str) -> list[ClientDevice]:
        """List a node as the router does, with everyone who is not connected."""
        assert "-" in node
        mac = node.replace("-", ":")
        master = next((n.mac for n in self.nodes if n.role == "master"), None)
        return [
            client if client.online else replace(client, wire_type="unknown")
            for client in self.clients
            if not client.online or mac == self.attached.get(client.mac, master)
        ]

    def end_session(self) -> None:
        """Somebody else signed in with the same account."""
        self.current_token = None


class FakeSession:
    """Session of the library with the router."""

    def __init__(
        self,
        router: FakeRouter,
        host: str,
        username: str,
        password: str,
        timeout: float = 10.0,
    ) -> None:
        self._router = router
        self._host = host
        self._credentials = (username, password)
        self._token: str | None = None
        router.hosts.append(host)
        router.timeouts.append(timeout)

    def login(self) -> None:
        self._router.logins += 1
        self._router.answer("login", login_url(self._host, "login"), None)
        if self._credentials != (USERNAME, PASSWORD):
            message = "Failed to login: missing stok in response"
            raise AuthenticationError(message)
        self._token = f"{TOKEN}-{self._router.logins}"
        self._router.current_token = self._token

    def get_client_list(self, deco_mac: str = "default") -> list[ClientDevice]:
        if deco_mac == "default":
            return self._read("get_client_list", list(self._router.clients))
        return self._read(f"clients of {deco_mac}", self._router.clients_of(deco_mac))

    def get_device_list(self) -> list[Device]:
        return self._read("get_device_list", list(self._router.nodes))

    def get_performance(self) -> Performance:
        return self._read("get_performance", self._router.performance)

    def _read[Answer](self, name: str, answer: Answer) -> Answer:
        assert self._token is not None
        url = admin_url(self._host, self._token, "admin/test", name)
        self._router.reads.append(name)
        if self._token != self._router.current_token:
            raise self._router.rejection(url)
        return self._router.answer(name, url, answer)
