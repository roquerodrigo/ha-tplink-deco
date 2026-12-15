"""Button that starts the Deco app's network optimization (optimize step)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoOptimizeChannelsButton(TpLinkDecoAppDevice, ButtonEntity):
    """Moves the mesh to the channels the last scan recommended."""

    entity_description = ButtonEntityDescription(
        key="optimize_channels",
        translation_key="optimize_channels",
        icon="mdi:auto-fix",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router offers the network-quality scan."""
        return snapshot.network_quality is not None

    async def async_press(self) -> None:
        """Send the command to the router."""
        await self.coordinator.async_execute(
            lambda app: app.optimization.optimize_channels()
        )
