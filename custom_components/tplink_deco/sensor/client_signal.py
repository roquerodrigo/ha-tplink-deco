"""Signal sensor of a client."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import SIGNAL_STRENGTH_DECIBELS_MILLIWATT, EntityCategory

from ..entities import TpLinkDecoClientAppEntity


class TpLinkDecoClientSignalSensor(TpLinkDecoClientAppEntity, SensorEntity):
    """Wi-Fi signal of a client at its node, which a wired one lacks."""

    _attr_translation_key = "signal"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_signal"

    @property
    def native_value(self) -> int | None:
        """Return the signal."""
        return self.link.signal_strength if self.link else None
