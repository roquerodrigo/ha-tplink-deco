"""The node each client is connected to, from the router to the devices."""

import dataclasses

import pytest
from homeassistant.helpers import device_registry as dr

from custom_components.tplink_deco.const import CLIENT_NODES_INTERVAL_SECONDS, DOMAIN
from custom_components.tplink_deco.devices import find_device

from .router import (
    MASTER_MAC,
    PHONE_MAC,
    SATELLITE_MAC,
    http_status,
    unreachable,
)

PHONE_NODE = "sensor.deco_1_phone_connected_deco"
SATELLITE_READ = "clients of 02-00-00-00-00-B0"
MASTER_READ = "clients of 02-00-00-00-00-A0"


@pytest.fixture
def later(freezer, poll):
    """Poll once the nodes are due to be asked again."""

    async def _later() -> None:
        freezer.tick(CLIENT_NODES_INTERVAL_SECONDS + 1)
        await poll()

    return _later


@pytest.fixture
async def linked_entry(hass, config_entry):
    hass.config_entries.async_update_entry(
        config_entry, data={**config_entry.data, "link_clients_by_mac": True}
    )
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return config_entry


def _upstream(hass, entry, mac) -> str:
    """Return the MAC address of the node a linked client hangs from."""
    device = find_device(hass, entry.entry_id, mac)
    node = dr.async_get(hass).async_get(device.via_device_id)
    return next(value for domain, value in node.identifiers if domain == DOMAIN)


async def test_the_sensor_follows_the_client(hass, router, later):
    assert hass.states.get(PHONE_NODE).state == "Deco 1"
    router.attached[PHONE_MAC] = SATELLITE_MAC
    await later()
    assert hass.states.get(PHONE_NODE).state == "Deco 2"
    assert router.logins == 1


async def test_the_nodes_are_asked_now_and_then(router, later, poll):
    router.reads.clear()
    await poll()
    assert SATELLITE_READ not in router.reads
    await later()
    assert router.reads.count(SATELLITE_READ) == 1


async def test_an_offline_client_has_no_node(hass, router, poll):
    router.clients[0] = dataclasses.replace(router.clients[0], online=False)
    await poll()
    assert hass.states.get(PHONE_NODE).state == "unknown"


async def test_a_node_that_left_the_mesh_is_not_asked(hass, router, later):
    router.attached[PHONE_MAC] = SATELLITE_MAC
    await later()
    router.nodes[1] = dataclasses.replace(router.nodes[1], group_status="disconnected")
    router.attached.clear()
    router.reads.clear()
    await later()
    assert SATELLITE_READ not in router.reads
    assert hass.states.get(PHONE_NODE).state == "Deco 1"


async def test_a_client_stays_while_its_node_still_lists_it(
    hass, router, later, monkeypatch
):
    monkeypatch.setattr(router, "clients_of", lambda _node: [router.clients[0]])
    await later()
    assert hass.states.get(PHONE_NODE).state == "Deco 1"


async def test_a_client_no_node_lists_keeps_the_last_one(hass, router, later):
    router.attached[PHONE_MAC] = "02:00:00:00:00:FF"
    await later()
    assert hass.states.get(PHONE_NODE).state == "Deco 1"


async def test_a_node_that_fails_changes_nothing(hass, router, later):
    router.attached[PHONE_MAC] = SATELLITE_MAC
    await later()
    router.failures[SATELLITE_READ] = http_status(500)
    await later()
    assert hass.states.get(PHONE_NODE).state == "Deco 2"
    assert hass.states.get("sensor.deco_1_phone_ip_address").state == "192.0.2.11"


async def test_no_other_node_is_asked_when_the_router_is_gone(hass, router, later):
    router.failures[MASTER_READ] = unreachable(OSError(113, "No route to host"))
    router.reads.clear()
    await later()
    assert SATELLITE_READ not in router.reads
    assert hass.states.get(PHONE_NODE).state == "Deco 1"


async def test_a_linked_client_moves_to_its_node(hass, freezer, router, linked_entry):
    device = find_device(hass, linked_entry.entry_id, PHONE_MAC)
    assert _upstream(hass, linked_entry, PHONE_MAC) == MASTER_MAC
    router.attached[PHONE_MAC] = SATELLITE_MAC
    freezer.tick(CLIENT_NODES_INTERVAL_SECONDS + 1)
    await linked_entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _upstream(hass, linked_entry, PHONE_MAC) == SATELLITE_MAC
    assert find_device(hass, linked_entry.entry_id, PHONE_MAC).id == device.id


async def test_a_linked_client_stays_until_the_nodes_answer(
    hass, freezer, router, linked_entry
):
    router.attached[PHONE_MAC] = SATELLITE_MAC
    freezer.tick(CLIENT_NODES_INTERVAL_SECONDS + 1)
    await linked_entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()

    router.failures = dict.fromkeys((MASTER_READ, SATELLITE_READ), http_status(500))
    await hass.config_entries.async_reload(linked_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _upstream(hass, linked_entry, PHONE_MAC) == SATELLITE_MAC
    assert hass.states.get("sensor.phone_connected_deco").state == "unknown"


async def test_a_nested_client_stays_under_the_main_node(
    hass, router, loaded_entry, later
):
    router.attached[PHONE_MAC] = SATELLITE_MAC
    await later()
    phone = find_device(hass, loaded_entry.entry_id, PHONE_MAC)
    main = find_device(hass, loaded_entry.entry_id, MASTER_MAC)
    assert phone.parent_device_id == main.id
    assert hass.states.get(PHONE_NODE).state == "Deco 2"
