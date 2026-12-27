"""
Contract with the installations that already exist.

Nothing here can change without a migration: these are identifiers stored in the
registries of Home Assistant, states and attributes read by automations and by the
card, and the URL stored in the dashboards.
"""

from http import HTTPStatus

import pytest
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

from .router import unreachable

MASTER = "02:00:00:00:00:A0"
SATELLITE = "02:00:00:00:00:B0"
PHONE = "02:00:00:00:00:01"
PRINTER = "02:00:00:00:00:02"

STORED_CARD_URL = "/tplink_deco/tplink-deco-card.js?v=1.12.0"
STORED_DATA = {
    "host": "192.0.2.1",
    "username": "test-admin",
    "password": "test-password",
    "scan_interval": 20,
    "timeout": 30,
    "link_clients_by_mac": False,
}


@pytest.fixture
async def existing_entry(hass, router) -> MockConfigEntry:
    """Entry of a previous version, with a client the user changed."""
    assert await async_setup_component(hass, "lovelace", {})
    resources = hass.data[LOVELACE_DATA].resources
    await resources.async_get_info()
    await resources.async_create_item({"res_type": "module", "url": STORED_CARD_URL})

    entry = MockConfigEntry(
        domain="tplink_deco",
        title="192.0.2.1",
        data=STORED_DATA,
        unique_id="192.0.2.1",
        version=1,
        minor_version=2,
    )
    entry.add_to_hass(hass)

    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    master = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={("tplink_deco", MASTER)},
        name="Deco 1",
    )
    phone, _printer = (
        devices.async_get_or_create_child(
            config_entry_id=entry.entry_id,
            identifiers={("tplink_deco", mac)},
            parent_device_id=master.id,
            name=name,
        )
        for mac, name in ((PHONE, "Phone"), (PRINTER, "Printer"))
    )
    devices.async_update_child_device(
        phone.id,
        name_by_user="Jane's phone",
        area_id=ar.async_get(hass).async_create("Office").id,
    )
    entities.async_get_or_create(
        "device_tracker",
        "tplink_deco",
        f"{PHONE}_tracker",
        config_entry=entry,
        device_id=phone.id,
        suggested_object_id="jane",
    )

    assert await async_setup_component(hass, "tplink_deco", {})
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry


async def test_the_entry_still_loads(existing_entry):
    assert existing_entry.state is ConfigEntryState.LOADED
    assert existing_entry.version == 1
    assert existing_entry.title == "192.0.2.1"
    assert existing_entry.unique_id == "192.0.2.1"
    assert existing_entry.data == STORED_DATA
    assert existing_entry.options == {}


