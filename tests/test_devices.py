"""Tests for the base device classes."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC
from homeassistant.helpers.typing import Undefined
from pytest_homeassistant.common import MockConfigEntry

from custom_components.tplink_deco.api import TpLinkDecoSnapshot
from custom_components.tplink_deco.const import (
    CONF_LINK_CLIENTS_BY_MAC,
    DOMAIN,
    MANUFACTURER,
)
from custom_components.tplink_deco.device import (
    TpLinkDecoClientDevice,
    TpLinkDecoDecoDevice,
)

from .factories import make_client, make_node, make_performance

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from tplink_deco_api import ClientDevice


def _coordinator(
    snapshot: TpLinkDecoSnapshot | None,
    *,
    entry_id: str = "entry",
    data: dict[str, object] | None = None,
) -> MagicMock:
    mock = MagicMock()
    mock.data = snapshot
    mock.last_update_success = True
    mock.config_entry.entry_id = entry_id
    mock.config_entry.data = data or {}
    mock.config_entry.runtime_data.client_node_coordinator.data = {}
    return mock


def _client_device_in_hass(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
    client: ClientDevice,
    entry: MockConfigEntry,
) -> TpLinkDecoClientDevice:
    device = TpLinkDecoClientDevice(
        _coordinator(snapshot, entry_id=entry.entry_id, data=dict(entry.data)),
        client,
    )
    device.hass = hass
    return device


async def test_client_device_info_links_to_master(hass: HomeAssistant) -> None:
    """The client device_info points to the registered master node device."""
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    client = make_client(mac="AA:11:22:33:44:55", name="Phone")
    master = make_node(mac="DD:EE:FF:00:11:22", role="master")
    master_device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, master.mac)},
    )
    snapshot = TpLinkDecoSnapshot(clients=[client], nodes=[master], performance=None)
    device = _client_device_in_hass(hass, snapshot, client, entry)

    info = device.device_info
    assert isinstance(info, dr.ChildDeviceInfo)
    assert info.identifiers == {(DOMAIN, client.mac)}
    assert info.parent_device_id == master_device.id
    assert info.name == "Phone"


async def test_client_device_info_links_by_mac_when_enabled(
    hass: HomeAssistant,
) -> None:
    """With MAC linking on, a client is a main device carrying its MAC."""
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_LINK_CLIENTS_BY_MAC: True})
    entry.add_to_hass(hass)
    client = make_client(mac="AA:11:22:33:44:55", name="Bulb")
    master = make_node(mac="DD:EE:FF:00:11:22", role="master")
    master_device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, master.mac)},
    )
    snapshot = TpLinkDecoSnapshot(clients=[client], nodes=[master], performance=None)
    device = _client_device_in_hass(hass, snapshot, client, entry)

    info = device.device_info
    assert isinstance(info, dr.DeviceInfo)
    assert info.identifiers == {(DOMAIN, client.mac)}
    assert info.connections == {(CONNECTION_NETWORK_MAC, client.mac)}
    assert info.via_device_id == master_device.id
    assert info.name == "Bulb"


async def test_client_device_info_links_by_mac_without_master(
    hass: HomeAssistant,
) -> None:
    """With MAC linking on and no master registered, the MAC is still carried."""
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_LINK_CLIENTS_BY_MAC: True})
    entry.add_to_hass(hass)
    client = make_client(mac="AA:11:22:33:44:55")
    snapshot = TpLinkDecoSnapshot(clients=[client], nodes=[], performance=None)
    device = _client_device_in_hass(hass, snapshot, client, entry)

    info = device.device_info
    assert isinstance(info, dr.DeviceInfo)
    assert info.connections == {(CONNECTION_NETWORK_MAC, client.mac)}
    assert info.via_device_id is Undefined


async def test_client_device_info_keeps_parent_after_master_change(
    hass: HomeAssistant,
) -> None:
    """A client stays under its first parent, since reparenting is refused."""
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    client = make_client(mac="AA:11:22:33:44:55")
    former_master = make_node(mac="DD:EE:FF:00:11:22", role="slave")
    current_master = make_node(mac="DD:EE:FF:00:11:33", role="master")
    registry = dr.async_get(hass)
    former_master_device = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, former_master.mac)},
    )
    registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, current_master.mac)},
    )
    registry.async_get_or_create_child(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, client.mac)},
        parent_device_id=former_master_device.id,
    )
    snapshot = TpLinkDecoSnapshot(
        clients=[client],
        nodes=[former_master, current_master],
        performance=None,
    )
    device = _client_device_in_hass(hass, snapshot, client, entry)

    info = device.device_info
    assert isinstance(info, dr.ChildDeviceInfo)
    assert info.parent_device_id == former_master_device.id


async def test_client_device_info_shares_the_device_of_a_node_with_its_mac(
    hass: HomeAssistant,
) -> None:
    """A client reported with a node's MAC is not nested, as that device is a node."""
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    client = make_client(mac="DD:EE:FF:00:11:22")
    master = make_node(mac="DD:EE:FF:00:11:22", role="master")
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, master.mac)},
    )
    snapshot = TpLinkDecoSnapshot(clients=[client], nodes=[master], performance=None)
    device = _client_device_in_hass(hass, snapshot, client, entry)

    assert isinstance(device.device_info, dr.DeviceInfo)


