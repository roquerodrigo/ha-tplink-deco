"""Device tracker platform for tplink_deco."""

from typing import TYPE_CHECKING

from homeassistant.const import Platform

from ..entities import TpLinkDecoEntityAdder
from .client import TpLinkDecoClientTracker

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
    """Set up the trackers of the clients, and of the ones to come."""
    TpLinkDecoEntityAdder(
        entry,
        Platform.DEVICE_TRACKER,
        async_add_entities,
        client_entities=(TpLinkDecoClientTracker,),
    ).async_start()
