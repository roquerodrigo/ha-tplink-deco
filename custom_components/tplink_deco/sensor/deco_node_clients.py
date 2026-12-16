"""Sensor for the clients attached to one TP-Link Deco node."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)

from custom_components.tplink_deco.device import TpLinkDecoDecoAppDevice


class TpLinkDecoDecoNodeClientsSensor(TpLinkDecoDecoAppDevice, SensorEntity):
    """How many online clients use this Deco."""

    entity_description = SensorEntityDescription(
        key="node_clients",
        translation_key="node_clients",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:devices",
    )

    @property
    def unique_id(self) -> str:
        """Return the unique entity ID."""
        return f"{self._node_mac}_node_clients"

    @property
    def native_value(self) -> int | None:
        """Return the number of clients attached to this Deco."""
        node = self.app_node
        links = self.app_data.client_links if self.app_data else None
        if node is None or links is None:
            return None
        return sum(1 for link in links if link.device_id == node.device_id)
