"""Tests for the switches backed by the Deco app protocol (TMP)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from tplink_deco_api import (
    AutoUpdate,
    EcoMode,
    IotNetwork,
    LedSettings,
    OfdmaSettings,
    ProtectionSettings,
    RebootSchedule,
    WifiSchedule,
)

from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot
from custom_components.tplink_deco.switch.deco_antivirus import (
    TpLinkDecoDecoAntivirusSwitch,
)
from custom_components.tplink_deco.switch.deco_auto_update import (
    TpLinkDecoDecoAutoUpdateSwitch,
)
from custom_components.tplink_deco.switch.deco_beamforming import (
    TpLinkDecoDecoBeamformingSwitch,
)
from custom_components.tplink_deco.switch.deco_client_isolation import (
    TpLinkDecoDecoClientIsolationSwitch,
)
from custom_components.tplink_deco.switch.deco_eco_mode import (
    TpLinkDecoDecoEcoModeSwitch,
)
from custom_components.tplink_deco.switch.deco_intrusion_prevention import (
    TpLinkDecoDecoIntrusionPreventionSwitch,
)
from custom_components.tplink_deco.switch.deco_iot_band_2g import (
    TpLinkDecoDecoIotBand2gSwitch,
)
from custom_components.tplink_deco.switch.deco_iot_band_5g import (
    TpLinkDecoDecoIotBand5gSwitch,
)
from custom_components.tplink_deco.switch.deco_iot_network import (
    TpLinkDecoDecoIotNetworkSwitch,
)
from custom_components.tplink_deco.switch.deco_iot_protection import (
    TpLinkDecoDecoIotProtectionSwitch,
)
from custom_components.tplink_deco.switch.deco_led import TpLinkDecoDecoLedSwitch
from custom_components.tplink_deco.switch.deco_led_night_mode import (
    TpLinkDecoDecoLedNightModeSwitch,
)
from custom_components.tplink_deco.switch.deco_ofdma import TpLinkDecoDecoOfdmaSwitch
from custom_components.tplink_deco.switch.deco_reboot_schedule import (
    TpLinkDecoDecoRebootScheduleSwitch,
)
from custom_components.tplink_deco.switch.deco_sip_alg import TpLinkDecoDecoSipAlgSwitch
from custom_components.tplink_deco.switch.deco_smart_dhcp import (
    TpLinkDecoDecoSmartDhcpSwitch,
)
from custom_components.tplink_deco.switch.deco_upnp import TpLinkDecoDecoUpnpSwitch
from custom_components.tplink_deco.switch.deco_web_protection import (
    TpLinkDecoDecoWebProtectionSwitch,
)
from custom_components.tplink_deco.switch.deco_wifi_schedule import (
    TpLinkDecoDecoWifiScheduleSwitch,
)

NODE_MAC = "11:22:33:44:55:66"

SNAPSHOT = TpLinkDecoAppSnapshot(
    led=LedSettings(enabled=True, night_mode=False, night_start=0, night_end=0),
    eco_mode=EcoMode(
        enabled=True,
        configured=True,
        power_type="normal_power",
        schedule_mode="all_day",
        start=0,
        end=0,
        eco_mode_minutes=0,
        led_control_minutes=0,
        wifi_schedule_minutes=0,
    ),
    wifi_schedule=WifiSchedule(
        enabled=False, configured=True, start=0, end=420, include_band2_4=False
    ),
    beamforming=True,
    ofdma=OfdmaSettings(enabled=False, mode="ofdma_mumimo"),
    client_isolation=False,
    auto_update=AutoUpdate(enabled=True, start=120, end=240),
    reboot_schedule=RebootSchedule(enabled=False, mode="every_week", time=240, day=5),
    antivirus=False,
    protection=ProtectionSettings(
        web_protection=True, iot_protection=False, intrusion_prevention=True
    ),
    upnp=True,
    sip_alg=False,
    smart_dhcp=True,
    iot_network=IotNetwork(band2_4=True, band5=False, band5_2=None, band6=None),
)

# class, key, expected is_on, service attribute, setter, keyword sent
CASES = [
    (TpLinkDecoDecoLedSwitch, "led", True, "eco", "set_led", "enabled"),
    (
        TpLinkDecoDecoLedNightModeSwitch,
        "led_night_mode",
        False,
        "eco",
        "set_led",
        "night_mode",
    ),
    (TpLinkDecoDecoEcoModeSwitch, "eco_mode", True, "eco", "set_eco_mode", "enabled"),
    (
        TpLinkDecoDecoWifiScheduleSwitch,
        "wifi_schedule",
        False,
        "eco",
        "set_wifi_schedule",
        "enabled",
    ),
    (
        TpLinkDecoDecoBeamformingSwitch,
        "beamforming",
        True,
        "wireless",
        "set_beamforming",
        "enabled",
    ),
    (TpLinkDecoDecoOfdmaSwitch, "ofdma", False, "wireless", "set_ofdma", "enabled"),
    (
        TpLinkDecoDecoClientIsolationSwitch,
        "client_isolation",
        False,
        "wireless",
        "set_client_isolation",
        "enabled",
    ),
    (
        TpLinkDecoDecoAutoUpdateSwitch,
        "auto_update",
        True,
        "firmware",
        "set_auto_update",
        "enabled",
    ),
    (
        TpLinkDecoDecoRebootScheduleSwitch,
        "reboot_schedule",
        False,
        "firmware",
        "set_reboot_schedule",
        "enabled",
    ),
    (
        TpLinkDecoDecoAntivirusSwitch,
        "antivirus",
        False,
        "homeshield",
        "set_antivirus",
        "enabled",
    ),
    (
        TpLinkDecoDecoWebProtectionSwitch,
        "web_protection",
        True,
        "homeshield",
        "set_protection",
        "web_protection",
    ),
    (
        TpLinkDecoDecoIotProtectionSwitch,
        "iot_protection",
        False,
        "homeshield",
        "set_protection",
        "iot_protection",
    ),
    (
        TpLinkDecoDecoIntrusionPreventionSwitch,
        "intrusion_prevention",
        True,
        "homeshield",
        "set_protection",
        "intrusion_prevention",
    ),
    (TpLinkDecoDecoUpnpSwitch, "upnp", True, "router", "set_upnp", "enabled"),
    (TpLinkDecoDecoSipAlgSwitch, "sip_alg", False, "router", "set_sip_alg", "enabled"),
    (
        TpLinkDecoDecoSmartDhcpSwitch,
        "smart_dhcp",
        True,
        "router",
        "set_smart_dhcp",
        "enabled",
    ),
]


def _coordinator(snapshot: TpLinkDecoAppSnapshot | None) -> MagicMock:
    coordinator = MagicMock()
    coordinator.data = snapshot
    coordinator.last_update_success = True
    coordinator.async_execute = AsyncMock()
    return coordinator


@pytest.mark.parametrize("case", CASES)
async def test_switch_reads_and_writes(case: tuple) -> None:
    """Each switch reflects its setting and sends only that setting."""
    cls, key, is_on, service, setter, keyword = case
    coordinator = _coordinator(SNAPSHOT)
    switch = cls(coordinator, NODE_MAC)
    assert switch.unique_id == f"{NODE_MAC}_{key}"
    assert switch.translation_key == key
    assert switch.is_on is is_on
    assert switch.available is True
    assert cls.is_supported(SNAPSHOT) is True
    assert cls.is_supported(TpLinkDecoAppSnapshot()) is False

    for turn, value in ((switch.async_turn_on, True), (switch.async_turn_off, False)):
        coordinator.async_execute.reset_mock()
        await turn()
        action = coordinator.async_execute.call_args.args[0]
        app = MagicMock()
        action(app)
        sent = getattr(getattr(app, service), setter)
        sent.assert_called_once_with(**{keyword: value})


@pytest.mark.parametrize("case", CASES)
def test_switch_without_data_is_unknown(case: tuple) -> None:
    """Without data, or when the router drops a feature, the state is unknown."""
    switch = case[0](_coordinator(TpLinkDecoAppSnapshot()), NODE_MAC)
    assert switch.is_on is None
    assert _coordinator(None).data is None
    assert case[0](_coordinator(None), NODE_MAC).available is False


def test_switch_belongs_to_the_main_deco() -> None:
    """App switches attach to the main Deco's device."""
    switch = TpLinkDecoDecoLedSwitch(_coordinator(SNAPSHOT), NODE_MAC)
    assert switch.device_info is not None
    assert switch.device_info["identifiers"] == {("tplink_deco", NODE_MAC)}


