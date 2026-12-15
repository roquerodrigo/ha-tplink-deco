"""Switch platform for the mesh settings the Deco app manages."""

from __future__ import annotations

from typing import TYPE_CHECKING

from custom_components.tplink_deco.app_entity_registration import (
    TpLinkDecoAppEntityRegistration,
)

from .deco_antivirus import TpLinkDecoDecoAntivirusSwitch
from .deco_auto_update import TpLinkDecoDecoAutoUpdateSwitch
from .deco_beamforming import TpLinkDecoDecoBeamformingSwitch
from .deco_client_isolation import TpLinkDecoDecoClientIsolationSwitch
from .deco_eco_mode import TpLinkDecoDecoEcoModeSwitch
from .deco_intrusion_prevention import TpLinkDecoDecoIntrusionPreventionSwitch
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
)


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- HA platform contract requires this parameter
    entry: TpLinkDecoConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add a switch for every app setting the router offers."""
    TpLinkDecoAppEntityRegistration(entry, async_add_entities, SWITCHES).register()
