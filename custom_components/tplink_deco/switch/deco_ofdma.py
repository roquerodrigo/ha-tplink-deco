"""OFDMA switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoOfdmaSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """OFDMA of the radios."""

    _attr_translation_key = "ofdma"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:wifi-cog"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_ofdma"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.ofdma is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether OFDMA is on."""
        ofdma = self.coordinator.data.ofdma
        return ofdma.enabled if ofdma else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_ofdma(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_ofdma(enabled=False)
        )
