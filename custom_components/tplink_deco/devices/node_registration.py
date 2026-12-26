"""Registration of the device of a node."""

from typing import TYPE_CHECKING

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo

from ..const import DOMAIN, MANUFACTURER

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from ..models import TpLinkDecoConfigEntry, TpLinkDecoNode


def register_node(
    hass: HomeAssistant, entry: TpLinkDecoConfigEntry, node: TpLinkDecoNode
) -> None:
    """
    Make sure a node has its device before any entity needs it.

    Clients are nested under a node, and the platforms add their entities
    concurrently, so nothing else guarantees that the node comes first.

    A client that joined the mesh still holds the identifier as a child device,
    which the registry refuses to share with a main device, so that one is removed
    first.
    """
    registry = dr.async_get(hass)
    client_device = registry.async_get_child_device_by_identifier(
        (DOMAIN, node.mac), entry.entry_id
    )
    if client_device is not None:
        registry.async_remove_device(client_device.id)
    registry.async_get_or_create_from_info(
        config_entry_id=entry.entry_id,
        device_info=build_node_device_info(node),
    )


def build_node_device_info(node: TpLinkDecoNode) -> DeviceInfo:
    """Describe a node for the device registry."""
    return DeviceInfo(
        connections={
            (CONNECTION_NETWORK_MAC, mac) for mac in (node.mac, *node.radio_macs)
        },
        identifiers={(DOMAIN, node.mac)},
        # Without a name, Home Assistant would use the title of the entry.
        name=node.name or "",
        model=node.model,
        sw_version=node.software_version,
        hw_version=node.hardware_version,
        manufacturer=MANUFACTURER,
    )
