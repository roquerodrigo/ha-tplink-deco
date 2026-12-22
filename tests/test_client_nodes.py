"""Tests for the association of each client to the node it is connected to."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch

import pytest
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry
from tplink_deco_api.exceptions import ApiError, TransportError

from custom_components.tplink_deco.api import TpLinkDecoApiClient, TpLinkDecoSnapshot
from custom_components.tplink_deco.api.errors import (
    TpLinkDecoApiClientCommunicationError,
)
from custom_components.tplink_deco.const import CONF_LINK_CLIENTS_BY_MAC, DOMAIN

from .factories import make_client, make_node

if TYPE_CHECKING:
    from collections.abc import Generator

    from homeassistant.core import HomeAssistant
    from tplink_deco_api import ClientDevice

MASTER = "11:22:33:44:55:01"
SATELLITE = "11:22:33:44:55:02"
OFFLINE = "11:22:33:44:55:03"
PHONE = "AA:BB:CC:DD:EE:01"
BULB = "AA:BB:CC:DD:EE:02"

STALE_CLIENTS = [
    make_client(mac=f"FF:00:00:00:00:{index:02X}", wire_type="unknown", online=False)
    for index in range(50)
]


def _router_mac(mac: str) -> str:
    return mac.replace(":", "-")


def _session(clients_by_node: dict[str, list[ClientDevice]]) -> MagicMock:
    """Return a session that only knows nodes by their hyphenated MAC address."""
    answers = {_router_mac(mac): clients for mac, clients in clients_by_node.items()}
    session = MagicMock()
    session.request.return_value = {
        "device_list": [
            {
                "mac": _router_mac(mac),
                "group_status": "disconnected" if mac == OFFLINE else "connected",
            }
            for mac in clients_by_node
        ]
    }
    session.get_client_list.side_effect = lambda mac: [*answers[mac], *STALE_CLIENTS]
    return session


def _read(*sessions: MagicMock) -> dict[str, frozenset[str]]:
    with patch(
        "custom_components.tplink_deco.api.client.DecoClient",
        MagicMock(side_effect=list(sessions)),
    ):
        return TpLinkDecoApiClient("host", "user", "pass").get_clients_by_node()


def test_disconnected_clients_repeated_by_every_node_are_dropped() -> None:
    """The 50 known but disconnected clients each node repeats are left out."""
    session = _session(
        {MASTER: [make_client(mac=PHONE)], SATELLITE: [make_client(mac=BULB)]}
    )

    assert _read(session) == {
        MASTER: frozenset({PHONE}),
        SATELLITE: frozenset({BULB}),
    }


def test_offline_nodes_are_not_queried() -> None:
    """A disconnected node only lists stale clients, so it is not asked."""
    session = _session({MASTER: [make_client(mac=PHONE)], OFFLINE: []})

    assert set(_read(session)) == {MASTER}
    session.get_client_list.assert_called_once_with(_router_mac(MASTER))


def test_session_lost_midway_is_renewed() -> None:
    """Another login kicking the session out does not lose the reading."""
    clients_by_node = {
        MASTER: [make_client(mac=PHONE)],
        SATELLITE: [make_client(mac=BULB)],
    }
    dropped = _session(clients_by_node)
    dropped.get_client_list.side_effect = [[make_client(mac=PHONE)], ApiError(-40401)]

    assert _read(dropped, _session(clients_by_node)) == {
        MASTER: frozenset({PHONE}),
        SATELLITE: frozenset({BULB}),
    }


def test_unreachable_router_is_reported() -> None:
    """A failure unrelated to the session is mapped to the integration's errors."""
    session = _session({MASTER: []})
    session.request.side_effect = TransportError("boom", status_code=500)

    with pytest.raises(TpLinkDecoApiClientCommunicationError):
        _read(session)


def test_unexpected_node_list_yields_no_association() -> None:
    """A model answering without a node list leaves every client unassociated."""
    session = _session({})
    session.request.return_value = {}

    assert _read(session) == {}


@pytest.fixture
def mesh_snapshot() -> TpLinkDecoSnapshot:
    """Return a mesh with two nodes, two connected clients and the stale ones."""
    return TpLinkDecoSnapshot(
        clients=[
            make_client(mac=PHONE, name="Phone"),
            make_client(mac=BULB, name="Bulb"),
            *STALE_CLIENTS,
        ],
        nodes=[
            make_node(mac=MASTER, nickname="Sala", bssid_2g="", bssid_5g=""),
            make_node(
                mac=SATELLITE,
                role="slave",
                custom_nickname="Suite",
                bssid_2g="",
                bssid_5g="",
            ),
        ],
        performance=None,
    )


@pytest.fixture
def router(mesh_snapshot: TpLinkDecoSnapshot) -> Generator[MagicMock]:
    """Patch the API client with a router serving the mesh."""
    with patch("custom_components.tplink_deco.TpLinkDecoApiClient") as client_class:
        router = client_class.return_value
        router.get_snapshot.return_value = mesh_snapshot
        router.get_clients_by_node.return_value = {
            MASTER: frozenset({PHONE}),
            SATELLITE: frozenset({BULB}),
        }
        yield router


async def _setup(hass: HomeAssistant, *, link_by_mac: bool = True) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: "192.168.0.1",
            CONF_USERNAME: "admin",
            CONF_PASSWORD: "secret",
            CONF_LINK_CLIENTS_BY_MAC: link_by_mac,
        },
        unique_id="192.168.0.1",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry


