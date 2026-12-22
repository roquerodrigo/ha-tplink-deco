"""Links client devices to the node they are connected to."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers import device_registry as dr

from .const import DOMAIN, LOGGER

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import TpLinkDecoConfigEntry


class TpLinkDecoClientNodeLinking:
    """
    Keep ``via_device_id`` of the client devices on their current node.

    Only main devices, which clients are when linked by MAC address, can move
    between nodes. The registry refuses to reparent a child device, so nested
    clients stay under the node they were created in.
    """

    def __init__(self, hass: HomeAssistant, entry: TpLinkDecoConfigEntry) -> None:
        """Initialize the linking for one config entry."""
        self._hass = hass
        self._entry = entry

    def sync(self, client_nodes: dict[str, str]) -> None:
        """Move every client device to the node it is connected to."""
        registry = dr.async_get(self._hass)
        entry_id = self._entry.entry_id
        snapshot = self._entry.runtime_data.coordinator.data
        node_macs = {node.mac for node in snapshot.nodes}
        for client_mac, node_mac in client_nodes.items():
            if client_mac in node_macs:
                continue
            client = registry.async_get_device_by_identifier(
                (DOMAIN, client_mac), entry_id
            )
            node = registry.async_get_device_by_identifier((DOMAIN, node_mac), entry_id)
            if client is None or node is None or client.via_device_id == node.id:
                continue
            LOGGER.debug("Moving client %s to node %s", client_mac, node_mac)
            registry.async_update_device(client.id, via_device_id=node.id)
