"""Synchronization of the device registry with the router."""

from typing import TYPE_CHECKING

from homeassistant.helpers import device_registry as dr

from ..const import DOMAIN, LOGGER
from .lookup import find_device
from .node_registration import register_node

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from ..models import (
        TpLinkDecoClient,
        TpLinkDecoConfigEntry,
        TpLinkDecoNode,
        TpLinkDecoSnapshot,
    )


class TpLinkDecoDeviceRegistrySync:
    """
    Keep the devices in line with what the router reports.

    Home Assistant reads ``device_info`` only when an entity is added, so a client
    or node renamed in the Deco app, or a node whose firmware was updated, would
    otherwise keep the old description until the entry is reloaded. Only the name
    of the integration changes; one the user gave keeps taking precedence.

    A node that joins the mesh gets its device here, before the platforms add its
    entities. The devices of the clients are left to the platforms, which know
    whether the user removed them.
    """

    def __init__(self, hass: HomeAssistant, entry: TpLinkDecoConfigEntry) -> None:
        """Initialize the synchronization of one config entry."""
        self._hass = hass
        self._entry = entry

    def sync(self, snapshot: TpLinkDecoSnapshot) -> None:
        """Bring the devices of a snapshot up to date."""
        registry = dr.async_get(self._hass)
        for mac, client in snapshot.clients.items():
            if mac not in snapshot.nodes:
                self._sync_client(registry, client)
        for node in snapshot.nodes.values():
            self._sync_node(registry, node)

    def _sync_client(
        self, registry: dr.DeviceRegistry, client: TpLinkDecoClient
    ) -> None:
        device = find_device(self._hass, self._entry.entry_id, client.mac)
        if device is None or client.name in (None, device.name):
            return
        LOGGER.debug("Renaming a client the router calls by another name")
        if isinstance(device, dr.ChildDeviceEntry):
            registry.async_update_child_device(device.id, name=client.name)
        else:
            registry.async_update_device(device.id, name=client.name)

    def _sync_node(self, registry: dr.DeviceRegistry, node: TpLinkDecoNode) -> None:
        device = registry.async_get_device_by_identifier(
            (DOMAIN, node.mac), self._entry.entry_id
        )
        if device is None:
            register_node(self._hass, self._entry, node)
            return
        registry.async_update_device(
            device.id,
            name=node.name or device.name,
            model=node.model,
            sw_version=node.software_version,
            hw_version=node.hardware_version,
        )
