"""Button that reboots one TP-Link Deco node."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.button import (
    ButtonDeviceClass,
    ButtonEntity,
    ButtonEntityDescription,
)
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoDecoAppDevice

if TYPE_CHECKING:
    from tplink_deco_api import DecoAppClient


class TpLinkDecoDecoRebootButton(TpLinkDecoDecoAppDevice, ButtonEntity):
    """
    Reboots this Deco only.

    Rebooting the main Deco takes the whole mesh offline while it restarts.
    """

    entity_description = ButtonEntityDescription(
        key="reboot",
        translation_key="reboot",
        device_class=ButtonDeviceClass.RESTART,
        entity_category=EntityCategory.CONFIG,
    )

    @property
    def unique_id(self) -> str:
        """Return the unique entity ID."""
        return f"{self._node_mac}_reboot"

    async def async_press(self) -> None:
        """Reboot the Deco."""
        node = self.app_node
        if node is not None:
            device_id = node.device_id

            def reboot(app: DecoAppClient) -> None:
                app.mesh.reboot([device_id])

            await self.async_execute(reboot)
