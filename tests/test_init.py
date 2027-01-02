import dataclasses
import importlib
from datetime import timedelta

import pytest
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.helpers import device_registry as dr

from custom_components.tplink_deco import PLATFORMS, async_remove_config_entry_device
from custom_components.tplink_deco.const import DOMAIN
from custom_components.tplink_deco.devices import find_device

from .conftest import USER_INPUT
from .router import (
    MASTER_MAC,
    PHONE_MAC,
    PRINTER_MAC,
    SATELLITE_MAC,
    TOKEN,
    http_status,
)


async def test_setup_signs_in_once(router, loaded_entry):
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert router.logins == 1
    # The performance takes three seconds, so the setup does not wait for it.
    assert router.reads == [
        "get_client_list",
        "get_device_list",
        "get_client_list",
        "get_device_list",
        "get_performance",
    ]


async def test_unload_leaves_nobody_listening(hass, loaded_entry):
    coordinator = loaded_entry.runtime_data.coordinator
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert loaded_entry.state is ConfigEntryState.NOT_LOADED
    assert not coordinator._listeners


@pytest.mark.parametrize("platform", PLATFORMS)
def test_home_assistant_does_not_queue_the_entities(platform):
    """They only read, or run commands the client already runs one by one."""
    module = importlib.import_module(f"custom_components.{DOMAIN}.{platform}")
    assert module.PARALLEL_UPDATES == 0


async def test_the_polling_fields_reach_the_router(hass, router, config_entry):
    hass.config_entries.async_update_entry(
        config_entry, data={**USER_INPUT, "scan_interval": 90.0, "timeout": 45.0}
    )
    await hass.config_entries.async_setup(config_entry.entry_id)
    coordinator = config_entry.runtime_data.coordinator
    assert coordinator.update_interval == timedelta(seconds=90)
    assert router.timeouts == [45]


async def test_setup_recovers_when_the_router_is_back(hass, router, config_entry):
    router.failures["get_client_list"] = http_status(500)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY
    assert "HTTP 500" in config_entry.reason
    assert TOKEN not in config_entry.reason
    router.failures.clear()
    await hass.config_entries.async_reload(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.LOADED


async def test_setup_starts_reauth_when_the_credentials_are_rejected(
    hass, router, config_entry
):
    hass.config_entries.async_update_entry(
        config_entry, data={**USER_INPUT, "password": "wrong"}
    )
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    assert config_entry.reason == "The router rejected the username or the password"
    [flow] = hass.config_entries.flow.async_progress()
    assert flow["context"]["source"] == SOURCE_REAUTH


async def test_a_reload_waits_for_the_snapshot_in_flight(hass, router, loaded_entry):
    """Otherwise the old client signs in after the new one, and ends its session."""
    router.logins = 0
    router.was_asked.clear()
    router.may_answer.clear()
    poll = hass.async_create_task(loaded_entry.runtime_data.coordinator.async_refresh())
    assert await hass.async_add_executor_job(router.was_asked.wait, 5)
    reload = hass.async_create_task(
        hass.config_entries.async_reload(loaded_entry.entry_id)
    )
    for _ in range(20):
        await hass.async_add_executor_job(lambda: None)
    assert router.logins == 0
    router.may_answer.set()
    assert await reload
    await poll
    await hass.async_block_till_done(wait_background_tasks=True)
    assert router.logins == 1
    assert router.most_reads_at_once == 1


async def _can_remove(hass, entry, mac) -> bool:
    device = find_device(hass, entry.entry_id, mac)
    return await async_remove_config_entry_device(hass, entry, device)


async def test_only_what_is_gone_can_be_removed(
    hass, freezer, router, loaded_entry, poll
):
    router.clients[1] = dataclasses.replace(router.clients[1], online=True)
    await poll()
    for mac in (PHONE_MAC, PRINTER_MAC, MASTER_MAC, SATELLITE_MAC):
        assert not await _can_remove(hass, loaded_entry, mac)

    router.clients[0] = dataclasses.replace(router.clients[0], online=False)
    router.clients.pop()
    router.nodes.pop()
    freezer.tick(601)
    await poll()
    for mac in (PHONE_MAC, PRINTER_MAC, SATELLITE_MAC):
        assert await _can_remove(hass, loaded_entry, mac)
    assert not await _can_remove(hass, loaded_entry, MASTER_MAC)


@pytest.mark.parametrize("identifiers", [{(DOMAIN, "unknown")}, {("other", PHONE_MAC)}])
async def test_a_device_nobody_provides_can_be_removed(hass, loaded_entry, identifiers):
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=loaded_entry.entry_id, identifiers=identifiers
    )
    assert await async_remove_config_entry_device(hass, loaded_entry, device)


async def test_a_device_can_be_removed_while_the_entry_is_not_loaded(
    hass, loaded_entry
):
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert await _can_remove(hass, loaded_entry, PHONE_MAC)


async def test_an_entry_that_never_loaded_can_be_removed(hass, config_entry):
    assert await hass.config_entries.async_remove(config_entry.entry_id)
    assert not hass.config_entries.async_entries(DOMAIN)
