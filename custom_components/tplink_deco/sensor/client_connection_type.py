"""Connection type sensor of a client."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from ..const import CONNECTION_TYPES
from ..entities import TpLinkDecoClientEntity

OPTIONS = list(CONNECTION_TYPES)


class TpLinkDecoClientConnectionTypeSensor(TpLinkDecoClientEntity, SensorEntity):
    """Wi-Fi band or cable a client is connected through."""

    _attr_translation_key = "connection_type"
    _attr_icon = "mdi:wifi"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = OPTIONS

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_connection_type"

    @property
    def native_value(self) -> str | None:
        """Return the connection type, or ``None`` for an unknown one."""
        return self.client.connection_type if self.client else None
