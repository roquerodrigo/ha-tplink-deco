"""Binary sensor platform for tplink_deco."""

from typing import TYPE_CHECKING

from homeassistant.const import Platform

from ..entities import TpLinkDecoEntityAdder
from .client_connected import TpLinkDecoClientConnectedBinarySensor
from .deco_internet import TpLinkDecoDecoInternetBinarySensor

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
    """Set up the binary sensors of the clients and nodes, and of the ones to come."""
    TpLinkDecoEntityAdder(
        entry,
        Platform.BINARY_SENSOR,
        async_add_entities,
        client_entities=(TpLinkDecoClientConnectedBinarySensor,),
        node_entities=(TpLinkDecoDecoInternetBinarySensor,),
    ).async_start()
