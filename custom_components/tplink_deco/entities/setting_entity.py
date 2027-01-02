"""Base entity of a setting of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..const import ATTRIBUTION, DOMAIN
from ..coordinators import TpLinkDecoAppCoordinator

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoSettingEntity(CoordinatorEntity[TpLinkDecoAppCoordinator]):
    """
    Entity of a setting the Deco app manages for the whole mesh.

    It belongs to the main node, whose device the setup registers.
    """

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(self, coordinator: TpLinkDecoAppCoordinator, mac: str) -> None:
        """Initialize the entity on the main node, which has a MAC address."""
        super().__init__(coordinator)
        self._mac = mac

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        raise NotImplementedError

    @property
    def device_info(self) -> DeviceInfo:
        """Return the device of the main node."""
        return DeviceInfo(identifiers={(DOMAIN, self._mac)})
