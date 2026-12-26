"""Total download speed sensor of the main node."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfDataRate

from ..entities import TpLinkDecoDecoEntity


class TpLinkDecoDecoDownloadSensor(TpLinkDecoDecoEntity, SensorEntity):
    """Download speed of the whole mesh."""

    _attr_translation_key = "total_download"
    _attr_icon = "mdi:download-network"
    _attr_device_class = SensorDeviceClass.DATA_RATE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfDataRate.KILOBITS_PER_SECOND
    _attr_suggested_unit_of_measurement = UnitOfDataRate.KILOBITS_PER_SECOND

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_total_download"

    @property
    def native_value(self) -> int:
        """Return the download speed of every client together."""
        return self.coordinator.data.download_kbps
