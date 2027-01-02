import dataclasses

import pytest
from tplink_deco_api import ApiError, IotNetwork

from ..app_router import NOT_OFFERED
from ..router import MASTER_MAC, SATELLITE_MAC

# What each switch shows, and the call of the library that changes it.
SWITCHES = {
    "led": ("on", "eco.set_led", "enabled"),
    "led_night_mode": ("off", "eco.set_led", "night_mode"),
    "eco_mode": ("on", "eco.set_eco_mode", "enabled"),
    "wifi_schedule": ("off", "eco.set_wifi_schedule", "enabled"),
    "beamforming": ("on", "wireless.set_beamforming", "enabled"),
    "ofdma": ("off", "wireless.set_ofdma", "enabled"),
    "client_isolation": ("off", "wireless.set_client_isolation", "enabled"),
    "auto_update": ("on", "firmware.set_auto_update", "enabled"),
    "reboot_schedule": ("off", "firmware.set_reboot_schedule", "enabled"),
    "antivirus": ("off", "homeshield.set_antivirus", "enabled"),
    "web_protection": ("on", "homeshield.set_protection", "web_protection"),
    "iot_protection": ("off", "homeshield.set_protection", "iot_protection"),
    "intrusion_prevention": (
        "on",
        "homeshield.set_protection",
        "intrusion_prevention",
    ),
    "upnp": ("on", "router.set_upnp", "enabled"),
    "sip_alg": ("off", "router.set_sip_alg", "enabled"),
    "smart_dhcp": ("on", "router.set_smart_dhcp", "enabled"),
    "iot_band_2g": ("on", "wireless.set_iot_network", "band2_4"),
    "iot_band_5g": ("off", "wireless.set_iot_network", "band5"),
}


async def _turn(hass, entity_id, state) -> None:
    await hass.services.async_call(
        "switch", f"turn_{state}", {"entity_id": entity_id}, blocking=True
    )


def _setter(app_router, path):
    service, method = path.split(".")
    return getattr(getattr(app_router.app, service), method)


@pytest.mark.parametrize("key", SWITCHES)
async def test_a_switch_shows_and_changes_only_its_setting(
    hass, app_router, app_entry, entity_id, key
):
    state, path, keyword = SWITCHES[key]
    entity = entity_id("switch", MASTER_MAC, key)
    assert hass.states.get(entity).state == state
    setter = _setter(app_router, path)
    for turn, value in (("on", True), ("off", False)):
        setter.reset_mock()
        await _turn(hass, entity, turn)
        setter.assert_called_once_with(**{keyword: value})


async def test_the_iot_network_starts_on_its_usual_band_and_stops_on_all(
    hass, app_router, app_entry, entity_id
):
    entity = entity_id("switch", MASTER_MAC, "iot_network")
    setter = app_router.app.wireless.set_iot_network
    assert hass.states.get(entity).state == "on"
    await _turn(hass, entity, "off")
    setter.assert_called_once_with(band2_4=False, band5=False)
    setter.reset_mock()
    await _turn(hass, entity, "on")
    setter.assert_called_once_with(band2_4=True)


async def test_a_change_is_read_back(hass, app_router, app_entry, entity_id):
    entity = entity_id("switch", MASTER_MAC, "led")
    app_router.answers["eco.get_led"] = dataclasses.replace(
        app_router.answers["eco.get_led"], enabled=False
    )
    await _turn(hass, entity, "off")
    assert hass.states.get(entity).state == "off"


async def test_a_refused_change_leaves_the_switch(
    hass, app_router, app_entry, entity_id
):
    entity = entity_id("switch", MASTER_MAC, "upnp")
    app_router.app.router.set_upnp.side_effect = ApiError(-1)
    with pytest.raises(Exception, match="error code -1"):
        await _turn(hass, entity, "off")
    assert hass.states.get(entity).state == "on"


async def test_a_setting_the_router_stops_giving_is_unknown(
    hass, app_router, poll_app, entity_id
):
    app_router.withdraw()
    await poll_app()
    states = {
        key: hass.states.get(entity_id("switch", MASTER_MAC, key)).state
        for key in (*SWITCHES, "iot_network")
    }
    assert set(states.values()) == {"unknown"}


async def test_the_settings_are_of_the_main_node_alone(app_entry, entity_id):
    assert entity_id("switch", MASTER_MAC, "led")
    assert entity_id("switch", SATELLITE_MAC, "led") is None


@pytest.mark.parametrize(
    ("answer", "keys"),
    [
        (NOT_OFFERED, set()),
        (
            IotNetwork(band2_4=True, band5=None, band5_2=None, band6=None),
            {"iot_network", "iot_band_2g"},
        ),
    ],
)
async def test_a_band_the_model_lacks_has_no_switch(
    hass, app_router, config_entry, entity_id, set_up_app, answer, keys
):
    app_router.answers["wireless.get_iot_network"] = answer
    await set_up_app()
    found = {
        key
        for key in ("iot_network", "iot_band_2g", "iot_band_5g")
        if entity_id("switch", MASTER_MAC, key)
    }
    assert found == keys