async def test_iot_network_switch() -> None:
    """The IoT switch reflects any band; on uses 2.4 GHz, off stops every band."""
    coordinator = _coordinator(SNAPSHOT)
    switch = TpLinkDecoDecoIotNetworkSwitch(coordinator, NODE_MAC)
    assert switch.unique_id == f"{NODE_MAC}_iot_network"
    assert switch.is_on is True
    assert TpLinkDecoDecoIotNetworkSwitch.is_supported(SNAPSHOT)
    assert not TpLinkDecoDecoIotNetworkSwitch.is_supported(TpLinkDecoAppSnapshot())
    assert (
        TpLinkDecoDecoIotNetworkSwitch(
            _coordinator(TpLinkDecoAppSnapshot()), NODE_MAC
        ).is_on
        is None
    )
    await switch.async_turn_off()
    app = MagicMock()
    coordinator.async_execute.call_args.args[0](app)
    app.wireless.set_iot_network.assert_called_once_with(band2_4=False, band5=False)
    await switch.async_turn_on()
    app = MagicMock()
    coordinator.async_execute.call_args.args[0](app)
    app.wireless.set_iot_network.assert_called_once_with(band2_4=True)


def test_iot_band_switches_need_their_band() -> None:
    """A band switch only appears when the model has that band."""
    no_5g = TpLinkDecoAppSnapshot(
        iot_network=IotNetwork(band2_4=True, band5=None, band5_2=None, band6=None)
    )
    assert TpLinkDecoDecoIotBand2gSwitch.is_supported(no_5g)
    assert not TpLinkDecoDecoIotBand5gSwitch.is_supported(no_5g)
