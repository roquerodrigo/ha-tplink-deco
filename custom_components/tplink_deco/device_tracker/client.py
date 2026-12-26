"""Device tracker of a client."""

from homeassistant.components.device_tracker import ScannerEntity

from ..entities import TpLinkDecoClientEntity


class TpLinkDecoClientTracker(TpLinkDecoClientEntity, ScannerEntity):
    """Presence of a client on the mesh."""

    _attr_name = None

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_tracker"

    @property
    def available(self) -> bool:
        """Return whether the router answers: a client it does not list is away."""
        return self.coordinator.last_update_success

    @property
    def is_connected(self) -> bool:
        """Return whether the client is online."""
        return self.client is not None and self.client.is_online

    @property
    def ip_address(self) -> str | None:
        """Return the IP address of the client."""
        return self.client.ip if self.client else None

    @property
    def mac_address(self) -> str:
        """Return the MAC address of the client."""
        return self._mac