async def test_client_device_info_without_master_node(hass: HomeAssistant) -> None:
    """device_info returns a main device when no master is present."""
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    client = make_client()
    snapshot = TpLinkDecoSnapshot(clients=[client], nodes=[], performance=None)
    device = _client_device_in_hass(hass, snapshot, client, entry)
    assert isinstance(device.device_info, dr.DeviceInfo)


async def test_client_device_info_without_registered_master(
    hass: HomeAssistant,
) -> None:
    """device_info drops the link when the master node has no registry entry."""
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    client = make_client()
    master = make_node(role="master")
    snapshot = TpLinkDecoSnapshot(clients=[client], nodes=[master], performance=None)
    device = _client_device_in_hass(hass, snapshot, client, entry)
    assert isinstance(device.device_info, dr.DeviceInfo)


async def test_client_device_info_without_snapshot(hass: HomeAssistant) -> None:
    """device_info has no parent before the first successful refresh."""
    client = make_client()
    device = TpLinkDecoClientDevice(_coordinator(None), client)
    device.hass = hass
    assert isinstance(device.device_info, dr.DeviceInfo)


def test_client_available_when_present() -> None:
    """Available is true when the client appears in the snapshot."""
    client = make_client()
    snapshot = TpLinkDecoSnapshot(clients=[client], nodes=[], performance=None)
    device = TpLinkDecoClientDevice(_coordinator(snapshot), client)
    assert device.available is True


def test_client_unavailable_when_absent_from_snapshot() -> None:
    """Available is false when the client isn't in the (grace-augmented) snapshot."""
    client = make_client()
    snapshot = TpLinkDecoSnapshot(clients=[], nodes=[], performance=None)
    device = TpLinkDecoClientDevice(_coordinator(snapshot), client)
    assert device.available is False
    assert device.client is None


def test_deco_device_info_excludes_station_bssids() -> None:
    """Deco device_info exposes the node MAC and its own AP BSSIDs only."""
    node = make_node(
        mac="AA:BB:CC:00:00:01",
        bssid_2g="AA:BB:CC:00:00:02",
        bssid_5g="AA:BB:CC:00:00:03",
        bssid_sta_2g="AA:BB:CC:00:00:04",
        bssid_sta_5g="AA:BB:CC:00:00:05",
    )
    snapshot = TpLinkDecoSnapshot(clients=[], nodes=[node], performance=None)
    device = TpLinkDecoDecoDevice(_coordinator(snapshot), node)

    info = device.device_info
    assert info is not None
    macs = {mac for kind, mac in info.connections if kind == CONNECTION_NETWORK_MAC}
    assert macs == {
        "AA:BB:CC:00:00:01",
        "AA:BB:CC:00:00:02",
        "AA:BB:CC:00:00:03",
    }
    assert info.manufacturer == MANUFACTURER
    assert info.model == node.device_model
    assert info.sw_version == node.software_ver


def test_deco_device_uses_custom_nickname_when_present() -> None:
    """Custom nickname overrides the default nickname."""
    node = make_node(nickname="Default", custom_nickname="Office")
    snapshot = TpLinkDecoSnapshot(clients=[], nodes=[node], performance=None)
    device = TpLinkDecoDecoDevice(_coordinator(snapshot), node)
    info = device.device_info
    assert info is not None
    assert info.name == "Office"


def test_deco_unavailable_when_node_missing() -> None:
    """The Deco device is unavailable when removed from the snapshot."""
    node = make_node()
    snapshot = TpLinkDecoSnapshot(clients=[], nodes=[], performance=make_performance())
    device = TpLinkDecoDecoDevice(_coordinator(snapshot), node)
    assert device.available is False
    assert device.node is None


def test_client_property_none_before_first_refresh() -> None:
    """The client property returns None while the coordinator has no data."""
    client = make_client()
    coordinator = _coordinator(
        TpLinkDecoSnapshot(clients=[], nodes=[], performance=None)
    )
    coordinator.data = None
    device = TpLinkDecoClientDevice(coordinator, client)
    assert device.client is None
    assert device.available is False


def test_node_property_none_before_first_refresh() -> None:
    """The node property returns None while the coordinator has no data."""
    node = make_node()
    coordinator = _coordinator(
        TpLinkDecoSnapshot(clients=[], nodes=[], performance=None)
    )
    coordinator.data = None
    device = TpLinkDecoDecoDevice(coordinator, node)
    assert device.node is None
    assert device.available is False
