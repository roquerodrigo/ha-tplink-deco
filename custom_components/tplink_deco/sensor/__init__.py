"""Sensor platform for TP-Link Deco clients and nodes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from custom_components.tplink_deco.app_entity_registration import (
    TpLinkDecoAppEntityRegistration,
)
from custom_components.tplink_deco.client_registration_policy import (
    TpLinkDecoClientRegistrationPolicy,
)
from custom_components.tplink_deco.const import LOGGER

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
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from custom_components.tplink_deco.data import TpLinkDecoConfigEntry

APP_SENSORS = (
    TpLinkDecoDecoChannelQualitySensor,
    TpLinkDecoDecoChannel2gSensor,
    TpLinkDecoDecoChannel5gSensor,
    TpLinkDecoDecoChannelWidth2gSensor,
    TpLinkDecoDecoChannelWidth5gSensor,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors for all connected clients and nodes, including new ones."""
    coordinator = entry.runtime_data.coordinator
    with_app = entry.runtime_data.app_coordinator is not None
    client_registration_policy = TpLinkDecoClientRegistrationPolicy(hass, entry)
    known_client_macs: set[str] = set()
    known_node_macs: set[str] = set()

    def _add_new_entities() -> None:
        snapshot = coordinator.data

        new_clients = client_registration_policy.select_new(
            snapshot.clients if snapshot else [],
            known_client_macs,
        )
        if new_clients:
            known_client_macs.update(c.mac for c in new_clients)
            LOGGER.debug("Adding sensors for %d new client(s)", len(new_clients))
            async_add_entities(
                entity
                for client in new_clients
                for entity in (
                    TpLinkDecoClientMacSensor(coordinator, client),
                    TpLinkDecoClientIpSensor(coordinator, client),
                    TpLinkDecoClientDownloadSensor(coordinator, client),
                    TpLinkDecoClientUploadSensor(coordinator, client),
                    TpLinkDecoClientConnectionTypeSensor(coordinator, client),
                    TpLinkDecoClientInterfaceSensor(coordinator, client),
                    *(
                        (
                            TpLinkDecoClientDecoSensor(coordinator, client),
                            TpLinkDecoClientSignalSensor(coordinator, client),
                        )
                        if with_app
                        else ()
                    ),
                )
            )

        new_nodes = [
            n
            for n in (snapshot.nodes if snapshot else [])
            if n.mac not in known_node_macs
        ]
        if new_nodes:
            known_node_macs.update(n.mac for n in new_nodes)
            LOGGER.debug("Adding sensors for %d new Deco node(s)", len(new_nodes))
            entities = []
            for node in new_nodes:
                entities.extend(
                    [
                        TpLinkDecoDecoMacSensor(coordinator, node),
                        TpLinkDecoDecoIpSensor(coordinator, node),
                    ]
                )
                if with_app:
                    entities.append(TpLinkDecoDecoNodeClientsSensor(coordinator, node))
                if node.role == "master":
                    entities.extend(
                        [
                            TpLinkDecoDecoCpuSensor(coordinator, node),
                            TpLinkDecoDecoMemorySensor(coordinator, node),
                            TpLinkDecoDecoClientsSensor(coordinator, node),
                            TpLinkDecoDecoDownloadSensor(coordinator, node),
                            TpLinkDecoDecoUploadSensor(coordinator, node),
                        ]
                    )
            async_add_entities(entities)

    _add_new_entities()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_entities))
    TpLinkDecoAppEntityRegistration(entry, async_add_entities, APP_SENSORS).register()
