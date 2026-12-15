"""Button that opens a WPS window on one TP-Link Deco node."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoDecoAppDevice


class TpLinkDecoDecoWpsButton(TpLinkDecoDecoAppDevice, ButtonEntity):
    """Lets a device join through WPS on this Deco for the next two minutes."""

    entity_description = ButtonEntityDescription(
        key="wps",
        translation_key="wps",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:wifi-plus",
    )

    @property
    def unique_id(self) -> str:
        """Return the unique entity ID."""
        return f"{self._node_mac}_wps"

    async def async_press(self) -> None:
        """Start WPS on the Deco."""
        node = self.app_node
        if node is not None:
            device_id = node.device_id
            await self.async_execute(lambda app: app.wireless.start_wps([device_id]))
