"""Connected node sensor for a TP-Link Deco client."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription

from custom_components.tplink_deco.device import TpLinkDecoClientDevice


class TpLinkDecoClientNodeSensor(TpLinkDecoClientDevice, SensorEntity):
    """Sensor for the name of the Deco node a client is connected to."""

    entity_description = SensorEntityDescription(
        key="node",
        translation_key="node",
        icon="mdi:router-wireless",
    )

    async def async_added_to_hass(self) -> None:
        """Also update the state when the node of the clients is read."""
        await super().async_added_to_hass()
        node_coordinator = (
            self.coordinator.config_entry.runtime_data.client_node_coordinator
        )
        self.async_on_remove(
            node_coordinator.async_add_listener(self.async_write_ha_state)
        )

    @property
    def unique_id(self) -> str:
        """Return the unique entity ID."""
        return f"{self._client_mac}_node"

    @property
    def native_value(self) -> str | None:
        """Return the node name, or None while offline or not known yet."""
        client = self.client
        if client is None or not client.online:
            return None
        runtime_data = self.coordinator.config_entry.runtime_data
        node_mac = runtime_data.client_node_coordinator.data.get(self._client_mac)
        node = next(
            (n for n in self.coordinator.data.nodes if n.mac == node_mac),
            None,
        )
        if node is None:
            return None
        return node.custom_nickname or node.nickname or node.mac
