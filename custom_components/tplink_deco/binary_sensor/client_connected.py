"""Connected binary sensor of a client."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from ..entities import TpLinkDecoClientEntity


class TpLinkDecoClientConnectedBinarySensor(TpLinkDecoClientEntity, BinarySensorEntity):
    """Whether a client is connected right now."""

    _attr_translation_key = "connected"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_connected"

    @property
    def available(self) -> bool:
        """Return whether the router answers: a client it does not list is off."""
        return self.coordinator.last_update_success

    @property
    def is_on(self) -> bool:
        """Return whether the client is online."""
        return self.client is not None and self.client.is_online
