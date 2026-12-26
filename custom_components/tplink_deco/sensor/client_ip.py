"""IP address sensor of a client."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoClientEntity


class TpLinkDecoClientIpSensor(TpLinkDecoClientEntity, SensorEntity):
    """IP address of a client."""

    _attr_translation_key = "ip"
    _attr_icon = "mdi:ip-network"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_ip"

    @property
    def native_value(self) -> str | None:
        """Return the IP address."""
        return self.client.ip if self.client else None
