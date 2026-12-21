"""Tests for the integration package entry points (``__init__``)."""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from datetime import timedelta
from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_SCAN_INTERVAL,
    CONF_TIMEOUT,
    CONF_USERNAME,
)
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC
from pytest_homeassistant.common import (
    MockConfigEntry,
    mock_device_registry,
)

from custom_components.tplink_deco import (
    async_remove_config_entry_device,
)
from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot, TpLinkDecoSnapshot
from custom_components.tplink_deco.api.errors import (
    TpLinkDecoApiClientCommunicationError,
)
from custom_components.tplink_deco.const import CONF_LINK_CLIENTS_BY_MAC, DOMAIN

from .factories import make_client, make_node

if TYPE_CHECKING:
    import pytest
    from homeassistant.core import HomeAssistant

ENTRY_ID = "tplink_deco_entry"


@dataclass
class _FakeDevice:
    """Minimal stand-in for a Home Assistant ``DeviceEntry``."""

    id: str
    config_entries: set[str]
    connections: set[tuple[str, str]] = field(default_factory=set)
    identifiers: set[tuple[str, str]] = field(default_factory=set)


async def _can_remove(
    snapshot: TpLinkDecoSnapshot | None,
    identifiers: set[tuple[str, str]],
) -> bool:
    """Run ``async_remove_config_entry_device`` for a device with ``identifiers``."""
    entry = MagicMock()
    entry.runtime_data.coordinator.data = snapshot
    device = _FakeDevice(id="dev", config_entries={ENTRY_ID}, identifiers=identifiers)
    return await async_remove_config_entry_device(MagicMock(), entry, device)


async def test_remove_rejected_for_online_client() -> None:
    """A currently connected client cannot be removed."""
    client = make_client(online=True)
    snapshot = TpLinkDecoSnapshot(clients=[client], nodes=[], performance=None)

    assert await _can_remove(snapshot, {(DOMAIN, client.mac)}) is False


async def test_remove_allowed_for_offline_client() -> None:
    """A client the router still remembers but is offline can be removed."""
    client = make_client(online=False)
    snapshot = TpLinkDecoSnapshot(clients=[client], nodes=[], performance=None)

    assert await _can_remove(snapshot, {(DOMAIN, client.mac)}) is True


async def test_remove_rejected_for_mesh_node() -> None:
    """A mesh node reported by the router cannot be removed."""
    node = make_node()
    snapshot = TpLinkDecoSnapshot(clients=[], nodes=[node], performance=None)

    assert await _can_remove(snapshot, {(DOMAIN, node.mac)}) is False


async def test_remove_allowed_for_absent_device() -> None:
    """A device no longer present in the snapshot can be removed."""
    snapshot = TpLinkDecoSnapshot(
        clients=[make_client(online=True)], nodes=[], performance=None
    )

    assert await _can_remove(snapshot, {(DOMAIN, "FF:FF:FF:FF:FF:FF")}) is True


async def test_remove_allowed_without_snapshot() -> None:
    """With no coordinator data yet, removal is permitted."""
    assert await _can_remove(None, {(DOMAIN, "AA:BB:CC:DD:EE:01")}) is True


async def test_remove_allowed_for_device_without_deco_identifier() -> None:
    """A device carrying no tplink_deco identifier can always be removed."""
    snapshot = TpLinkDecoSnapshot(
        clients=[make_client(online=True)], nodes=[], performance=None
    )

    assert await _can_remove(snapshot, {("other", "node-1")}) is True


def _refused_entities(caplog: pytest.LogCaptureFixture) -> list[str]:
    """Return the entities Home Assistant refused to add, apart from disabled ones."""
    return [
        message
        for message in caplog.messages
        if "Not adding entity" in message and "because it's disabled" not in message
    ]


def _setup_entry(*, link_clients_by_mac: bool = False) -> MockConfigEntry:
    data: dict[str, object] = {
        CONF_HOST: "192.168.0.1",
        CONF_USERNAME: "admin",
        CONF_PASSWORD: "secret",
    }
    if link_clients_by_mac:
        data[CONF_LINK_CLIENTS_BY_MAC] = True
    return MockConfigEntry(
        domain=DOMAIN,
        data=data,
        unique_id="192.168.0.1",
    )


