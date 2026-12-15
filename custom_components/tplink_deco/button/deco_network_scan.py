"""Button that starts the Deco app's network optimization (scan step)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoNetworkScanButton(TpLinkDecoAppDevice, ButtonEntity):
    """Scans the air around the mesh for interference."""

    entity_description = ButtonEntityDescription(
        key="network_scan",
        translation_key="network_scan",
        icon="mdi:radar",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router offers the network-quality scan."""
        return snapshot.network_quality is not None

    async def async_press(self) -> None:
        """Send the command to the router."""
        await self.coordinator.async_execute(
            lambda app: app.optimization.start_quality_scan()
        )
