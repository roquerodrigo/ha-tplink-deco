"""Online clients sensor of the main node."""

from homeassistant.components.sensor import SensorEntity, SensorStateClass

from ..entities import TpLinkDecoDecoEntity


class TpLinkDecoDecoClientsSensor(TpLinkDecoDecoEntity, SensorEntity):
    """How many clients are connected to the mesh."""

    _attr_translation_key = "clients_online"
    _attr_icon = "mdi:account-multiple"
    _attr_state_class = SensorStateClass.TOTAL

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_clients_online"

    @property
    def native_value(self) -> int:
        """Return the number of clients that are online."""
        return self.coordinator.data.online_clients
