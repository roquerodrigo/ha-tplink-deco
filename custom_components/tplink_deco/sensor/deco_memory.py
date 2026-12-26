"""Memory usage sensor of the main node."""

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE

from ..entities import TpLinkDecoDecoEntity


class TpLinkDecoDecoMemorySensor(TpLinkDecoDecoEntity, SensorEntity):
    """Memory usage of the main node."""

    _attr_translation_key = "mem_usage"
    _attr_icon = "mdi:memory"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_mem_usage"

    @property
    def available(self) -> bool:
        """Return whether the router gave its performance, which some never do."""
        return super().available and self.coordinator.data.performance is not None

    @property
    def native_value(self) -> float | None:
        """Return the memory usage."""
        performance = self.coordinator.data.performance
        return performance.memory_percent if performance else None
