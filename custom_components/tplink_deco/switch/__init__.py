"""Switch platform for tplink_deco."""

from typing import TYPE_CHECKING

from homeassistant.const import Platform

from ..entities import TpLinkDecoEntityAdder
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
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import TpLinkDecoConfigEntry

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: TpLinkDecoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switches of the clients and of the settings the model offers."""
    TpLinkDecoEntityAdder(
        entry,
        Platform.SWITCH,
        async_add_entities,
        client_app_entities=(TpLinkDecoClientMeshSwitch,),
        setting_entities=(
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
            TpLinkDecoDecoIotBand2gSwitch,
            TpLinkDecoDecoIotBand5gSwitch,
            TpLinkDecoDecoIotNetworkSwitch,
        ),
    ).async_start()
