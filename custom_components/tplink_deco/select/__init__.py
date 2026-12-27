"""Select platform for tplink_deco."""

from typing import TYPE_CHECKING

from homeassistant.const import Platform

from ..entities import TpLinkDecoEntityAdder
from .client_preferred_deco import TpLinkDecoClientPreferredDecoSelect
from .deco_coverage_type import TpLinkDecoDecoCoverageTypeSelect
from .deco_qos_mode import TpLinkDecoDecoQosModeSelect

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import TpLinkDecoConfigEntry

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: TpLinkDecoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the selects of the clients and of the settings the model offers."""
    TpLinkDecoEntityAdder(
        entry,
        Platform.SELECT,
        async_add_entities,
        client_app_entities=(TpLinkDecoClientPreferredDecoSelect,),
        setting_entities=(
            TpLinkDecoDecoQosModeSelect,
            TpLinkDecoDecoCoverageTypeSelect,
        ),
    ).async_start()
