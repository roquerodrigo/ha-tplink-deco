"""2.4 GHz channel sensor of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot

BAND = "band2_4"


class TpLinkDecoDecoChannel2gSensor(TpLinkDecoSettingEntity, SensorEntity):
    """Channel of the 2.4 GHz band."""

    _attr_translation_key = "channel_2g"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:wifi"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_channel_2g"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the band."""
        return BAND in (snapshot.channel_widths or {})

    @property
    def native_value(self) -> int | None:
        """Return the channel in use."""
        band = (self.coordinator.data.channel_widths or {}).get(BAND)
        return band.channel if band else None
