"""5 GHz channel sensor of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot

BAND = "band5"


class TpLinkDecoDecoChannel5gSensor(TpLinkDecoSettingEntity, SensorEntity):
    """Channel of the 5 GHz band."""

    _attr_translation_key = "channel_5g"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:wifi"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_channel_5g"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the band."""
        return BAND in (snapshot.channel_widths or {})

    @property
    def native_value(self) -> int | None:
        """Return the channel in use."""
        band = (self.coordinator.data.channel_widths or {}).get(BAND)
        return band.channel if band else None
