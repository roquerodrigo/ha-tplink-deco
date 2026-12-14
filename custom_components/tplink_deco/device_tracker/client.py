"""Device tracker for a TP-Link Deco client."""

from __future__ import annotations

from homeassistant.components.device_tracker import ScannerEntity, SourceType

from custom_components.tplink_deco.device import TpLinkDecoClientDevice


class TpLinkDecoClientTracker(TpLinkDecoClientDevice, ScannerEntity):
    """Device tracker for a client connected to the TP-Link Deco network."""

    _attr_name = None

    @property
    def source_type(self) -> SourceType:
        """Return the device tracker source type."""
        return SourceType.ROUTER

    @property
    def unique_id(self) -> str:
        """Return the unique entity ID."""
        return f"{self._client_mac}_tracker"

    @property
    def available(self) -> bool:
        """Return True as long as the coordinator is working, even when offline."""
        return self.coordinator.last_update_success

    @property
    def is_connected(self) -> bool:
        """Return whether the router currently reports the client as online."""
        client = self.client
        return client is not None and client.online

    @property
    def ip_address(self) -> str | None:
        """Return the client IP address."""
        client = self.client
        return client.ip if client else None

    @property
    def mac_address(self) -> str:
        """Return the client MAC address."""
        return self._client_mac
