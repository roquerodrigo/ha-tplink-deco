"""Switch platform for the mesh settings the Deco app manages."""

from __future__ import annotations

from typing import TYPE_CHECKING

from custom_components.tplink_deco.app_entity_registration import (
    TpLinkDecoAppEntityRegistration,
)
from custom_components.tplink_deco.client_registration_policy import (
    TpLinkDecoClientRegistrationPolicy,
)
from custom_components.tplink_deco.const import LOGGER

from .client_mesh import TpLinkDecoClientMeshSwitch
from .deco_antivirus import TpLinkDecoDecoAntivirusSwitch
from .deco_auto_update import TpLinkDecoDecoAutoUpdateSwitch
from .deco_beamforming import TpLinkDecoDecoBeamformingSwitch
from .deco_client_isolation import TpLinkDecoDecoClientIsolationSwitch
from .deco_eco_mode import TpLinkDecoDecoEcoModeSwitch
from .deco_intrusion_prevention import TpLinkDecoDecoIntrusionPreventionSwitch
from .deco_iot_band_2g import TpLinkDecoDecoIotBand2gSwitch
from .deco_iot_band_5g import TpLinkDecoDecoIotBand5gSwitch
from .deco_iot_network import TpLinkDecoDecoIotNetworkSwitch
from .deco_iot_protection import TpLinkDecoDecoIotProtectionSwitch
from .deco_led import TpLinkDecoDecoLedSwitch
from .deco_led_night_mode import TpLinkDecoDecoLedNightModeSwitch
from .deco_ofdma import TpLinkDecoDecoOfdmaSwitch
from .deco_reboot_schedule import TpLinkDecoDecoRebootScheduleSwitch
from .deco_sip_alg import TpLinkDecoDecoSipAlgSwitch
from .deco_smart_dhcp import TpLinkDecoDecoSmartDhcpSwitch
from .deco_upnp import TpLinkDecoDecoUpnpSwitch
from .deco_web_protection import TpLinkDecoDecoWebProtectionSwitch
from .deco_wifi_schedule import TpLinkDecoDecoWifiScheduleSwitch

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from custom_components.tplink_deco.data import TpLinkDecoConfigEntry

SWITCHES = (
    TpLinkDecoDecoLedSwitch,
    TpLinkDecoDecoLedNightModeSwitch,
    TpLinkDecoDecoEcoModeSwitch,
    TpLinkDecoDecoWifiScheduleSwitch,
    TpLinkDecoDecoBeamformingSwitch,
    TpLinkDecoDecoOfdmaSwitch,
    TpLinkDecoDecoClientIsolationSwitch,
    TpLinkDecoDecoAutoUpdateSwitch,
    TpLinkDecoDecoRebootScheduleSwitch,
    TpLinkDecoDecoAntivirusSwitch,
    TpLinkDecoDecoWebProtectionSwitch,
    TpLinkDecoDecoIotProtectionSwitch,
    TpLinkDecoDecoIntrusionPreventionSwitch,
    TpLinkDecoDecoUpnpSwitch,
    TpLinkDecoDecoSipAlgSwitch,
    TpLinkDecoDecoSmartDhcpSwitch,
    TpLinkDecoDecoIotNetworkSwitch,
    TpLinkDecoDecoIotBand2gSwitch,
    TpLinkDecoDecoIotBand5gSwitch,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the switches for the app settings, and a mesh switch on every client."""
    TpLinkDecoAppEntityRegistration(entry, async_add_entities, SWITCHES).register()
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
        LOGGER.debug("Adding mesh switches for %d client(s)", len(new_clients))
        async_add_entities(
            TpLinkDecoClientMeshSwitch(coordinator, client) for client in new_clients
        )

    _add_new_clients()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_clients))
