"""Description of the device of a client."""

from typing import TYPE_CHECKING, cast

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import (
    CONNECTION_NETWORK_MAC,
    ChildDeviceInfo,
    DeviceInfo,
)

from ..const import DEFAULT_LINK_CLIENTS_BY_MAC, DOMAIN

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from ..models import (
        TpLinkDecoConfigData,
        TpLinkDecoConfigEntry,
        TpLinkDecoSnapshot,
    )


def build_client_device_info(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
    snapshot: TpLinkDecoSnapshot,
    mac: str,
) -> ChildDeviceInfo | DeviceInfo:
    """
    Describe a client as a child device of its node.

    With linking by MAC address on, the client is a main device that carries its
    MAC address instead, so Home Assistant links it to the devices other
    integrations register for the same hardware. It then hangs from the node it is
    connected to through ``via_device_id``.
    """
    config = cast("TpLinkDecoConfigData", entry.data)
    client = snapshot.clients.get(mac)
    identifiers = {(DOMAIN, mac)}
    info: ChildDeviceInfo | DeviceInfo
    if config.get("link_clients_by_mac", DEFAULT_LINK_CLIENTS_BY_MAC):
        info = DeviceInfo(
            connections={(CONNECTION_NETWORK_MAC, mac)}, identifiers=identifiers
        )
        if (node_id := find_linked_node_id(hass, entry, snapshot, mac)) is not None:
            info.via_device_id = node_id
    elif (parent_id := _find_parent_id(hass, entry, snapshot, mac)) is not None:
        info = ChildDeviceInfo(identifiers=identifiers, parent_device_id=parent_id)
    else:
        info = DeviceInfo(identifiers=identifiers)
    if client is not None and mac not in snapshot.nodes:
        # Without a name, Home Assistant would use the title of the entry.
        info.name = client.name or ""
    return info


def find_linked_node_id(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
    snapshot: TpLinkDecoSnapshot,
    mac: str,
) -> str | None:
    """
    Return the device a client linked by MAC address hangs from.

    The node of a client is only known some time after the setup, or never when
    the client is offline. Until then it stays where the registry has it.
    """
    if mac in snapshot.nodes:
        return None
    registry = dr.async_get(hass)
    client = snapshot.clients.get(mac)
    if client is not None and client.node_mac is not None:
        node = registry.async_get_device_by_identifier(
            (DOMAIN, client.node_mac), entry.entry_id
        )
        if node is not None:
            return node.id
    device = registry.async_get_device_by_identifier((DOMAIN, mac), entry.entry_id)
    if device is not None and device.via_device_id is not None:
        return device.via_device_id
    return _find_master_device_id(hass, entry, snapshot, mac)


def _find_parent_id(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
    snapshot: TpLinkDecoSnapshot,
    mac: str,
) -> str | None:
    """
    Return the device to nest a client under.

    The device registry refuses to move a child device, so a client stays under
    the node it was first nested under when the mesh elects another master.
    """
    child = dr.async_get(hass).async_get_child_device_by_identifier(
        (DOMAIN, mac), entry.entry_id
    )
    if child is not None:
        return child.parent_device_id
    return _find_master_device_id(hass, entry, snapshot, mac)


def _find_master_device_id(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
    snapshot: TpLinkDecoSnapshot,
    mac: str,
) -> str | None:
    """Return the device of the main node, unless the client is a node."""
    node = snapshot.master
    if node is None or mac in snapshot.nodes:
        return None
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, node.mac), entry.entry_id
    )
    return device.id if device else None