async def test_the_first_entries_still_load(hass, router):
    """They have neither the polling fields nor the current minor version."""
    entry = MockConfigEntry(
        domain="tplink_deco",
        title="192.0.2.1",
        data={
            "host": "192.0.2.1",
            "username": "test-admin",
            "password": "test-password",
            "link_devices_by_mac": True,
        },
        unique_id="192.0.2.1",
        version=1,
        minor_version=1,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.data == {
        "host": "192.0.2.1",
        "username": "test-admin",
        "password": "test-password",
    }
    assert entry.runtime_data.coordinator.update_interval.total_seconds() == 20
    assert router.timeouts == [30]


def _client(prefix: str, mac: str) -> set[tuple[str, str, str]]:
    return {
        (f"binary_sensor.{prefix}_connected", f"{mac}_connected", "connected"),
        (f"sensor.{prefix}_mac_address", f"{mac}_mac", "mac"),
        (f"sensor.{prefix}_ip_address", f"{mac}_ip", "ip"),
        (f"sensor.{prefix}_download_speed", f"{mac}_download", "download"),
        (f"sensor.{prefix}_upload_speed", f"{mac}_upload", "upload"),
        (
            f"sensor.{prefix}_connection_type",
            f"{mac}_connection_type",
            "connection_type",
        ),
        (f"sensor.{prefix}_interface", f"{mac}_interface", "interface"),
        (f"sensor.{prefix}_connected_deco", f"{mac}_node", "node"),
    }


def _node(prefix: str, mac: str) -> set[tuple[str, str, str]]:
    return {
        (f"binary_sensor.{prefix}_internet", f"{mac}_internet", "internet"),
        (f"sensor.{prefix}_mac_address", f"{mac}_mac", "mac"),
        (f"sensor.{prefix}_ip_address", f"{mac}_ip", "ip"),
    }


async def test_entities_keep_their_identity(hass, existing_entry):
    entities = er.async_entries_for_config_entry(
        er.async_get(hass), existing_entry.entry_id
    )
    assert {
        (entity.entity_id, entity.unique_id, entity.translation_key)
        for entity in entities
    } == (
        _client("office_jane_s_phone", PHONE)
        | _client("deco_1_printer", PRINTER)
        | _node("deco_1", MASTER)
        | _node("deco_2", SATELLITE)
        | {
            ("device_tracker.jane", f"{PHONE}_tracker", None),
            ("device_tracker.deco_1_printer", f"{PRINTER}_tracker", None),
            ("sensor.deco_1_cpu_usage", f"{MASTER}_cpu_usage", "cpu_usage"),
            ("sensor.deco_1_memory_usage", f"{MASTER}_mem_usage", "mem_usage"),
            (
                "sensor.deco_1_online_clients",
                f"{MASTER}_clients_online",
                "clients_online",
            ),
            (
                "sensor.deco_1_total_download_speed",
                f"{MASTER}_total_download",
                "total_download",
            ),
            (
                "sensor.deco_1_total_upload_speed",
                f"{MASTER}_total_upload",
                "total_upload",
            ),
        }
    )
    assert {
        entity.unique_id
        for entity in entities
        if entity.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    } == {f"{PRINTER}_tracker"}
    assert {
        entity.unique_id.partition("_")[2]
        for entity in entities
        if entity.entity_category == "diagnostic"
    } == {"ip", "mac", "tracker"}


async def test_devices_keep_their_identity(hass, existing_entry):
    registry = dr.async_get(hass)
    nodes = dr.async_entries_for_config_entry(registry, existing_entry.entry_id)
    assert {
        (*node.identifiers, node.name, node.connections == _radios(node.identifiers))
        for node in nodes
    } == {
        (("tplink_deco", MASTER), "Deco 1", True),
        (("tplink_deco", SATELLITE), "Deco 2", True),
    }
    for node in nodes:
        assert node.manufacturer == "TP-Link"
        assert node.model == "X20"
        assert node.sw_version == "1.5.10"
        assert node.hw_version == "1.0"
        assert node.via_device_id is None

    master = registry.async_get_device_by_identifier(
        ("tplink_deco", MASTER), existing_entry.entry_id
    )
    assert {
        (*client.identifiers, client.name, client.name_by_user, client.area_id)
        for client in dr.async_entries_for_parent_device(registry, master.id)
    } == {
        (("tplink_deco", PHONE), "Phone", "Jane's phone", "office"),
        (("tplink_deco", PRINTER), "Printer", None, None),
    }


def _radios(identifiers: set[tuple[str, str]]) -> set[tuple[str, str]]:
    """Return the connections of a node: its MAC address and those of its radios."""
    [(_, mac)] = identifiers
    prefix = mac[:-1].lower()
    return {("mac", f"{prefix}{last}") for last in "025"}


SPEED = {
    "device_class": "data_rate",
    "state_class": "measurement",
    "unit_of_measurement": "kbit/s",
}


@pytest.mark.parametrize(
    ("entity_id", "value", "attributes"),
    [
        (
            "binary_sensor.office_jane_s_phone_connected",
            "on",
            {
                "device_class": "connectivity",
                "friendly_name": "Jane's phone Connected",
            },
        ),
        (
            "binary_sensor.deco_1_printer_connected",
            "off",
            {"device_class": "connectivity", "friendly_name": "Printer Connected"},
        ),
        (
            "binary_sensor.deco_2_internet",
            "off",
            {"device_class": "connectivity", "friendly_name": "Deco 2 Internet"},
        ),
        (
            "device_tracker.jane",
            "home",
            {
                "friendly_name": "Jane's phone",
                "ip": "192.0.2.11",
                "mac": PHONE,
                "source_type": "router",
            },
        ),
        (
            "sensor.office_jane_s_phone_mac_address",
            PHONE,
            {"friendly_name": "Jane's phone MAC Address", "icon": "mdi:identifier"},
        ),
        (
            "sensor.office_jane_s_phone_ip_address",
            "192.0.2.11",
            {"friendly_name": "Jane's phone IP Address", "icon": "mdi:ip-network"},
        ),
        (
            "sensor.office_jane_s_phone_download_speed",
            "200",
            SPEED
            | {"friendly_name": "Jane's phone Download Speed", "icon": "mdi:download"},
        ),
        (
            "sensor.deco_1_printer_upload_speed",
            "10",
            SPEED | {"friendly_name": "Printer Upload Speed", "icon": "mdi:upload"},
        ),
        (
            "sensor.office_jane_s_phone_connection_type",
            "band5",
            {
                "device_class": "enum",
                "friendly_name": "Jane's phone Connection Type",
                "icon": "mdi:wifi",
                "options": ["band2_4", "band5", "band6", "wired"],
            },
        ),
        (
            "sensor.deco_1_printer_interface",
            "iot",
            {
                "device_class": "enum",
                "friendly_name": "Printer Interface",
                "icon": "mdi:lan",
                "options": ["iot", "mlo", "main"],
            },
        ),
        (
            "sensor.deco_2_mac_address",
            SATELLITE,
            {"friendly_name": "Deco 2 MAC Address", "icon": "mdi:identifier"},
        ),
        (
            "sensor.deco_1_ip_address",
            "192.0.2.1",
            {"friendly_name": "Deco 1 IP Address", "icon": "mdi:ip-network"},
        ),
        (
            "sensor.deco_1_cpu_usage",
            "42.0",
            {
                "friendly_name": "Deco 1 CPU Usage",
                "icon": "mdi:cpu-64-bit",
                "state_class": "measurement",
                "unit_of_measurement": "%",
            },
        ),
        (
            "sensor.deco_1_memory_usage",
            "65.0",
            {
                "friendly_name": "Deco 1 Memory Usage",
                "icon": "mdi:memory",
                "state_class": "measurement",
                "unit_of_measurement": "%",
            },
        ),
        (
            "sensor.deco_1_online_clients",
            "1",
            {
                "friendly_name": "Deco 1 Online Clients",
                "icon": "mdi:account-multiple",
                "state_class": "total",
            },
        ),
        (
            "sensor.deco_1_total_download_speed",
            "230",
            SPEED
            | {
                "friendly_name": "Deco 1 Total Download Speed",
                "icon": "mdi:download-network",
            },
        ),
        (
            "sensor.deco_1_total_upload_speed",
            "110",
            SPEED
            | {
                "friendly_name": "Deco 1 Total Upload Speed",
                "icon": "mdi:upload-network",
            },
        ),
    ],
)
async def test_state_and_attributes(hass, existing_entry, entity_id, value, attributes):
    state = hass.states.get(entity_id)
    assert state.state == value
    # What Home Assistant itself adds to a tracker changes between its releases.
    own = dict(state.attributes)
    if entity_id.startswith("device_tracker."):
        own = {key: value for key, value in own.items() if key in attributes}
        own["attribution"] = state.attributes["attribution"]
    assert own == {"attribution": "Data provided by TP-Link Deco"} | attributes


async def test_the_states_of_an_outage(hass, existing_entry, router):
    """One failed poll is enough, and so is the one that works again."""
    seen = []
    hass.bus.async_listen(
        "state_changed",
        lambda event: seen.append(
            (event.data["entity_id"], event.data["new_state"].state)
        ),
    )
    coordinator = existing_entry.runtime_data.coordinator
    router.failures["get_client_list"] = unreachable(OSError(113, "No route to host"))
    await coordinator.async_refresh()
    await coordinator.async_refresh()
    del router.failures["get_client_list"]
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    for entity_id, value in (
        ("device_tracker.jane", "home"),
        ("sensor.deco_1_printer_ip_address", "192.0.2.12"),
        ("binary_sensor.deco_1_internet", "on"),
        ("sensor.deco_1_cpu_usage", "42.0"),
    ):
        assert [state for entity, state in seen if entity == entity_id] == [
            "unavailable",
            value,
        ]


async def test_the_stored_card_resource_is_reused(hass, existing_entry):
    [resource] = hass.data[LOVELACE_DATA].resources.async_items()
    assert resource["type"] == "module"
    assert resource["url"].startswith("/tplink_deco/tplink-deco-card.js?v=")
    assert resource["url"] != STORED_CARD_URL


async def test_the_card_keeps_its_url_and_type(hass_client_no_auth, existing_entry):
    client = await hass_client_no_auth()
    response = await client.get("/tplink_deco/tplink-deco-card.js")
    assert response.status == HTTPStatus.OK
    card = await response.text()
    assert 'const CARD_TYPE = "tplink-deco-card";' in card
    assert 'const INTEGRATION_PLATFORM = "tplink_deco";' in card
