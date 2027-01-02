"""Reboot button of a node."""

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoDecoAppEntity


class TpLinkDecoDecoRebootButton(TpLinkDecoDecoAppEntity, ButtonEntity):
    """
    Reboot of one node.

    The main node takes the whole mesh down while it restarts.
    """

    _attr_translation_key = "reboot"
    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_reboot"

    async def async_press(self) -> None:
        """Reboot the node."""
        if (node := self.app_node) is not None:
            await self._app_coordinator.async_execute(
                lambda app: app.mesh.reboot([node.device_id])
            )
