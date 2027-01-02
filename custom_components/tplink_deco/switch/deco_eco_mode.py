"""Eco mode switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoEcoModeSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """Eco mode, which lowers the transmit power."""

    _attr_translation_key = "eco_mode"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:leaf"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_eco_mode"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.eco_mode is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether eco mode is on."""
        eco_mode = self.coordinator.data.eco_mode
        return eco_mode.enabled if eco_mode else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(
            lambda app: app.eco.set_eco_mode(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(
            lambda app: app.eco.set_eco_mode(enabled=False)
        )
