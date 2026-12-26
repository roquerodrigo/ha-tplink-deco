"""Internet binary sensor of a node."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from ..entities import TpLinkDecoDecoEntity


class TpLinkDecoDecoInternetBinarySensor(TpLinkDecoDecoEntity, BinarySensorEntity):
    """Whether a node reaches the internet."""

    _attr_translation_key = "internet"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_internet"

    @property
    def is_on(self) -> bool | None:
        """Return whether the node reaches the internet."""
        return self.node.has_internet if self.node else None
