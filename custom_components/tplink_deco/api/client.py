"""TP-Link Deco API client wrapper."""

from __future__ import annotations

from threading import Lock
from typing import TYPE_CHECKING

from tplink_deco_api import DecoClient
from tplink_deco_api.exceptions import (
    ApiError,
    AuthenticationError,
    DecoError,
    TransportError,
)

from custom_components.tplink_deco.const import DEFAULT_TIMEOUT_SECONDS, LOGGER

from .errors import (
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
    TpLinkDecoApiClientError,
)
from .snapshot import TpLinkDecoSnapshot

if TYPE_CHECKING:
    from collections.abc import Callable

    from tplink_deco_api import ClientDevice

SESSION_REJECTED_STATUS_CODES = frozenset({401, 403})
NODE_OFFLINE_GROUP_STATUS = "disconnected"
DISCONNECTED_WIRE_TYPE = "unknown"


class TpLinkDecoApiClient:
    """TP-Link Deco API client."""

    def __init__(
        self,
        host: str,
        username: str,
        password: str,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        """Store credentials and the timeout applied to each router request."""
        self._host = host
        self._username = username
        self._password = password
        self._timeout = timeout
        self._session: DecoClient | None = None
        self._lock = Lock()

    def get_snapshot(self, *, include_performance: bool = True) -> TpLinkDecoSnapshot:
        """
        Fetch clients, nodes and performance over a single reused session.

        The router only keeps one session per account, so logging in on every
        poll both costs a full handshake and kicks the user out of the Deco
        app. The session is kept open across polls and only renewed once the
        router rejects it.

        The performance endpoint samples the router's CPU for about three
        seconds before answering, so ``include_performance=False`` skips it
        when the caller cannot wait. Reading it concurrently with the other
        calls is not an option: the router would measure its own load from
        serving them.
        """
        with self._lock:
            return self._call(
                lambda session: self._fetch(
                    session, include_performance=include_performance
                )
            )

    def get_clients_by_node(self) -> dict[str, frozenset[str]]:
        """
        Return the MAC addresses of the clients connected to each online node.

        ``access_host`` does not tell nodes apart on every model (a BE65
        reports ``1`` for all clients), so the client list is read node by
        node. The router expects the node's MAC address exactly as it reports
        it, hyphens included, while the SDK normalizes it to colons; the raw
        device list is read for that reason.

        Every answer also carries the same list of known but disconnected
        clients, whatever the node. They have an unknown wire type and are left
        out, otherwise each of them would appear connected to all nodes.

        The lock is released between nodes so that a regular poll never waits
        for the whole mesh to be read.
        """
        with self._lock:
            router_macs = self._call(_read_online_node_macs)
        clients_by_node: dict[str, frozenset[str]] = {}
        for router_mac in router_macs:
            with self._lock:
                clients = self._call(_client_list_reader(router_mac))
            clients_by_node[_normalize_mac(router_mac)] = frozenset(
                client.mac
                for client in clients
                if client.wire_type != DISCONNECTED_WIRE_TYPE
            )
        return clients_by_node

    def _call[T](self, read: Callable[[DecoClient], T]) -> T:
        """Run a read and map its failures, dropping the session they broke."""
        try:
            return self._call_reusing_session(read)
        except (DecoError, OSError) as exception:
            self._session = None
            raise self._wrap(exception) from exception

    def _call_reusing_session[T](self, read: Callable[[DecoClient], T]) -> T:
        """Read over the open session, logging in again if it was rejected."""
        session = self._session
        if session is None:
            return read(self._login())
        try:
            return read(session)
        except DecoError as exception:
            if not _is_session_rejected(exception):
                raise
            LOGGER.debug("Router rejected the open session, logging in again")
            return read(self._login())

    def _login(self) -> DecoClient:
        """Open a router session and keep it for the following fetches."""
        session = DecoClient(
            self._host,
            self._username,
            self._password,
            timeout=self._timeout,
        )
        session.login()
        self._session = session
        return session

    @staticmethod
    def _fetch(session: DecoClient, *, include_performance: bool) -> TpLinkDecoSnapshot:
        """Read clients, nodes and, when asked, performance through an open session."""
        return TpLinkDecoSnapshot(
            clients=session.get_client_list(),
            nodes=session.get_device_list(),
            performance=session.get_performance() if include_performance else None,
        )

    def _wrap(self, exception: DecoError | OSError) -> TpLinkDecoApiClientError:
        """Map an SDK or socket failure onto this integration's hierarchy."""
        if isinstance(exception, AuthenticationError):
            return TpLinkDecoApiClientAuthenticationError(
                "Failed to authenticate with the router: invalid credentials"
            )
        if isinstance(exception, TimeoutError):
            return TpLinkDecoApiClientCommunicationError(
                f"Failed to reach the router: no response within {self._timeout:g}s"
            )
        if isinstance(exception, TransportError | ApiError | OSError):
            return TpLinkDecoApiClientCommunicationError(
                f"Failed to communicate with the router: {exception}"
            )
        return TpLinkDecoApiClientError(f"Failed to query the router: {exception}")


def _is_session_rejected(exception: DecoError) -> bool:
    """Tell a router-side session drop apart from a genuine failure."""
    if isinstance(exception, TransportError):
        return exception.status_code in SESSION_REJECTED_STATUS_CODES
    return isinstance(exception, AuthenticationError | ApiError)


def _read_online_node_macs(session: DecoClient) -> list[str]:
    """Return the MAC addresses of the online nodes as the router writes them."""
    result = session.request("admin/device", "device_list", {"operation": "read"})
    nodes = result.get("device_list")
    if not isinstance(nodes, list):
        return []
    return [
        mac
        for node in nodes
        if isinstance(node, dict)
        and node.get("group_status") != NODE_OFFLINE_GROUP_STATUS
        and isinstance(mac := node.get("mac"), str)
        and mac
    ]


def _client_list_reader(node_mac: str) -> Callable[[DecoClient], list[ClientDevice]]:
    """Return a read of the clients listed by one node."""

    def read(session: DecoClient) -> list[ClientDevice]:
        return session.get_client_list(node_mac)

    return read


def _normalize_mac(mac: str) -> str:
    """Return a MAC address in the format the SDK gives nodes and clients."""
    return mac.replace("-", ":").upper()
