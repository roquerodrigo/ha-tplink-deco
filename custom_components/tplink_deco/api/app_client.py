"""Wrapper around ``DecoAppClient``, the SDK's client for the Deco app protocol."""

from __future__ import annotations

from threading import Lock
from typing import TYPE_CHECKING

from tplink_deco_api import DecoAppClient
from tplink_deco_api.exceptions import (
    ApiError,
    AuthenticationError,
    DecoError,
    TransportError,
)

from custom_components.tplink_deco.const import DEFAULT_TIMEOUT_SECONDS, LOGGER

from .app_snapshot import TpLinkDecoAppSnapshot
from .errors import (
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
    TpLinkDecoApiClientError,
)

if TYPE_CHECKING:
    from collections.abc import Callable


class TpLinkDecoAppApiClient:
    """
    Read and change the settings the Deco app manages over TMP.

    Logs in with the TP-Link ID that owns the mesh. The router drops an idle
    TMP session within seconds and the phone app competes for it, so every
    call opens its own session and closes it.
    """

    def __init__(
        self,
        host: str,
        email: str,
        password: str,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        """Store the TP-Link ID credentials and the per-request timeout."""
        self._host = host
        self._email = email
        self._password = password
        self._timeout = timeout
        self._lock = Lock()

    def validate(self) -> None:
        """Log in and out, to check the TP-Link ID credentials."""
        self.execute(lambda _app: None)

    def get_snapshot(self) -> TpLinkDecoAppSnapshot:
        """Read every supported setting in one session."""
        snapshot = TpLinkDecoAppSnapshot()

        def read(app: DecoAppClient) -> None:
            snapshot.led = _optional(app.eco.get_led)
            snapshot.eco_mode = _optional(app.eco.get_eco_mode)
            snapshot.wifi_schedule = _optional(app.eco.get_wifi_schedule)
            snapshot.beamforming = _optional(app.wireless.get_beamforming)
            snapshot.ofdma = _optional(app.wireless.get_ofdma)
            snapshot.client_isolation = _optional(app.wireless.get_client_isolation)
            snapshot.coverage_type = _optional(app.wireless.get_coverage_type)
            snapshot.channel_widths = _optional(app.wireless.get_channel_widths)
            snapshot.network_quality = _optional(app.optimization.get_network_quality)
            snapshot.firmware_updates = _optional(app.firmware.get_firmware_updates)
            snapshot.auto_update = _optional(app.firmware.get_auto_update)
            snapshot.reboot_schedule = _optional(app.firmware.get_reboot_schedule)
            snapshot.qos = _optional(app.qos.get_qos)
            snapshot.antivirus = _optional(app.homeshield.get_antivirus)
            snapshot.protection = _optional(app.homeshield.get_protection)
            snapshot.upnp = _optional(app.router.get_upnp)
            snapshot.sip_alg = _optional(app.router.get_sip_alg)
            snapshot.smart_dhcp = _optional(app.router.get_smart_dhcp)
            snapshot.devices = _optional(app.mesh.get_devices)
            snapshot.client_links = _optional(app.clients.get_client_links)
            snapshot.iot_network = _optional(app.wireless.get_iot_network)

        self.execute(read)
        return snapshot

    def execute(self, action: Callable[[DecoAppClient], None]) -> None:
        """Run ``action`` against a freshly connected client, then disconnect."""
        with self._lock:
            try:
                with DecoAppClient(
                    self._host, self._email, self._password, timeout=self._timeout
                ) as app:
                    action(app)
            except (DecoError, OSError) as exception:
                raise self._wrap(exception) from exception

    def _wrap(self, exception: DecoError | OSError) -> TpLinkDecoApiClientError:
        """Map an SDK or socket failure onto this integration's hierarchy."""
        if isinstance(exception, AuthenticationError):
            return TpLinkDecoApiClientAuthenticationError(
                f"Failed to log in with the TP-Link ID: {exception}"
            )
        if isinstance(exception, TimeoutError):
            return TpLinkDecoApiClientCommunicationError(
                f"Failed to reach the router: no response within {self._timeout:g}s"
            )
        if isinstance(exception, TransportError | ApiError | OSError):
            return TpLinkDecoApiClientCommunicationError(
                f"Failed to talk to the router over TMP: {exception}"
            )
        return TpLinkDecoApiClientError(
            f"Failed to query the router over TMP: {exception}"
        )


def _optional[T](read: Callable[[], T]) -> T | None:
    """Return ``read()``, or ``None`` when the router does not offer the feature."""
    try:
        return read()
    except ApiError as exception:
        LOGGER.debug(
            "Router does not offer %s: %s", getattr(read, "__name__", read), exception
        )
        return None