def _via(hass: HomeAssistant, entry: MockConfigEntry, client_mac: str) -> str | None:
    """Return the MAC address of the node a client device hangs from."""
    registry = dr.async_get(hass)
    device = registry.async_get_device_by_identifier(
        (DOMAIN, client_mac), entry.entry_id
    )
    assert device is not None
    if device.via_device_id is None:
        return None
    node = registry.async_get(device.via_device_id)
    assert node is not None
    return next(mac for domain, mac in node.identifiers if domain == DOMAIN)


def _node_state(hass: HomeAssistant, client_mac: str) -> str | None:
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{client_mac}_node"
    )
    if entity_id is None:
        return None
    state = hass.states.get(entity_id)
    return state.state if state else None


async def test_clients_hang_from_the_node_they_are_connected_to(
    hass: HomeAssistant, router: MagicMock
) -> None:
    """Each client is placed on its node, and stale clients on none."""
    entry = await _setup(hass)

    assert _via(hass, entry, PHONE) == MASTER
    assert _via(hass, entry, BULB) == SATELLITE
    assert _node_state(hass, PHONE) == "Sala"
    assert _node_state(hass, BULB) == "Suite"
    assert _node_state(hass, STALE_CLIENTS[0].mac) is None

    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_client_moves_when_it_changes_node(
    hass: HomeAssistant, router: MagicMock
) -> None:
    """The device and the sensor follow the client without a reload."""
    entry = await _setup(hass)
    router.get_clients_by_node.return_value = {
        MASTER: frozenset(),
        SATELLITE: frozenset({PHONE, BULB}),
    }

    await entry.runtime_data.client_node_coordinator.async_refresh()
    await hass.async_block_till_done()

    assert _via(hass, entry, PHONE) == SATELLITE
    assert _node_state(hass, PHONE) == "Suite"

    assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize(
    "clients_by_node",
    [
        {MASTER: frozenset({PHONE, BULB}), SATELLITE: frozenset({PHONE, BULB})},
        {MASTER: frozenset(), SATELLITE: frozenset()},
    ],
    ids=["listed-by-both", "listed-by-none"],
)
async def test_ambiguous_client_keeps_its_last_node(
    hass: HomeAssistant,
    router: MagicMock,
    clients_by_node: dict[str, frozenset[str]],
) -> None:
    """A roaming client stays on its last known node until it settles."""
    entry = await _setup(hass)
    router.get_clients_by_node.return_value = clients_by_node

    await entry.runtime_data.client_node_coordinator.async_refresh()
    await hass.async_block_till_done()

    assert _via(hass, entry, PHONE) == MASTER
    assert _via(hass, entry, BULB) == SATELLITE

    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_failed_reading_keeps_polling_and_the_last_nodes(
    hass: HomeAssistant, router: MagicMock
) -> None:
    """A failed reading leaves the entities and the association untouched."""
    entry = await _setup(hass)
    router.get_clients_by_node.side_effect = TpLinkDecoApiClientCommunicationError("x")

    await entry.runtime_data.client_node_coordinator.async_refresh()
    await hass.async_block_till_done()

    assert entry.runtime_data.coordinator.last_update_success
    assert _node_state(hass, BULB) == "Suite"

    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_reload_keeps_the_node_until_the_first_reading(
    hass: HomeAssistant, router: MagicMock
) -> None:
    """Restarting does not send every client back to the main node."""
    entry = await _setup(hass)
    router.get_clients_by_node.side_effect = TpLinkDecoApiClientCommunicationError("x")

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)

    assert _via(hass, entry, BULB) == SATELLITE
    assert _node_state(hass, BULB) == "unknown"

    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_disconnected_client_shows_no_node(
    hass: HomeAssistant, router: MagicMock, mesh_snapshot: TpLinkDecoSnapshot
) -> None:
    """The sensor is unknown while the client is offline."""
    entry = await _setup(hass)
    router.get_snapshot.return_value = TpLinkDecoSnapshot(
        clients=[
            dataclasses.replace(client, online=False)
            for client in mesh_snapshot.clients
        ],
        nodes=mesh_snapshot.nodes,
        performance=None,
    )

    await entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()

    assert _node_state(hass, BULB) == "unknown"
    assert _via(hass, entry, BULB) == SATELLITE

    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_nested_clients_stay_under_the_main_node(
    hass: HomeAssistant, router: MagicMock
) -> None:
    """Without MAC linking the sensor works, and child devices do not move."""
    entry = await _setup(hass, link_by_mac=False)
    registry = dr.async_get(hass)
    master = registry.async_get_device_by_identifier((DOMAIN, MASTER), entry.entry_id)
    child = registry.async_get_child_device_by_identifier(
        (DOMAIN, BULB), entry.entry_id
    )

    assert master is not None
    assert child is not None
    assert child.parent_device_id == master.id
    assert _node_state(hass, BULB) == "Suite"

    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_turning_linking_on_keeps_ids_and_moves_clients(
    hass: HomeAssistant, router: MagicMock
) -> None:
    """Existing devices and entities keep their ids when clients start moving."""
    entry = await _setup(hass, link_by_mac=False)
    entities = er.async_get(hass)
    before = {
        entity.unique_id: (entity.entity_id, entity.device_id)
        for entity in er.async_entries_for_config_entry(entities, entry.entry_id)
    }

    hass.config_entries.async_update_entry(
        entry, data={**entry.data, CONF_LINK_CLIENTS_BY_MAC: True}
    )
    await hass.async_block_till_done(wait_background_tasks=True)

    after = {
        entity.unique_id: (entity.entity_id, entity.device_id)
        for entity in er.async_entries_for_config_entry(entities, entry.entry_id)
    }
    assert after == before
    assert _via(hass, entry, BULB) == SATELLITE

    assert await hass.config_entries.async_unload(entry.entry_id)
