"""Button platform for tplink_deco."""

from typing import TYPE_CHECKING

from homeassistant.const import Platform

from ..entities import TpLinkDecoEntityAdder
from .deco_network_scan import TpLinkDecoDecoNetworkScanButton
from .deco_optimize_channels import TpLinkDecoDecoOptimizeChannelsButton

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
    """Set up the buttons of the optimization, when the model offers it."""
    TpLinkDecoEntityAdder(
        entry,
        Platform.BUTTON,
        async_add_entities,
        setting_entities=(
            TpLinkDecoDecoNetworkScanButton,
            TpLinkDecoDecoOptimizeChannelsButton,
        ),
    ).async_start()
