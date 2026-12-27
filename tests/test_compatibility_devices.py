"""
Contract of the devices of the clients, with the device registry of Home Assistant.

The registry refuses to move a client to another parent, and to turn a device into
a child of another in the run that registered it. Whatever the mesh does, a client
keeps its device, what the user changed in it, and its entities.
"""

import dataclasses

import pytest
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from pytest_homeassistant.common import MockConfigEntry

from .factories import make_client, make_node

DOMAIN = "tplink_deco"
MASTER = "02:00:00:00:00:A0"
SATELLITE = "02:00:00:00:00:B0"
PHONE = "02:00:00:00:00:01"
TABLET = "02:00:00:00:00:03"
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
CLIENT_ENTITIES = len(CLIENT_KEYS)
NODE_ENTITIES = 3

BOTH = pytest.mark.parametrize("linked", [False, True], ids=["nested", "linked"])


@pytest.fixture
def entry(hass, router, linked) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="192.0.2.1",
        data={
            "host": "192.0.2.1",
            "username": "test-admin",
            "password": "test-password",
            "link_clients_by_mac": linked,
        },
        unique_id="192.0.2.1",
        version=1,
        minor_version=2,
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture(autouse=True)
def nothing_is_refused(caplog):
    """Home Assistant logs the entity whose device it refuses, and goes on."""
    yield
    messages = [
        record.getMessage()
        for phase in ("setup", "call")
        for record in caplog.get_records(phase)
        if record.levelname == "ERROR"
    ]
    assert not [message for message in messages if "Not adding entity" in message]


@pytest.fixture
def changes(hass) -> list[tuple[str, str]]:
    """Record what happens to the devices, since the registry restores a removed one."""
    changes = []
    hass.bus.async_listen(
        "device_registry_updated",
        lambda event: changes.append((event.data["action"], event.data["device_id"])),
    )
    return changes


async def _start(hass, entry) -> None:
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


async def _restart(hass, entry, **data) -> None:
    hass.config_entries.async_update_entry(entry, data={**entry.data, **data})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


async def _poll(hass, entry) -> None:
    await entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)


def _main(hass, entry, mac) -> dr.DeviceEntry | None:
    return dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, mac), entry.entry_id
    )


def _child(hass, entry, mac) -> dr.ChildDeviceEntry | None:
    return dr.async_get(hass).async_get_child_device_by_identifier(
        (DOMAIN, mac), entry.entry_id
    )


def _upstream(hass, entry, mac) -> str:
    """Return the id of the node a client hangs from, in either form."""
    child, main = _child(hass, entry, mac), _main(hass, entry, mac)
    assert (child is None) != (main is None)
    if entry.data["link_clients_by_mac"]:
        assert main.connections == {("mac", mac.lower())}
        return main.via_device_id
    return child.parent_device_id


def _entities(hass, device_id) -> dict[str, tuple[str, str | None]]:
    return {
        entity.unique_id: (entity.entity_id, entity.disabled_by)
        for entity in er.async_entries_for_device(
            er.async_get(hass), device_id, include_disabled_entities=True
        )
    }


def _elect(router, mac) -> None:
    router.nodes = [
        dataclasses.replace(node, role="master" if node.mac == mac else "slave")
        for node in router.nodes
    ]


def _customize(hass, device: dr.AnyDeviceEntry, disabled_by=None) -> None:
    changes = {
        "name_by_user": "Jane's phone",
        "area_id": ar.async_get(hass).async_get_or_create("Office").id,
        "labels": {lr.async_get(hass).async_create("Family").label_id},
        "disabled_by": disabled_by,
    }
    registry = dr.async_get(hass)
    if isinstance(device, dr.ChildDeviceEntry):
        registry.async_update_child_device(device.id, **changes)
    else:
        registry.async_update_device(device.id, **changes)
    entities = er.async_get(hass)
    ids = {
        entity.unique_id: entity.entity_id
        for entity in er.async_entries_for_device(
            entities, device.id, include_disabled_entities=True
        )
    }
    entities.async_update_entity(
        ids[f"{PHONE}_ip"], new_entity_id="sensor.jane_address", name="Address"
    )
    entities.async_update_entity(
        ids[f"{PHONE}_mac"], disabled_by=er.RegistryEntryDisabler.USER
    )
    entities.async_update_entity(ids[f"{PHONE}_tracker"], disabled_by=None)


