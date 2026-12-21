"""Switch for the IoT network of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoIotNetworkSwitch(TpLinkDecoAppDevice, SwitchEntity):
    """
    Turns the separate Wi-Fi network for smart-home devices on or off.

    Turning it on uses 2.4 GHz, the band smart-home devices speak, as the app
    does; the band switches pick other bands. Turning it off stops every band.
    """

    entity_description = SwitchEntityDescription(
        key="iot_network",
        translation_key="iot_network",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:home-automation",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router has an IoT network."""
        return snapshot.iot_network is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether any band broadcasts the IoT network."""
        network = self.app_data.iot_network if self.app_data else None
        return network.enabled if network else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Broadcast the IoT network on 2.4 GHz."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_iot_network(band2_4=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Stop the IoT network on every band."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_iot_network(band2_4=False, band5=False)
        )
