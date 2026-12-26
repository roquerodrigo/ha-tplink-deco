"""Base entity of a client."""

from typing import TYPE_CHECKING

from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..const import ATTRIBUTION
from ..coordinators import TpLinkDecoSnapshotCoordinator
from ..devices import build_client_device_info

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import ChildDeviceInfo, DeviceInfo

    from ..models import TpLinkDecoClient


class TpLinkDecoClientEntity(CoordinatorEntity[TpLinkDecoSnapshotCoordinator]):
    """Entity of a device connected to the mesh."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(self, coordinator: TpLinkDecoSnapshotCoordinator, mac: str) -> None:
        """Initialize the entity of the client with a MAC address."""
        super().__init__(coordinator)
        self._mac = mac

    @property
    def device_info(self) -> ChildDeviceInfo | DeviceInfo:
        """Return the device of the client."""
        return build_client_device_info(
            self.coordinator.hass,
            self.coordinator.config_entry,
            self.coordinator.data,
            self._mac,
        )

    @property
    def available(self) -> bool:
        """Return whether the router still lists the client."""
        return super().available and self.client is not None

    @property
    def client(self) -> TpLinkDecoClient | None:
        """Return the client, or ``None`` once the router stops listing it."""
        return self.coordinator.data.clients.get(self._mac)
