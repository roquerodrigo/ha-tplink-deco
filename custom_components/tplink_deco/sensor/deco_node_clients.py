"""Connected clients sensor of a node."""

from homeassistant.components.sensor import SensorEntity, SensorStateClass

from ..entities import TpLinkDecoDecoAppEntity


class TpLinkDecoDecoNodeClientsSensor(TpLinkDecoDecoAppEntity, SensorEntity):
    """How many clients are connected to one node."""

    _attr_translation_key = "node_clients"
    _attr_icon = "mdi:devices"
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_node_clients"

    @property
    def native_value(self) -> int | None:
        """Return the number of clients."""
        node, links = self.app_node, self._app_coordinator.data.client_links
        if node is None or links is None:
            return None
        return sum(link.device_id == node.device_id for link in links)
