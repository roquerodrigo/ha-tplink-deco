"""Interface sensor of a client."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from ..const import INTERFACES
from ..entities import TpLinkDecoClientEntity

OPTIONS = list(INTERFACES)


class TpLinkDecoClientInterfaceSensor(TpLinkDecoClientEntity, SensorEntity):
    """Network of the mesh a client is connected to."""

    _attr_translation_key = "interface"
    _attr_icon = "mdi:lan"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = OPTIONS

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_interface"

    @property
    def native_value(self) -> str | None:
        """Return the network, or ``None`` for an unknown one."""
        return self.client.interface if self.client else None
