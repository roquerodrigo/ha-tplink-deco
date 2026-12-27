"""Connected Deco sensor of a client."""

from homeassistant.components.sensor import SensorEntity

from ..entities import TpLinkDecoClientEntity


class TpLinkDecoClientNodeSensor(TpLinkDecoClientEntity, SensorEntity):
    """Name of the node a client is connected to."""

    _attr_translation_key = "node"
    _attr_icon = "mdi:router-wireless"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_node"

    @property
    def native_value(self) -> str | None:
        """Return the node, or ``None`` while it is not known or the client is away."""
        client = self.client
        if client is None or not client.is_online or client.node_mac is None:
            return None
        node = self.coordinator.data.nodes.get(client.node_mac)
        return node.name if node else None