async def test_setup_applies_the_configured_polling_fields(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """The stored update interval and request timeout reach coordinator and client."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: "192.168.0.1",
            CONF_USERNAME: "admin",
            CONF_PASSWORD: "secret",
            CONF_SCAN_INTERVAL: 90,
            CONF_TIMEOUT: 45,
        },
        unique_id="192.168.0.1",
    )
    entry.add_to_hass(hass)

    with patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class:
        client_class.return_value.get_snapshot.return_value = snapshot
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert client_class.call_args.kwargs[CONF_TIMEOUT] == 45
        assert entry.runtime_data.coordinator.update_interval == timedelta(seconds=90)

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_setup_reads_performance_after_the_first_refresh(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """Setup skips the slow performance read and fetches it right afterwards."""
    entry = _setup_entry()
    entry.add_to_hass(hass)

    with patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class:
        get_snapshot = client_class.return_value.get_snapshot
        get_snapshot.return_value = snapshot
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert [call.kwargs for call in get_snapshot.call_args_list] == [
            {"include_performance": False},
            {"include_performance": True},
        ]

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_setup_registers_nodes_before_client_devices(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A client never references a node device that does not exist yet."""
    entry = _setup_entry()
    entry.add_to_hass(hass)

    with patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class:
        client_class.return_value.get_snapshot.return_value = snapshot
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        registry = dr.async_get(hass)
        node = registry.async_get_device_by_identifier(
            (DOMAIN, snapshot.nodes[0].mac), entry.entry_id
        )
        client = registry.async_get_child_device_by_identifier(
            (DOMAIN, snapshot.clients[0].mac), entry.entry_id
        )
        assert node is not None
        assert client is not None
        assert client.parent_device_id == node.id
        assert not _refused_entities(caplog)

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_setup_keeps_each_satellite_as_its_own_device(
    hass: HomeAssistant,
) -> None:
    """Satellites joined to the same upstream radios never merge into the main node."""
    main = make_node(
        mac="AA:00:00:00:00:01",
        bssid_2g="AA:00:00:00:00:02",
        bssid_5g="AA:00:00:00:00:03",
    )
    satellites = [
        make_node(
            mac=f"BB:00:00:00:00:{index}1",
            role="slave",
            bssid_2g=f"BB:00:00:00:00:{index}2",
            bssid_5g=f"BB:00:00:00:00:{index}3",
            bssid_sta_2g=main.bssid_2g,
            bssid_sta_5g=main.bssid_5g,
        )
        for index in (1, 2)
    ]
    snapshot = TpLinkDecoSnapshot(
        clients=[], nodes=[main, *satellites], performance=None
    )
    entry = _setup_entry()
    entry.add_to_hass(hass)

    with patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class:
        client_class.return_value.get_snapshot.return_value = snapshot
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert entry.state is ConfigEntryState.LOADED
        registry = dr.async_get(hass)
        devices = [
            registry.async_get_device_by_identifier((DOMAIN, node.mac), entry.entry_id)
            for node in snapshot.nodes
        ]
        assert all(device is not None for device in devices)
        assert len({device.id for device in devices if device is not None}) == 3

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_setup_converts_existing_client_device_in_place(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A client registered before child devices keeps its id, name and entities."""
    entry = _setup_entry()
    entry.add_to_hass(hass)
    node = dr.DeviceEntry(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, snapshot.nodes[0].mac)},
        name="Living Room",
    )
    client_mac = snapshot.clients[0].mac
    client = dr.DeviceEntry(
        area_id="office",
        config_entry_id=entry.entry_id,
        connections={(CONNECTION_NETWORK_MAC, client_mac.lower())},
        identifiers={(DOMAIN, client_mac)},
        name="Phone",
        name_by_user="My Phone",
        via_device_id=node.id,
    )
    registry = mock_device_registry(hass, {node.id: node, client.id: client})
    entities = er.async_get(hass)
    tracker = entities.async_get_or_create(
        "device_tracker",
        DOMAIN,
        f"{client_mac}_tracker",
        config_entry=entry,
        device_id=client.id,
    )

    with patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class:
        client_class.return_value.get_snapshot.return_value = snapshot
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        converted = registry.async_get_child_device_by_identifier(
            (DOMAIN, client_mac), entry.entry_id
        )
        assert converted is not None
        assert converted.id == client.id
        assert converted.parent_device_id == node.id
        assert converted.name_by_user == "My Phone"
        assert converted.area_id == "office"
        tracker_after = entities.async_get(tracker.entity_id)
        assert tracker_after is not None
        assert tracker_after.device_id == client.id
        assert not _refused_entities(caplog)

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_setup_keeps_offline_child_clients_after_reload(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A reload finds the child device of an offline client and keeps its entities."""
    entry = _setup_entry()
    entry.add_to_hass(hass)
    offline_snapshot = TpLinkDecoSnapshot(
        clients=[dataclasses.replace(snapshot.clients[0], online=False)],
        nodes=snapshot.nodes,
        performance=snapshot.performance,
    )

    with patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class:
        client_class.return_value.get_snapshot.return_value = snapshot
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        client_entity_ids = {
            registered.entity_id
            for registered in er.async_entries_for_config_entry(
                er.async_get(hass), entry.entry_id
            )
            if registered.unique_id.startswith(snapshot.clients[0].mac)
            and registered.disabled_by is None
        }
        assert client_entity_ids

        client_class.return_value.get_snapshot.return_value = offline_snapshot
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

        states = [hass.states.get(entity_id) for entity_id in client_entity_ids]
        assert all(state and not state.attributes.get("restored") for state in states)
        assert not _refused_entities(caplog)

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_setup_turns_child_client_into_node_when_it_joins_the_mesh(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """A client that became a mesh node stops being a child device, without errors."""
    entry = _setup_entry()
    entry.add_to_hass(hass)
    registry = dr.async_get(hass)
    master_mac = snapshot.nodes[0].mac
    new_node_mac = "11:22:33:44:55:77"
    master_device = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, master_mac)},
    )
    registry.async_get_or_create_child(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, new_node_mac)},
        parent_device_id=master_device.id,
    )
    grown_snapshot = TpLinkDecoSnapshot(
        clients=snapshot.clients,
        nodes=[*snapshot.nodes, make_node(mac=new_node_mac, role="slave")],
        performance=snapshot.performance,
    )

    with patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class:
        client_class.return_value.get_snapshot.return_value = grown_snapshot
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert entry.state is ConfigEntryState.LOADED
        assert (
            registry.async_get_child_device_by_identifier(
                (DOMAIN, new_node_mac), entry.entry_id
            )
            is None
        )
        assert (
            registry.async_get_device_by_identifier(
                (DOMAIN, new_node_mac), entry.entry_id
            )
            is not None
        )

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_client_absent_at_startup_is_converted_when_it_returns(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A stored client the router stopped listing is nested once it reconnects."""
    entry = _setup_entry()
    entry.add_to_hass(hass)
    node = dr.DeviceEntry(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, snapshot.nodes[0].mac)},
    )
    client_mac = snapshot.clients[0].mac
    client = dr.DeviceEntry(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, client_mac)},
        via_device_id=node.id,
    )
    registry = mock_device_registry(hass, {node.id: node, client.id: client})
    empty_snapshot = TpLinkDecoSnapshot(
        clients=[],
        nodes=snapshot.nodes,
        performance=snapshot.performance,
    )

    with patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class:
        client_class.return_value.get_snapshot.return_value = empty_snapshot
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert (
            registry.async_get_device_by_identifier(
                (DOMAIN, client_mac), entry.entry_id
            )
            is not None
        )

        entry.runtime_data.coordinator.async_set_updated_data(snapshot)
        await hass.async_block_till_done()

        converted = registry.async_get_child_device_by_identifier(
            (DOMAIN, client_mac), entry.entry_id
        )
        assert converted is not None
        assert converted.id == client.id
        assert converted.parent_device_id == node.id
        assert not _refused_entities(caplog)

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_setup_links_nested_clients_by_mac_when_enabled(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """
    Turning MAC linking on turns nested clients into linkable main devices.

    The device id, name, area, labels and disabled state the user gave the
    client are kept, its entities keep their ids, and a device of another
    integration with the same MAC address becomes linked to it.
    """
    entry = _setup_entry(link_clients_by_mac=True)
    entry.add_to_hass(hass)
    registry = dr.async_get(hass)
    master_device = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, snapshot.nodes[0].mac)},
    )
    client_mac = snapshot.clients[0].mac
    child = registry.async_get_or_create_child(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, client_mac)},
        name="Bulb",
        parent_device_id=master_device.id,
    )
    area = ar.async_get(hass).async_create("Office")
    label = lr.async_get(hass).async_create("Lights")
    registry.async_update_child_device(
        child.id,
        area_id=area.id,
        disabled_by=dr.DeviceEntryDisabler.USER,
        labels={label.label_id},
        name_by_user="Desk bulb",
    )
    entities = er.async_get(hass)
    tracker = entities.async_get_or_create(
        "device_tracker",
        DOMAIN,
        f"{client_mac}_tracker",
        config_entry=entry,
        device_id=child.id,
        disabled_by=er.RegistryEntryDisabler.DEVICE,
    )
    other_entry = MockConfigEntry(domain="wiz")
    other_entry.add_to_hass(hass)
    other_device = registry.async_get_or_create(
        config_entry_id=other_entry.entry_id,
        connections={(CONNECTION_NETWORK_MAC, client_mac)},
    )

    with patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class:
        client_class.return_value.get_snapshot.return_value = snapshot
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert (
            registry.async_get_child_device_by_identifier(
                (DOMAIN, client_mac), entry.entry_id
            )
            is None
        )
        device = registry.async_get_device_by_identifier(
            (DOMAIN, client_mac), entry.entry_id
        )
        assert device is not None
        assert (CONNECTION_NETWORK_MAC, dr.format_mac(client_mac)) in (
            device.connections
        )
        assert device.id == child.id
        assert device.via_device_id == master_device.id
        assert device.name_by_user == "Desk bulb"
        assert device.area_id == area.id
        assert device.labels == {label.label_id}
        assert device.disabled_by is dr.DeviceEntryDisabler.USER
        tracker_after = entities.async_get(tracker.entity_id)
        assert tracker_after is not None
        assert tracker_after.device_id == device.id
        assert tracker_after.disabled_by is er.RegistryEntryDisabler.DEVICE
        linked = registry.async_get_devices(connections=device.connections)
        assert other_device.id in {linked_device.id for linked_device in linked}
        assert not _refused_entities(caplog)

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_setup_nests_linked_clients_again_when_disabled(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Turning MAC linking off nests the client again, dropping its MAC."""
    entry = _setup_entry()
    entry.add_to_hass(hass)
    master_device = dr.DeviceEntry(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, snapshot.nodes[0].mac)},
    )
    client_mac = snapshot.clients[0].mac
    linked = dr.DeviceEntry(
        config_entry_id=entry.entry_id,
        connections={(CONNECTION_NETWORK_MAC, client_mac.lower())},
        identifiers={(DOMAIN, client_mac)},
        via_device_id=master_device.id,
    )
    registry = mock_device_registry(
        hass, {master_device.id: master_device, linked.id: linked}
    )

    with patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class:
        client_class.return_value.get_snapshot.return_value = snapshot
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        nested = registry.async_get_child_device_by_identifier(
            (DOMAIN, client_mac), entry.entry_id
        )
        assert nested is not None
        assert nested.id == linked.id
        assert nested.parent_device_id == master_device.id
        assert not _refused_entities(caplog)

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_setup_drops_the_removed_link_devices_option(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """An entry that disabled the removed option migrates and links its nodes."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**_setup_entry().data, "link_devices_by_mac": False},
        minor_version=1,
        unique_id="192.168.0.1",
        version=1,
    )
    entry.add_to_hass(hass)

    with patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class:
        client_class.return_value.get_snapshot.return_value = snapshot
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert entry.state is ConfigEntryState.LOADED
        assert entry.minor_version == 2
        assert "link_devices_by_mac" not in entry.data
        node_mac = snapshot.nodes[0].mac
        node = dr.async_get(hass).async_get_device_by_identifier(
            (DOMAIN, node_mac), entry.entry_id
        )
        assert node is not None
        assert (CONNECTION_NETWORK_MAC, node_mac.lower()) in node.connections

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


def _app_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: "192.168.0.1",
            CONF_USERNAME: "admin",
            CONF_PASSWORD: "secret",
            "app_email": "owner@example.com",
            "app_password": "tplink",
        },
        unique_id="192.168.0.1",
    )


async def test_setup_without_tplink_id_skips_the_app_protocol(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """Entries without a TP-Link ID keep working with the web API only."""
    entry = _setup_entry()
    entry.add_to_hass(hass)
    with (
        patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class,
        patch("custom_components.tplink_deco.TpLinkDecoAppApiClient") as app_class,
    ):
        client_class.return_value.get_snapshot.return_value = snapshot
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert entry.runtime_data.app_coordinator is None
        app_class.assert_not_called()
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_setup_with_tplink_id_polls_the_app_protocol(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """A TP-Link ID adds a coordinator for the app-only settings."""
    entry = _app_entry()
    entry.add_to_hass(hass)
    app_snapshot = TpLinkDecoAppSnapshot(beamforming=True)
    with (
        patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class,
        patch("custom_components.tplink_deco.TpLinkDecoAppApiClient") as app_class,
    ):
        client_class.return_value.get_snapshot.return_value = snapshot
        app_class.return_value.get_snapshot.return_value = app_snapshot
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert app_class.call_args.kwargs["email"] == "owner@example.com"
        app_coordinator = entry.runtime_data.app_coordinator
        assert app_coordinator is not None
        assert app_coordinator.data == app_snapshot
        assert app_coordinator.update_interval == timedelta(minutes=5)
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_setup_survives_an_unreachable_app_protocol(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """A failing TMP login leaves the web-API entities working."""
    entry = _app_entry()
    entry.add_to_hass(hass)
    with (
        patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class,
        patch("custom_components.tplink_deco.TpLinkDecoAppApiClient") as app_class,
    ):
        client_class.return_value.get_snapshot.return_value = snapshot
        app_class.return_value.get_snapshot.side_effect = (
            TpLinkDecoApiClientCommunicationError("gone")
        )
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert entry.state is ConfigEntryState.LOADED
        assert entry.runtime_data.app_coordinator.last_update_success is False
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


async def test_setup_with_tplink_id_sends_client_renames_to_the_router(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """Renaming a client device after setup renames it on the router."""
    entry = _app_entry()
    entry.add_to_hass(hass)
    client_mac = snapshot.clients[0].mac
    with (
        patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class,
        patch("custom_components.tplink_deco.TpLinkDecoAppApiClient") as app_class,
    ):
        client_class.return_value.get_snapshot.return_value = snapshot
        app_class.return_value.get_snapshot.return_value = TpLinkDecoAppSnapshot()
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        registry = dr.async_get(hass)
        device = registry.async_get_child_device_by_identifier(
            (DOMAIN, client_mac), entry.entry_id
        ) or registry.async_get_device_by_identifier(
            (DOMAIN, client_mac), entry.entry_id
        )
        assert device is not None
        if isinstance(device, dr.ChildDeviceEntry):
            registry.async_update_child_device(device.id, name_by_user="Lamp")
        else:
            registry.async_update_device(device.id, name_by_user="Lamp")
        await hass.async_block_till_done()

        action = app_class.return_value.execute.call_args.args[0]
        app = MagicMock()
        action(app)
        app.clients.set_client_name.assert_called_once_with(client_mac, "Lamp")

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