@BOTH
async def test_a_client_hangs_from_the_master(hass, entry):
    await _start(hass, entry)
    assert _upstream(hass, entry, PHONE) == _main(hass, entry, MASTER).id
    assert len(_entities(hass, _any(hass, entry, PHONE).id)) == CLIENT_ENTITIES


def _any(hass, entry, mac) -> dr.AnyDeviceEntry:
    return _child(hass, entry, mac) or _main(hass, entry, mac)


@BOTH
@pytest.mark.parametrize("disabled_by", [None, dr.DeviceEntryDisabler.USER])
async def test_the_other_form_keeps_what_the_user_changed(
    hass, entry, linked, disabled_by
):
    await _start(hass, entry)
    before = _any(hass, entry, PHONE)
    _customize(hass, before, disabled_by)
    await hass.async_block_till_done()
    before = _any(hass, entry, PHONE)
    entities = _entities(hass, before.id)

    for is_linked in (not linked, linked):
        await _restart(hass, entry, link_clients_by_mac=is_linked)
        assert _upstream(hass, entry, PHONE) == _main(hass, entry, MASTER).id
        after = _any(hass, entry, PHONE)
        assert after.id == before.id
        assert after.name == "Phone"
        assert after.name_by_user == "Jane's phone"
        assert after.area_id == "office"
        assert after.labels == before.labels != set()
        assert after.disabled_by is disabled_by
        assert _entities(hass, after.id) == entities
        assert entities[f"{PHONE}_ip"][0] == "sensor.jane_address"
        assert entities[f"{PHONE}_mac"][1] is er.RegistryEntryDisabler.USER
        entity = er.async_get(hass).async_get("sensor.jane_address")
        assert entity.name == "Address"


@pytest.mark.parametrize("linked", [True])
async def test_a_linked_client_meets_the_device_of_another_integration(hass, entry):
    other = MockConfigEntry(domain="wiz")
    other.add_to_hass(hass)
    registry = dr.async_get(hass)
    bulb = registry.async_get_or_create(
        config_entry_id=other.entry_id, connections={("mac", PHONE)}
    )
    await _start(hass, entry)
    linked = registry.async_get_devices(connections={("mac", PHONE.lower())})
    assert {device.id for device in linked} == {
        bulb.id,
        _main(hass, entry, PHONE).id,
    }


@BOTH
async def test_another_master_moves_nobody(hass, entry, router, changes):
    await _start(hass, entry)
    first, second = (_main(hass, entry, mac).id for mac in (MASTER, SATELLITE))
    phone = _any(hass, entry, PHONE).id
    entities = _entities(hass, phone)
    _elect(router, SATELLITE)
    await _poll(hass, entry)
    assert _upstream(hass, entry, PHONE) == first

    router.clients.append(make_client(mac=TABLET, name="Tablet"))
    await _poll(hass, entry)
    assert _upstream(hass, entry, TABLET) == second

    await _restart(hass, entry)
    linked = entry.data["link_clients_by_mac"]
    assert _upstream(hass, entry, PHONE) == (second if linked else first)
    assert _upstream(hass, entry, TABLET) == second
    assert _any(hass, entry, PHONE).id == phone
    assert _entities(hass, phone) == entities
    assert len(_entities(hass, _any(hass, entry, TABLET).id)) == CLIENT_ENTITIES
    assert "remove" not in {action for action, _ in changes}


@BOTH
async def test_a_client_that_joined_the_mesh_is_a_node(hass, entry, router):
    router.clients.append(make_client(mac=TABLET, name="Tablet"))
    await _start(hass, entry)
    router.clients.pop()
    router.nodes.append(
        make_node(
            mac=TABLET,
            role="slave",
            nickname="Deco 3",
            bssid_2g="02:00:00:00:00:C2",
            bssid_5g="02:00:00:00:00:C5",
        )
    )
    await _restart(hass, entry)
    assert _child(hass, entry, TABLET) is None
    node = _main(hass, entry, TABLET)
    assert node.name == "Deco 3"
    assert node.model == "X20"
    assert {
        f"{TABLET}_internet",
        f"{TABLET}_mac",
        f"{TABLET}_ip",
    } <= _entities(hass, node.id).keys()
    assert hass.states.get("binary_sensor.deco_3_internet").state == "on"


