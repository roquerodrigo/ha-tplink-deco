"""Update platform for tplink_deco."""

from typing import TYPE_CHECKING

from homeassistant.const import Platform

from ..entities import TpLinkDecoEntityAdder
from .deco_firmware import TpLinkDecoDecoFirmwareUpdate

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
    """Set up the firmware updates of the nodes."""
    TpLinkDecoEntityAdder(
        entry,
        Platform.UPDATE,
        async_add_entities,
        node_app_entities=(TpLinkDecoDecoFirmwareUpdate,),
    ).async_start()
