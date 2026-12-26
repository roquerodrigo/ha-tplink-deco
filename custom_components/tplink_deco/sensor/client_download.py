"""Download speed sensor of a client."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfDataRate

from ..entities import TpLinkDecoClientEntity


class TpLinkDecoClientDownloadSensor(TpLinkDecoClientEntity, SensorEntity):
    """Download speed of a client."""

    _attr_translation_key = "download"
    _attr_icon = "mdi:download"
    _attr_device_class = SensorDeviceClass.DATA_RATE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfDataRate.KILOBITS_PER_SECOND
    _attr_suggested_unit_of_measurement = UnitOfDataRate.KILOBITS_PER_SECOND

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_download"

    @property
    def native_value(self) -> int | None:
        """Return the average download speed."""
        return self.client.download_kbps if self.client else None
