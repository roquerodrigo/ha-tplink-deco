"""MAC address sensor of a node."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoDecoEntity


class TpLinkDecoDecoMacSensor(TpLinkDecoDecoEntity, SensorEntity):
    """MAC address of a node."""

    _attr_translation_key = "mac"
    _attr_icon = "mdi:identifier"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_mac"

    @property
    def native_value(self) -> str | None:
        """Return the MAC address."""
        return self.node.mac if self.node else None
