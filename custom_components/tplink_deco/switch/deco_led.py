"""LED switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoLedSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """LEDs of every Deco."""

    _attr_translation_key = "led"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:led-on"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_led"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.led is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether the LEDs are on."""
        led = self.coordinator.data.led
        return led.enabled if led else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(lambda app: app.eco.set_led(enabled=True))

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(lambda app: app.eco.set_led(enabled=False))
