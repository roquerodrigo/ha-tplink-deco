"""LED night mode switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoLedNightModeSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """Night mode of the LEDs."""

    _attr_translation_key = "led_night_mode"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:weather-night"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_led_night_mode"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.led is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether the LEDs go off at night."""
        led = self.coordinator.data.led
        return led.night_mode if led else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(
            lambda app: app.eco.set_led(night_mode=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(
            lambda app: app.eco.set_led(night_mode=False)
        )
