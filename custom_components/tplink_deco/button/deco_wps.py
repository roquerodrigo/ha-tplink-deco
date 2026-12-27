"""WPS button of a node."""

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoDecoAppEntity


class TpLinkDecoDecoWpsButton(TpLinkDecoDecoAppEntity, ButtonEntity):
    """WPS of one node, which lets a device join for two minutes."""

    _attr_translation_key = "wps"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:wifi-plus"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_wps"

    async def async_press(self) -> None:
        """Start WPS on the node."""
        if (node := self.app_node) is not None:
            await self._app_coordinator.async_execute(
                lambda app: app.wireless.start_wps([node.device_id])
            )
