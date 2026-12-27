"""Beamforming switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoBeamformingSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """Beamforming of the radios."""

    _attr_translation_key = "beamforming"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:access-point"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_beamforming"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.beamforming is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether beamforming is on."""
        return self.coordinator.data.beamforming

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_beamforming(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_beamforming(enabled=False)
        )
