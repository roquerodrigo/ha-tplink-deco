"""2.4 GHz channel width sensor of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory, UnitOfFrequency

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot

BAND = "band2_4"


class TpLinkDecoDecoChannelWidth2gSensor(TpLinkDecoSettingEntity, SensorEntity):
    """Width of the channel of the 2.4 GHz band."""

    _attr_translation_key = "channel_width_2g"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:arrow-expand-horizontal"
    _attr_native_unit_of_measurement = UnitOfFrequency.MEGAHERTZ

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_channel_width_2g"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the band."""
        return BAND in (snapshot.channel_widths or {})

    @property
    def native_value(self) -> int | None:
        """Return the channel width in use."""
        band = (self.coordinator.data.channel_widths or {}).get(BAND)
        return band.bandwidth if band else None
