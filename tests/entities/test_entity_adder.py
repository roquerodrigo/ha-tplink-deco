"""The entities of a client or a node that leaves and comes back."""

import dataclasses

import pytest
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.tplink_deco import async_remove_config_entry_device
from custom_components.tplink_deco.const import DOMAIN
from custom_components.tplink_deco.devices import find_device

from ..factories import make_client, make_node, make_performance
from ..router import MASTER_MAC, PHONE_MAC, PRINTER_MAC, SATELLITE_MAC, TABLET_MAC

CLIENT_KEYS = {
    "connected",
    "connection_type",
    "download",
    "interface",
    "ip",
    "mac",
    "node",
    "tracker",
    "upload",
}
NODE_KEYS = {"internet", "ip", "mac"}
MASTER_KEYS = {
    "clients_online",
    "cpu_usage",
    "mem_usage",
    "total_download",
    "total_upload",
}


@pytest.fixture
def keys(hass, loaded_entry):
    """Return which entities of a device are registered and which have a state."""

    def _keys(mac) -> tuple[set[str], set[str]]:
        entities = [
            entity
            for entity in er.async_entries_for_config_entry(
                er.async_get(hass), loaded_entry.entry_id
            )
            if entity.unique_id.startswith(mac)
        ]
        return (
            {entity.unique_id.removeprefix(f"{mac}_") for entity in entities},
            {
                entity.unique_id.removeprefix(f"{mac}_")
                for entity in entities
                if hass.states.get(entity.entity_id)
            },
        )

    return _keys


async def _set_linked(hass, entry, linked) -> None:
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, "link_clients_by_mac": linked}
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


async def _delete_device(hass, entry, mac) -> None:
    device = find_device(hass, entry.entry_id, mac)
    assert await async_remove_config_entry_device(hass, entry, device)
    dr.async_get(hass).async_remove_device(device.id)
    await hass.async_block_till_done()


@pytest.mark.parametrize("polls_while_offline", [0, 1])
@pytest.mark.parametrize("linked", [False, True])
async def test_a_deleted_client_gets_every_entity_back_in_one_update(
    hass, router, loaded_entry, poll, keys, caplog, polls_while_offline, linked
):
    await _set_linked(hass, loaded_entry, linked)
    phone = router.clients[0]
    router.clients[0] = dataclasses.replace(phone, online=False)
    await poll()
    await _delete_device(hass, loaded_entry, PHONE_MAC)
    for _ in range(polls_while_offline):
        await poll()
    assert keys(PHONE_MAC) == (set(), set())

    router.clients[0] = phone
    await poll()
    assert keys(PHONE_MAC) == (CLIENT_KEYS, CLIENT_KEYS - {"tracker"})
    await poll()
    assert "does not generate unique IDs" not in caplog.text


async def test_a_deleted_node_gets_every_entity_back(
    hass, freezer, router, loaded_entry, poll, keys
):
    satellite = router.nodes.pop()
    freezer.tick(601)
    await poll()
    await _delete_device(hass, loaded_entry, SATELLITE_MAC)
    assert keys(SATELLITE_MAC) == (set(), set())

    router.nodes.append(satellite)
    await poll()
    assert keys(SATELLITE_MAC) == (NODE_KEYS, NODE_KEYS)


async def test_a_client_that_only_went_offline_keeps_its_entities(
    router, poll, keys, caplog
):
    phone = router.clients[0]
    router.clients[0] = dataclasses.replace(phone, online=False)
    await poll()
    router.clients[0] = phone
    await poll()
    assert keys(PHONE_MAC) == (CLIENT_KEYS, CLIENT_KEYS - {"tracker"})
    assert "does not generate unique IDs" not in caplog.text


async def test_what_connects_for_the_first_time(router, poll, keys):
    router.clients.append(make_client(mac=TABLET_MAC, name="Tablet"))
    router.nodes.append(
        make_node(mac="02:00:00:00:00:C0", role="slave", bssid_2g="", bssid_5g="")
    )
    await poll()
    assert keys(TABLET_MAC)[0] == CLIENT_KEYS
    assert keys("02:00:00:00:00:C0")[0] == NODE_KEYS


