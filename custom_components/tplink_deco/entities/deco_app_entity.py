"""Base entity of a node that needs the protocol of the app."""

from typing import TYPE_CHECKING

from .deco_entity import TpLinkDecoDecoEntity

if TYPE_CHECKING:
    from tplink_deco_api import Device

    from ..coordinators import TpLinkDecoAppCoordinator, TpLinkDecoSnapshotCoordinator


class TpLinkDecoDecoAppEntity(TpLinkDecoDecoEntity):
    """Entity of one Deco that follows both what the mesh and the app report."""

    def __init__(
        self,
        coordinator: TpLinkDecoSnapshotCoordinator,
        app_coordinator: TpLinkDecoAppCoordinator,
        mac: str,
    ) -> None:
        """Initialize the entity of the node with a MAC address."""
        super().__init__(coordinator, mac)
        self._app_coordinator = app_coordinator

    async def async_added_to_hass(self) -> None:
        """Follow the app too."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self._app_coordinator.async_add_listener(self._handle_coordinator_update)
        )

    @property
    def available(self) -> bool:
        """Return whether the app lists the node, whose id every command needs."""
        return (
            super().available
            and self._app_coordinator.last_update_success
            and self.app_node is not None
        )

    @property
    def app_node(self) -> Device | None:
        """Return the node as the app lists it."""
        devices = self._app_coordinator.data.devices or ()
        return next((device for device in devices if device.mac == self._mac), None)
