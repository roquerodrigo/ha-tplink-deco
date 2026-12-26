"""Lookup of the devices by the MAC address of what they stand for."""

from typing import TYPE_CHECKING

from homeassistant.helpers import device_registry as dr

from ..const import DOMAIN

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def find_device(
    hass: HomeAssistant, entry_id: str, mac: str
) -> dr.AnyDeviceEntry | None:
    """Return the device of a client or node, nested under another or not."""
    registry = dr.async_get(hass)
    identifier = (DOMAIN, mac)
    return registry.async_get_child_device_by_identifier(
        identifier, entry_id
    ) or registry.async_get_device_by_identifier(identifier, entry_id)


def macs_of(device: dr.AnyDeviceEntry) -> frozenset[str]:
    """Return the MAC addresses this integration knows a device by."""
    return frozenset(mac for domain, mac in device.identifiers if domain == DOMAIN)