async def test_a_client_that_joins_the_mesh_becomes_a_node_at_once(
    hass, router, loaded_entry, poll, keys, caplog
):
    router.clients.append(make_client(mac=TABLET_MAC, name="Tablet"))
    await poll()
    router.clients.pop()
    router.nodes.append(
        make_node(mac=TABLET_MAC, role="slave", bssid_2g="", bssid_5g="")
    )
    await poll()
    await poll()
    assert keys(TABLET_MAC) == (NODE_KEYS, NODE_KEYS)
    assert not [record for record in caplog.records if record.levelname == "ERROR"]


@pytest.mark.parametrize("mac", [MASTER_MAC, SATELLITE_MAC])
async def test_a_client_that_is_also_a_node_shares_two_entities(
    hass, router, loaded_entry, poll, keys, caplog, mac
):
    renames = []

    @callback
    def record_rename(event) -> None:
        if "name" in event.data.get("changes", {}):
            renames.append(event)

    hass.bus.async_listen("device_registry_updated", record_rename)
    router.clients.append(make_client(mac=mac, name="Deco"))
    await hass.config_entries.async_reload(loaded_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert keys(mac)[0] >= CLIENT_KEYS | NODE_KEYS
    router.performance = make_performance(cpu=0.1)
    await poll()
    assert renames == []
    assert not [record for record in caplog.records if record.levelname == "ERROR"]


@pytest.mark.parametrize("linked", [False, True])
async def test_the_clients_survive_the_device_of_a_replaced_master(
    hass, freezer, router, loaded_entry, poll, keys, caplog, linked
):
    """Home Assistant deletes the clients nested under it, the online ones too."""
    await _set_linked(hass, loaded_entry, linked)
    registry = dr.async_get(hass)
    phone = find_device(hass, loaded_entry.entry_id, PHONE_MAC)
    changes = {"name_by_user": "Jane's phone"}
    if linked:
        registry.async_update_device(phone.id, **changes)
    else:
        registry.async_update_child_device(phone.id, **changes)
    router.nodes = [dataclasses.replace(router.nodes[1], role="master")]
    freezer.tick(601)
    await poll()
    await _delete_device(hass, loaded_entry, MASTER_MAC)
    assert keys(PHONE_MAC)[0] == (CLIENT_KEYS if linked else set())

    router.performance = make_performance(cpu=0.1)
    await poll()
    assert keys(PHONE_MAC) == (CLIENT_KEYS, CLIENT_KEYS - {"tracker"})
    returned = find_device(hass, loaded_entry.entry_id, PHONE_MAC)
    assert returned.id == phone.id
    assert returned.name_by_user == "Jane's phone"
    if not linked:
        master = find_device(hass, loaded_entry.entry_id, SATELLITE_MAC)
        assert returned.parent_device_id == master.id
        # The printer is offline, so it waits until it connects.
        assert keys(PRINTER_MAC) == (set(), set())
    assert not [record for record in caplog.records if record.levelname == "ERROR"]


async def test_an_entity_that_was_refused_is_not_tried_again(
    hass, router, loaded_entry, poll, keys, caplog
):
    """The device registry never nests a device registered in the same run."""
    dr.async_get(hass).async_get_or_create(
        config_entry_id=loaded_entry.entry_id, identifiers={(DOMAIN, TABLET_MAC)}
    )
    router.clients.append(make_client(mac=TABLET_MAC, name="Tablet"))
    for cpu in (0.1, 0.2, 0.3):
        router.performance = make_performance(cpu=cpu)
        await poll()
    assert keys(TABLET_MAC) == (set(), set())
    refusals = [
        message
        for message in caplog.messages
        if "Not adding entity, error adding device" in message
    ]
    assert len(refusals) == len(CLIENT_KEYS)


async def test_an_elected_master_gets_its_figures_at_once(router, poll, keys):
    router.nodes = [
        dataclasses.replace(node, role=role)
        for node, role in zip(router.nodes, ("slave", "master"), strict=True)
    ]
    await poll()
    assert keys(SATELLITE_MAC) == (NODE_KEYS | MASTER_KEYS, NODE_KEYS | MASTER_KEYS)
    assert keys(MASTER_MAC)[0] == NODE_KEYS | MASTER_KEYS


async def test_only_the_master_has_the_figures_of_the_network(keys):
    assert keys(MASTER_MAC)[0] == NODE_KEYS | MASTER_KEYS
    assert keys(SATELLITE_MAC)[0] == NODE_KEYS
