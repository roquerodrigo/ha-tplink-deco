"""Switch for the IoT network on the 2.4 GHz band of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoIotBand2gSwitch(TpLinkDecoAppDevice, SwitchEntity):
    """Broadcasts the IoT network on the 2.4 GHz band, or stops it."""

    entity_description = SwitchEntityDescription(
        key="iot_band_2g",
        translation_key="iot_band_2g",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:home-automation",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has an IoT network on this band."""
        network = snapshot.iot_network
        return network is not None and network.band2_4 is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether the IoT network uses this band."""
        network = self.app_data.iot_network if self.app_data else None
        return network.band2_4 if network else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Broadcast the IoT network on this band."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_iot_network(band2_4=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Stop the IoT network on this band."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_iot_network(band2_4=False)
        )
