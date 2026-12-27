"""Sensor platform for tplink_deco."""

from typing import TYPE_CHECKING

from homeassistant.const import Platform

from ..entities import TpLinkDecoEntityAdder
from .client_connection_type import TpLinkDecoClientConnectionTypeSensor
from .client_deco import TpLinkDecoClientDecoSensor
from .client_download import TpLinkDecoClientDownloadSensor
from .client_interface import TpLinkDecoClientInterfaceSensor
from .client_ip import TpLinkDecoClientIpSensor
from .client_mac import TpLinkDecoClientMacSensor
from .client_signal import TpLinkDecoClientSignalSensor
from .client_upload import TpLinkDecoClientUploadSensor
from .deco_channel_2g import TpLinkDecoDecoChannel2gSensor
from .deco_channel_5g import TpLinkDecoDecoChannel5gSensor
from .deco_channel_quality import TpLinkDecoDecoChannelQualitySensor
from .deco_channel_width_2g import TpLinkDecoDecoChannelWidth2gSensor
from .deco_channel_width_5g import TpLinkDecoDecoChannelWidth5gSensor
from .deco_clients import TpLinkDecoDecoClientsSensor
from .deco_cpu import TpLinkDecoDecoCpuSensor
from .deco_download import TpLinkDecoDecoDownloadSensor
from .deco_ip import TpLinkDecoDecoIpSensor
from .deco_mac import TpLinkDecoDecoMacSensor
from .deco_memory import TpLinkDecoDecoMemorySensor
from .deco_node_clients import TpLinkDecoDecoNodeClientsSensor
from .deco_upload import TpLinkDecoDecoUploadSensor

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
    """Set up the sensors of the clients, the nodes and the settings of the mesh."""
    TpLinkDecoEntityAdder(
        entry,
        Platform.SENSOR,
        async_add_entities,
        client_entities=(
            TpLinkDecoClientMacSensor,
            TpLinkDecoClientIpSensor,
            TpLinkDecoClientDownloadSensor,
            TpLinkDecoClientUploadSensor,
            TpLinkDecoClientConnectionTypeSensor,
            TpLinkDecoClientInterfaceSensor,
        ),
        node_entities=(TpLinkDecoDecoMacSensor, TpLinkDecoDecoIpSensor),
        master_entities=(
            TpLinkDecoDecoCpuSensor,
            TpLinkDecoDecoMemorySensor,
            TpLinkDecoDecoClientsSensor,
            TpLinkDecoDecoDownloadSensor,
            TpLinkDecoDecoUploadSensor,
        ),
        client_app_entities=(
            TpLinkDecoClientDecoSensor,
            TpLinkDecoClientSignalSensor,
        ),
        node_app_entities=(TpLinkDecoDecoNodeClientsSensor,),
        setting_entities=(
            TpLinkDecoDecoChannelQualitySensor,
            TpLinkDecoDecoChannel2gSensor,
            TpLinkDecoDecoChannelWidth2gSensor,
            TpLinkDecoDecoChannel5gSensor,
            TpLinkDecoDecoChannelWidth5gSensor,
        ),
    ).async_start()
