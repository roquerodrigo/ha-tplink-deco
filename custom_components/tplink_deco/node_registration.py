"""Registration of the Deco mesh nodes in the device registry."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers import device_registry as dr

from .const import DOMAIN
from .device import build_deco_device_info

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from tplink_deco_api import Device

    from .data import TpLinkDecoConfigEntry


class TpLinkDecoNodeRegistration:
    """
    Create the device entry of every mesh node up front.

    Client devices are child devices of a node, which needs the node's registry
    entry to exist before the client is registered. Platforms add their entities
    concurrently, so no ordering between them guarantees the nodes come first;
    registering them before the platforms are forwarded does.

    A device that joined the mesh after being reported as a client still holds
    the node's identifier as a child device, which the registry refuses to
    share with a main device, so that child device is removed first.
    """

    def __init__(self, hass: HomeAssistant, entry: TpLinkDecoConfigEntry) -> None:
        """Initialize the registration for one config entry."""
        self._hass = hass
        self._entry = entry

    def register(self, nodes: list[Device]) -> None:
        """Ensure every node of the mesh has a device entry."""
        registry = dr.async_get(self._hass)
        for node in nodes:
            client_device = registry.async_get_child_device_by_identifier(
                (DOMAIN, node.mac),
                self._entry.entry_id,
            )
            if client_device is not None:
                registry.async_remove_device(client_device.id)
            registry.async_get_or_create_from_info(
                config_entry_id=self._entry.entry_id,
                device_info=build_deco_device_info(node, node.mac),
            )
