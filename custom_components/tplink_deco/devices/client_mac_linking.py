"""Replacement of nested clients by devices that carry their MAC address."""

from typing import TYPE_CHECKING, cast

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC

from ..const import DEFAULT_LINK_CLIENTS_BY_MAC, LOGGER
from .lookup import macs_of

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from ..models import TpLinkDecoConfigData, TpLinkDecoConfigEntry


class TpLinkDecoClientMacLinking:
    """
    Prepare the client devices for linking by MAC address.

    Home Assistant links devices of different integrations that share a MAC
    address, such as a bulb seen by both the Deco and its own integration. A
    child device carries no MAC address and is never linked, so with the
    option on every client must be a main device. The registry converts a
    main device into a child device, but not back, so each nested client is
    replaced here before the platforms add their entities. The registry
    restores the removed device, so the new one keeps its id, name, area,
    labels and disabled state, and the entities move to it with their ids.
    Turning the option off needs nothing, as the registry nests the client
    again when its entities are added.
    """

    def __init__(self, hass: HomeAssistant, entry: TpLinkDecoConfigEntry) -> None:
        """Initialize the linking for one config entry."""
        self._hass = hass
        self._entry = entry

    def prepare(self) -> None:
        """Replace every nested client device when the option is on."""
        config = cast("TpLinkDecoConfigData", self._entry.data)
        if not config.get("link_clients_by_mac", DEFAULT_LINK_CLIENTS_BY_MAC):
            return
        registry = dr.async_get(self._hass)
        for child in dr.async_child_entries_for_config_entry(
            registry, self._entry.entry_id
        ):
            self._unnest(registry, child)

    def _unnest(self, registry: dr.DeviceRegistry, child: dr.ChildDeviceEntry) -> None:
        LOGGER.debug("Unnesting a client to link it by MAC address")
        entities = er.async_get(self._hass)
        entity_ids = [
            entity.entity_id
            for entity in er.async_entries_for_device(
                entities, child.id, include_disabled_entities=True
            )
        ]
        for entity_id in entity_ids:
            entities.async_update_entity(entity_id, device_id=None)
        registry.async_remove_device(child.id)
        device = registry.async_get_or_create(
            config_entry_id=self._entry.entry_id,
            connections={(CONNECTION_NETWORK_MAC, mac) for mac in macs_of(child)},
            identifiers=set(child.identifiers),
            name=child.name,
            via_device_id=child.parent_device_id,
        )
        for entity_id in entity_ids:
            entities.async_update_entity(entity_id, device_id=device.id)
