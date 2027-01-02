"""The entities of the settings, which come from the protocol of the app."""

from homeassistant.helpers import entity_registry as er
from tplink_deco_api import TransportError

from custom_components.tplink_deco.devices import find_device

from ..router import MASTER_MAC, http_status


async def test_without_a_tplink_id_there_are_none(loaded_entry, entity_id):
    assert entity_id("switch", MASTER_MAC, "led") is None


async def test_they_belong_to_the_main_node(hass, app_entry, entity_id):
    entity = er.async_get(hass).async_get(entity_id("switch", MASTER_MAC, "led"))
    device = find_device(hass, app_entry.entry_id, MASTER_MAC)
    assert entity.device_id == device.id
    assert device.name == "Deco 1"


async def test_a_setting_offered_later_is_added_once(
    app_router, set_up_app, config_entry, entity_id, caplog
):
    app_router.withdraw("router.get_upnp")
    await set_up_app()
    assert entity_id("switch", MASTER_MAC, "upnp") is None
    coordinator = config_entry.runtime_data.app_coordinator
    for answer in (True, False):
        app_router.answers["router.get_upnp"] = answer
        await coordinator.async_refresh()
        await coordinator.hass.async_block_till_done()
        assert entity_id("switch", MASTER_MAC, "upnp")
    assert "does not generate unique IDs" not in caplog.text


async def test_each_connection_fails_on_its_own(
    hass, router, app_router, app_entry, poll_app, entity_id
):
    switch = entity_id("switch", MASTER_MAC, "led")
    address = entity_id("sensor", MASTER_MAC, "ip")
    router.failures["get_client_list"] = http_status(500)
    await app_entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(address).state == "unavailable"
    assert hass.states.get(switch).state == "on"

    router.failures.clear()
    app_router.login_failure = TransportError("down")
    await app_entry.runtime_data.coordinator.async_refresh()
    await poll_app()
    assert hass.states.get(address).state == "192.0.2.1"
    assert hass.states.get(switch).state == "unavailable"
