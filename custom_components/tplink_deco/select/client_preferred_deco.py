"""Preferred node select of a client."""

from typing import TYPE_CHECKING

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory

from ..devices import name_decos
from ..entities import TpLinkDecoClientAppEntity

if TYPE_CHECKING:
    from collections.abc import Mapping

AUTO = "auto"


class TpLinkDecoClientPreferredDecoSelect(TpLinkDecoClientAppEntity, SelectEntity):
    """Node a client is pinned to, unless the mesh chooses."""

    _attr_translation_key = "preferred_deco"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:access-point-check"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_preferred_deco"

    @property
    def options(self) -> list[str]:
        """Return the names of the nodes, after the choice of the mesh."""
        return [AUTO, *self.deco_names.values()]

    @property
    def current_option(self) -> str | None:
        """Return the preferred node."""
        if self.link is None:
            return None
        if self.link.preferred_device_id is None:
            return AUTO
        return self.deco_names.get(self.link.preferred_device_id)

    @property
    def deco_names(self) -> Mapping[str, str]:
        """Return the name of each node by its device id."""
        return name_decos(self._app_coordinator.data.devices or ())

    async def async_select_option(self, option: str) -> None:
        """Pin the client to a node, or let the mesh choose."""
        ids = {name: device_id for device_id, name in self.deco_names.items()}
        # Home Assistant only takes one of the options, so the others are a node.
        device_id = None if option == AUTO else ids[option]
        await self._app_coordinator.async_execute(
            lambda app: app.clients.set_preferred_deco(self._mac, device_id)
        )
