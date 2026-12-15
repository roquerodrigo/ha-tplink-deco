"""Button platform for the Deco app's network optimization and per-Deco actions."""

from __future__ import annotations

from typing import TYPE_CHECKING

from custom_components.tplink_deco.app_entity_registration import (
    TpLinkDecoAppEntityRegistration,
)
from custom_components.tplink_deco.const import LOGGER

from .deco_network_scan import TpLinkDecoDecoNetworkScanButton
from .deco_optimize_channels import TpLinkDecoDecoOptimizeChannelsButton
from .deco_reboot import TpLinkDecoDecoRebootButton
from .deco_wps import TpLinkDecoDecoWpsButton

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from custom_components.tplink_deco.data import TpLinkDecoConfigEntry

BUTTONS = (
    TpLinkDecoDecoNetworkScanButton,
    TpLinkDecoDecoOptimizeChannelsButton,
)


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- HA platform contract requires this parameter
    entry: TpLinkDecoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the mesh buttons, and reboot and WPS buttons on every Deco."""
    TpLinkDecoAppEntityRegistration(entry, async_add_entities, BUTTONS).register()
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
        LOGGER.debug(
            "Adding reboot and WPS buttons for %d Deco node(s)", len(new_nodes)
        )
        async_add_entities(
            entity
            for node in new_nodes
            for entity in (
                TpLinkDecoDecoRebootButton(coordinator, node),
                TpLinkDecoDecoWpsButton(coordinator, node),
            )
        )

    _add_new_nodes()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_nodes))
