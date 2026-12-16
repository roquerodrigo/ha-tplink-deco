"""Tests for sending client names given in Home Assistant to the router."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, MagicMock

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant.common import MockConfigEntry

from custom_components.tplink_deco.api import TpLinkDecoSnapshot
from custom_components.tplink_deco.client_name_push import TpLinkDecoClientNamePush
from custom_components.tplink_deco.const import DOMAIN

from .factories import make_client, make_node

if TYPE_CHECKING:
    import pytest
    from homeassistant.core import HomeAssistant

CLIENT_MAC = "AA:BB:CC:DD:EE:01"
NODE_MAC = "11:22:33:44:55:66"


def _entry(hass: HomeAssistant, *, with_app: bool = True) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    runtime = MagicMock()
    runtime.coordinator.data = TpLinkDecoSnapshot(
        clients=[make_client(mac=CLIENT_MAC, name="Phone")],
        nodes=[make_node(mac=NODE_MAC)],
        performance=None,
    )
    runtime.app_coordinator = MagicMock() if with_app else None
    if with_app:
        runtime.app_coordinator.async_execute = AsyncMock()
    entry.runtime_data = runtime
    return entry


def _register(hass: HomeAssistant, entry: MockConfigEntry, mac: str) -> str:
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, mac)},
    )
    return device.id


async def _rename(hass: HomeAssistant, device_id: str, name: str | None) -> None:
    dr.async_get(hass).async_update_device(device_id, name_by_user=name)
    await hass.async_block_till_done()


def _pushed_names(entry: MockConfigEntry) -> list[tuple[str, str]]:
    """Return the (mac, name) pairs the push asked the router to set."""
    pushed = []
    for call in entry.runtime_data.app_coordinator.async_execute.await_args_list:
        app = MagicMock()
        call.args[0](app)
        pushed.extend(
            (rename.args[0], rename.args[1])
            for rename in app.clients.set_client_name.call_args_list
        )
    return pushed


async def test_renaming_a_client_sends_the_name_to_the_router(
    hass: HomeAssistant,
) -> None:
    """A name given to a client device in Home Assistant goes to the router."""
    entry = _entry(hass)
    device_id = _register(hass, entry, CLIENT_MAC)
    TpLinkDecoClientNamePush(hass, entry).register()

    await _rename(hass, device_id, "Bombilla cocina")

    assert _pushed_names(entry) == [(CLIENT_MAC, "Bombilla cocina")]


async def test_renaming_a_nested_client_sends_the_name_to_the_router(
    hass: HomeAssistant,
) -> None:
    """A client nested under its Deco is renamed on the router too."""
    entry = _entry(hass)
    registry = dr.async_get(hass)
    node_id = _register(hass, entry, NODE_MAC)
    child = registry.async_get_or_create_child(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, CLIENT_MAC)},
        parent_device_id=node_id,
    )
    TpLinkDecoClientNamePush(hass, entry).register()

    registry.async_update_child_device(child.id, name_by_user="Lamp")
    await hass.async_block_till_done()

    assert _pushed_names(entry) == [(CLIENT_MAC, "Lamp")]


async def test_clearing_the_name_leaves_the_router_alone(hass: HomeAssistant) -> None:
    """Going back to the router's own name sends nothing."""
    entry = _entry(hass)
    device_id = _register(hass, entry, CLIENT_MAC)
    await _rename(hass, device_id, "Lamp")
    TpLinkDecoClientNamePush(hass, entry).register()

    await _rename(hass, device_id, None)

    assert _pushed_names(entry) == []


async def test_a_name_the_router_already_has_is_not_sent(hass: HomeAssistant) -> None:
    """Renaming a client to the name the router reports sends nothing."""
    entry = _entry(hass)
    device_id = _register(hass, entry, CLIENT_MAC)
    TpLinkDecoClientNamePush(hass, entry).register()

    await _rename(hass, device_id, "Phone")

    assert _pushed_names(entry) == []


async def test_renaming_a_deco_is_not_sent_as_a_client(hass: HomeAssistant) -> None:
    """A Deco node is not a client, so its name is not sent."""
    entry = _entry(hass)
    device_id = _register(hass, entry, NODE_MAC)
    TpLinkDecoClientNamePush(hass, entry).register()

    await _rename(hass, device_id, "Salón")

    assert _pushed_names(entry) == []


async def test_other_changes_are_not_sent(hass: HomeAssistant) -> None:
    """Changing anything but the name sends nothing."""
    entry = _entry(hass)
    device_id = _register(hass, entry, CLIENT_MAC)
    TpLinkDecoClientNamePush(hass, entry).register()

    area = ar.async_get(hass).async_create("Kitchen")
    dr.async_get(hass).async_update_device(device_id, area_id=area.id)
    await hass.async_block_till_done()

    assert _pushed_names(entry) == []


async def test_devices_of_other_entries_are_ignored(hass: HomeAssistant) -> None:
    """Renaming a device of another integration sends nothing."""
    entry = _entry(hass)
    other = MockConfigEntry(domain="wiz")
    other.add_to_hass(hass)
    device_id = (
        dr.async_get(hass)
        .async_get_or_create(
            config_entry_id=other.entry_id,
            identifiers={("wiz", CLIENT_MAC)},
        )
        .id
    )
    TpLinkDecoClientNamePush(hass, entry).register()

    await _rename(hass, device_id, "Lamp")

    assert _pushed_names(entry) == []


async def test_without_a_tplink_id_nothing_is_sent(hass: HomeAssistant) -> None:
    """Without the app protocol the router cannot be renamed, so nothing happens."""
    entry = _entry(hass, with_app=False)
    device_id = _register(hass, entry, CLIENT_MAC)
    TpLinkDecoClientNamePush(hass, entry).register()

    await _rename(hass, device_id, "Lamp")

    assert entry.runtime_data.app_coordinator is None


async def test_a_refused_rename_is_logged(
    hass: HomeAssistant,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A rename the router refuses is logged and does not break the registry."""
    entry = _entry(hass)
    entry.runtime_data.app_coordinator.async_execute.side_effect = HomeAssistantError(
        "refused"
    )
    device_id = _register(hass, entry, CLIENT_MAC)
    TpLinkDecoClientNamePush(hass, entry).register()

    await _rename(hass, device_id, "Lamp")

    assert "Failed to rename client AA:BB:CC:DD:EE:01 on the router" in caplog.text
    device = dr.async_get(hass).async_get(device_id)
    assert device is not None
    assert device.name_by_user == "Lamp"


async def test_unloading_stops_sending(hass: HomeAssistant) -> None:
    """Once the entry unloads, renames are no longer sent."""
    entry = _entry(hass)
    device_id = _register(hass, entry, CLIENT_MAC)
    unsubscribe = TpLinkDecoClientNamePush(hass, entry).register()
    unsubscribe()

    await _rename(hass, device_id, "Lamp")

    assert _pushed_names(entry) == []
