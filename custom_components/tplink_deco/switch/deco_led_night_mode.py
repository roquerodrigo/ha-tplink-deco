"""Switch for the LEDs' night mode of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoLedNightModeSwitch(TpLinkDecoAppDevice, SwitchEntity):
    """Turns the LEDs' night mode on or off."""

    entity_description = SwitchEntityDescription(
        key="led_night_mode",
        translation_key="led_night_mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:weather-night",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router offers this setting."""
        return snapshot.led is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether the LEDs dim at night."""
        value = self.app_data.led if self.app_data else None
        return None if value is None else value.night_mode

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn the setting on."""
        await self.coordinator.async_execute(
            lambda app: app.eco.set_led(night_mode=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn the setting off."""
        await self.coordinator.async_execute(
            lambda app: app.eco.set_led(night_mode=False)
        )
