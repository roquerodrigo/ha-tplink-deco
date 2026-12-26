import dataclasses
from datetime import timedelta

import pytest
from homeassistant.config_entries import SOURCE_REAUTH
from pytest_homeassistant.common import async_fire_time_changed
from tplink_deco_api import AuthenticationError

from custom_components.tplink_deco.api import TpLinkDecoApiClient
from custom_components.tplink_deco.coordinators import TpLinkDecoSnapshotCoordinator

from ..router import (
    HOST,
    PASSWORD,
    PHONE_MAC,
    PRINTER_MAC,
    SATELLITE_MAC,
    TOKEN,
    USERNAME,
    http_status,
    unreachable,
)

OFFLINE = unreachable(OSError(113, "No route to host"))
READS = ["get_client_list", "get_device_list", "get_performance"]


async def test_it_belongs_to_the_entry(hass, config_entry):
    """Within a setup, Home Assistant would fill it in from the context."""
    coordinator = TpLinkDecoSnapshotCoordinator(
        hass,
        config_entry,
        TpLinkDecoApiClient(hass, HOST, USERNAME, PASSWORD, timeout=30),
        timedelta(seconds=20),
    )
    assert coordinator.config_entry is config_entry


async def test_the_entry_polls_on_its_interval(hass, freezer, router, loaded_entry):
    router.reads.clear()
    # Home Assistant moves each poll by up to a second.
    freezer.tick(18)
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert router.reads == []
    freezer.tick(4)
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert router.reads == READS
    assert router.logins == 1


@pytest.mark.parametrize(
    ("failure", "level", "message"),
    [
        (OFFLINE, "INFO", "Failed to reach the router: No route to host"),
        (http_status(500), "ERROR", "Failed to query the router: HTTP 500"),
    ],
)
async def test_an_outage_is_logged_once_and_ends_on_the_next_poll(
    hass, router, loaded_entry, poll, caplog, failure, level, message
):
    caplog.clear()
    router.failures["get_client_list"] = failure
    for _ in range(3):
        await poll()
    assert not loaded_entry.runtime_data.coordinator.last_update_success
    [record] = [
        record
        for record in caplog.records
        if record.name.startswith("custom_components") and record.levelname != "DEBUG"
    ]
    assert record.levelname == level
    assert message in record.getMessage()
    assert TOKEN not in caplog.text

    router.failures.clear()
    await poll()
    assert loaded_entry.runtime_data.coordinator.last_update_success


async def test_rejected_credentials_ask_for_others_and_stop(
    hass, freezer, router, loaded_entry, poll, caplog
):
    router.end_session()
    router.failures["login"] = lambda _url: AuthenticationError("rejected")
    caplog.clear()
    await poll()
    [flow] = hass.config_entries.flow.async_progress()
    assert flow["context"]["source"] == SOURCE_REAUTH
    assert not [record for record in caplog.records if record.levelname == "WARNING"]
    assert [
        record.name for record in caplog.records if record.levelname == "ERROR"
    ] == ["custom_components.tplink_deco"]

    logins = router.logins
    freezer.tick(3600)
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert router.logins == logins


async def test_who_leaves_for_a_moment_keeps_the_last_state(
    freezer, router, loaded_entry, poll
):
    coordinator = loaded_entry.runtime_data.coordinator
    router.clients = router.clients[1:]
    satellite = router.nodes.pop()
    freezer.tick(600)
    await poll()
    assert coordinator.data.clients.keys() == {PHONE_MAC, PRINTER_MAC}
    assert coordinator.data.clients[PHONE_MAC].is_online
    assert coordinator.data.nodes[SATELLITE_MAC].name == satellite.nickname
    freezer.tick(1)
    await poll()
    assert coordinator.data.clients.keys() == {PRINTER_MAC}
    assert SATELLITE_MAC not in coordinator.data.nodes


async def test_a_client_that_joined_the_mesh_did_not_leave(router, loaded_entry, poll):
    router.clients[0] = dataclasses.replace(router.clients[0], mac=SATELLITE_MAC)
    await poll()
    coordinator = loaded_entry.runtime_data.coordinator
    assert SATELLITE_MAC in coordinator.data.clients
    router.clients.pop(0)
    await poll()
    assert SATELLITE_MAC not in coordinator.data.clients
    assert PHONE_MAC in coordinator.data.clients


async def test_the_speeds_are_averages(router, loaded_entry, poll):
    coordinator = loaded_entry.runtime_data.coordinator
    router.clients[0] = dataclasses.replace(
        router.clients[0], down_speed=1000, up_speed=0
    )
    await poll()
    phone = coordinator.data.clients[PHONE_MAC]
    assert (phone.download_kbps, phone.upload_kbps) == (520, 60)
    await poll()
    phone = coordinator.data.clients[PHONE_MAC]
    assert (phone.download_kbps, phone.upload_kbps) == (712, 36)


async def test_a_poll_that_brings_nothing_new_writes_nothing(hass, loaded_entry, poll):
    updates = []
    loaded_entry.runtime_data.coordinator.async_add_listener(lambda: updates.append(1))
    await poll()
    assert updates == []
