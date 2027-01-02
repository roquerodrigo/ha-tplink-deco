"""Base entity of a client that needs the protocol of the app."""

from typing import TYPE_CHECKING

from .client_entity import TpLinkDecoClientEntity

if TYPE_CHECKING:
    from tplink_deco_api import ClientLink

    from ..coordinators import TpLinkDecoAppCoordinator, TpLinkDecoSnapshotCoordinator


class TpLinkDecoClientAppEntity(TpLinkDecoClientEntity):
    """Entity of a client that follows both what the mesh and the app report."""

    def __init__(
        self,
        coordinator: TpLinkDecoSnapshotCoordinator,
        app_coordinator: TpLinkDecoAppCoordinator,
        mac: str,
    ) -> None:
        """Initialize the entity of the client with a MAC address."""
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
        """Return whether both connections answer and list the client."""
        return super().available and self._app_coordinator.last_update_success

    @property
    def link(self) -> ClientLink | None:
        """Return how the client is connected, or ``None`` when the app omits it."""
        links = self._app_coordinator.data.client_links or ()
        return next((link for link in links if link.mac == self._mac), None)
