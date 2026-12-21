"""Select platform for the mesh settings and each client's preferred Deco."""

from __future__ import annotations

from typing import TYPE_CHECKING

from custom_components.tplink_deco.app_entity_registration import (
    TpLinkDecoAppEntityRegistration,
)
from custom_components.tplink_deco.client_registration_policy import (
    TpLinkDecoClientRegistrationPolicy,
)
from custom_components.tplink_deco.const import LOGGER

from .client_preferred_deco import TpLinkDecoClientPreferredDecoSelect
from .deco_coverage_type import TpLinkDecoDecoCoverageTypeSelect
from .deco_qos_mode import TpLinkDecoDecoQosModeSelect

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from custom_components.tplink_deco.data import TpLinkDecoConfigEntry

SELECTS = (
    TpLinkDecoDecoQosModeSelect,
    TpLinkDecoDecoCoverageTypeSelect,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the mesh selects, and a preferred-Deco select on every client."""
    TpLinkDecoAppEntityRegistration(entry, async_add_entities, SELECTS).register()
    if entry.runtime_data.app_coordinator is None:
        return
    coordinator = entry.runtime_data.coordinator
    client_registration_policy = TpLinkDecoClientRegistrationPolicy(hass, entry)
    known_client_macs: set[str] = set()

    def _add_new_clients() -> None:
        snapshot = coordinator.data
        new_clients = client_registration_policy.select_new(
            snapshot.clients if snapshot else [],
            known_client_macs,
        )
        if not new_clients:
            return
        known_client_macs.update(c.mac for c in new_clients)
        LOGGER.debug("Adding preferred-Deco selects for %d client(s)", len(new_clients))
        async_add_entities(
            TpLinkDecoClientPreferredDecoSelect(coordinator, client)
            for client in new_clients
        )

    _add_new_clients()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_clients))