@BOTH
@pytest.mark.parametrize("mac", [MASTER, SATELLITE])
async def test_a_client_that_is_also_a_node_shares_its_device(hass, entry, router, mac):
    router.clients.append(make_client(mac=mac, name="Deco"))
    await _start(hass, entry)
    assert _child(hass, entry, mac) is None
    node = _main(hass, entry, mac)
    assert node.via_device_id is None
    assert node.name in ("Deco 1", "Deco 2")
    assert _entities(hass, node.id).keys() >= {f"{mac}_{key}" for key in CLIENT_KEYS}


@BOTH
async def test_who_has_no_name_keeps_it_empty(hass, entry, router, linked):
    router.clients.append(make_client(mac=TABLET, name=""))
    router.nodes[1] = dataclasses.replace(router.nodes[1], nickname="")
    await _start(hass, entry)
    for _ in range(2):
        assert _any(hass, entry, TABLET).name == ""
        assert _main(hass, entry, SATELLITE).name == ""
        await _restart(hass, entry)
    prefix = "" if linked else "deco_1_"
    assert hass.states.get(f"sensor.{prefix}upload_speed")
    assert hass.states.get("binary_sensor.internet")


@BOTH
async def test_a_name_that_disappears_stays_until_the_next_start(hass, entry, router):
    await _start(hass, entry)
    router.clients[0] = dataclasses.replace(router.clients[0], name="", ip="192.0.2.9")
    router.nodes[1] = dataclasses.replace(router.nodes[1], nickname="")
    await _poll(hass, entry)
    assert _any(hass, entry, PHONE).name == "Phone"
    assert _main(hass, entry, SATELLITE).name == "Deco 2"


@BOTH
async def test_a_client_without_a_master_waits_for_the_next_run(
    hass, entry, router, linked
):
    """The registry refuses to nest a device in the run that registered it."""
    nodes = router.nodes
    router.nodes = []
    await _start(hass, entry)
    phone = _main(hass, entry, PHONE)
    assert phone.via_device_id is None

    router.nodes = nodes
    await _poll(hass, entry)
    assert _main(hass, entry, PHONE).id == phone.id

    await _restart(hass, entry)
    assert _upstream(hass, entry, PHONE) == _main(hass, entry, MASTER).id
    assert _any(hass, entry, PHONE).id == phone.id
    assert len(_entities(hass, phone.id)) == CLIENT_ENTITIES


@BOTH
async def test_an_offline_client_comes_back_only_when_it_has_a_device(
    hass, entry, router
):
    router.clients = [make_client(mac=PHONE), make_client(mac=TABLET, online=False)]
    await _start(hass, entry)
    assert _any(hass, entry, PHONE) is not None
    assert _any(hass, entry, TABLET) is None

    router.clients = [make_client(mac=PHONE, online=False)]
    await _restart(hass, entry)
    states = [
        hass.states.get(entity_id)
        for entity_id, disabled_by in _entities(
            hass, _any(hass, entry, PHONE).id
        ).values()
        if disabled_by is None
    ]
    assert len(states) == CLIENT_ENTITIES - 1
    assert not [state for state in states if state.attributes.get("restored")]


@BOTH
async def test_what_the_router_renames_and_updates(hass, entry, router):
    await _start(hass, entry)
    router.clients[0] = dataclasses.replace(router.clients[0], name="Work phone")
    router.nodes[1] = dataclasses.replace(
        router.nodes[1], custom_nickname="Attic", software_ver="1.6.0"
    )
    await _poll(hass, entry)
    assert _any(hass, entry, PHONE).name == "Work phone"
    satellite = _main(hass, entry, SATELLITE)
    assert (satellite.name, satellite.sw_version) == ("Attic", "1.6.0")
    assert len(_entities(hass, satellite.id)) == NODE_ENTITIES
