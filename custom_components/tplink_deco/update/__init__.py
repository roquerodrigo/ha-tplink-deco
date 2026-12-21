"""Update platform for the firmware of each TP-Link Deco node."""

from __future__ import annotations

from typing import TYPE_CHECKING

from custom_components.tplink_deco.const import LOGGER

from .deco_firmware import TpLinkDecoDecoFirmwareUpdate

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from custom_components.tplink_deco.data import TpLinkDecoConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- HA platform contract requires this parameter
    entry: TpLinkDecoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add a firmware update entity on every Deco when a TP-Link ID is set."""
    if entry.runtime_data.app_coordinator is None:
        return
    coordinator = entry.runtime_data.coordinator
    known_node_macs: set[str] = set()

    def _add_new_nodes() -> None:
        snapshot = coordinator.data
        new_nodes = [
            n
            for n in (snapshot.nodes if snapshot else [])
            if n.mac not in known_node_macs
        ]
        if not new_nodes:
            return
        known_node_macs.update(n.mac for n in new_nodes)
        LOGGER.debug("Adding firmware updates for %d Deco node(s)", len(new_nodes))
        async_add_entities(
            TpLinkDecoDecoFirmwareUpdate(coordinator, node) for node in new_nodes
        )

    _add_new_nodes()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_nodes))
