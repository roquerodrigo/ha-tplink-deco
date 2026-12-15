"""Select platform for the mesh settings the Deco app manages."""

from __future__ import annotations

from typing import TYPE_CHECKING

from custom_components.tplink_deco.app_entity_registration import (
    TpLinkDecoAppEntityRegistration,
)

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
    hass: HomeAssistant,  # noqa: ARG001 -- HA platform contract requires this parameter
    entry: TpLinkDecoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add an entity for every app setting the router offers."""
    TpLinkDecoAppEntityRegistration(entry, async_add_entities, SELECTS).register()
