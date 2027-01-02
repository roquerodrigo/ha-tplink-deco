"""Mesh roaming switch of a client."""

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoClientAppEntity


class TpLinkDecoClientMeshSwitch(TpLinkDecoClientAppEntity, SwitchEntity):
    """Whether a client may move between nodes or stays on the one it joined."""

    _attr_translation_key = "client_mesh"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:access-point-network"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_client_mesh"

    @property
    def is_on(self) -> bool | None:
        """Return whether the client may move."""
        return self.client.can_roam if self.client else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Let the client move."""
        await self._async_set(can_roam=True)

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Keep the client on its node."""
        await self._async_set(can_roam=False)

    async def _async_set(self, *, can_roam: bool) -> None:
        """Change it over the app and read it back from the list of clients."""
        await self._app_coordinator.async_execute(
            lambda app: app.clients.set_client_mesh(self._mac, enabled=can_roam)
        )
        await self.coordinator.async_request_refresh()
