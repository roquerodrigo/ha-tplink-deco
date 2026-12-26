"""Base entity of a node."""

from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..const import ATTRIBUTION, DOMAIN
from ..coordinators import TpLinkDecoSnapshotCoordinator
from ..devices import build_node_device_info

if TYPE_CHECKING:
    from ..models import TpLinkDecoNode


class TpLinkDecoDecoEntity(CoordinatorEntity[TpLinkDecoSnapshotCoordinator]):
    """Entity of one Deco of the mesh."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(self, coordinator: TpLinkDecoSnapshotCoordinator, mac: str) -> None:
        """Initialize the entity of the node with a MAC address."""
        super().__init__(coordinator)
        self._mac = mac

    @property
    def device_info(self) -> DeviceInfo:
        """Return the device of the node."""
        if self.node is None:
            return DeviceInfo(identifiers={(DOMAIN, self._mac)})
        return build_node_device_info(self.node)

    @property
    def available(self) -> bool:
        """Return whether the router still lists the node."""
        return super().available and self.node is not None

    @property
    def node(self) -> TpLinkDecoNode | None:
        """Return the node, or ``None`` once the router stops listing it."""
        return self.coordinator.data.nodes.get(self._mac)
