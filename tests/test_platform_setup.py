"""Tests for the async_setup_entry of each platform."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pytest
from tplink_deco_api import NetworkQuality

from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot, TpLinkDecoSnapshot
from custom_components.tplink_deco.binary_sensor import (
    async_setup_entry as async_setup_binary_sensor,
)
from custom_components.tplink_deco.button import (
    async_setup_entry as async_setup_button,
)
from custom_components.tplink_deco.device_tracker import (
    async_setup_entry as async_setup_tracker,
)
from custom_components.tplink_deco.select import (
    async_setup_entry as async_setup_select,
)
from custom_components.tplink_deco.sensor import (
    async_setup_entry as async_setup_sensor,
)
from custom_components.tplink_deco.switch import (
    async_setup_entry as async_setup_switch,
)
from custom_components.tplink_deco.update import (
    async_setup_entry as async_setup_update,
)

from .factories import make_client, make_node

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def _entry_with_snapshot(snapshot: TpLinkDecoSnapshot) -> MagicMock:
    """Build a config entry whose runtime_data exposes a coordinator."""
    coordinator = MagicMock()
    coordinator.data = snapshot
    coordinator.async_add_listener = MagicMock(return_value=lambda: None)
    entry = MagicMock()
    entry.runtime_data.coordinator = coordinator
    entry.runtime_data.app_coordinator = None
    return entry


@pytest.mark.parametrize(
    ("setup", "expected_count"),
    [
        (async_setup_sensor, 6 + 7),
        (async_setup_binary_sensor, 1 + 1),
        (async_setup_tracker, 1),
    ],
)
async def test_platform_registers_entities_for_initial_snapshot(
    hass: HomeAssistant, setup: object, expected_count: int
) -> None:
    """Each platform registers entities for clients and nodes already present."""
    snapshot = TpLinkDecoSnapshot(
        clients=[make_client()],
        nodes=[make_node(role="master")],
        performance=None,
    )
    entry = _entry_with_snapshot(snapshot)
    added: list[object] = []

    def add_entities(items: object) -> None:
        added.extend(list(items))

    await setup(hass, entry, add_entities)
    assert len(added) == expected_count


async def test_sensor_platform_skips_master_only_sensors_for_satellites(
    hass: HomeAssistant,
) -> None:
    """Satellite Deco nodes get only base sensors (no CPU/memory/clients)."""
    snapshot = TpLinkDecoSnapshot(
        clients=[],
        nodes=[make_node(role="slave", mac="11:22:33:44:55:66")],
        performance=None,
    )
    entry = _entry_with_snapshot(snapshot)
    added: list[object] = []
    await async_setup_sensor(hass, entry, added.extend)
    assert len(added) == 2


async def test_platform_listener_registers_new_clients_on_update(
    hass: HomeAssistant,
) -> None:
    """The registered listener picks up clients that appear later."""
    snapshot = TpLinkDecoSnapshot(clients=[], nodes=[], performance=None)
    entry = _entry_with_snapshot(snapshot)
    coordinator = entry.runtime_data.coordinator

    captured_listener: list[object] = []

    def capture_listener(callback: object) -> object:
        captured_listener.append(callback)
        return lambda: None

    coordinator.async_add_listener = capture_listener
    added: list[object] = []
    await async_setup_tracker(hass, entry, added.extend)
    assert added == []

    coordinator.data = TpLinkDecoSnapshot(
        clients=[make_client(mac="AA:00:00:00:00:99")],
        nodes=[],
        performance=None,
    )
    captured_listener[0]()
    assert len(added) == 1


@pytest.mark.parametrize(
    ("setup", "expected_count"),
    [
        (async_setup_switch, 1 + 1),
        (async_setup_select, 1 + 1),
        (async_setup_button, 2 + 2),
        (async_setup_update, 1),
        (async_setup_sensor, 6 + 7 + 1 + 2 + 1),
    ],
)
async def test_app_platforms_register_supported_entities(
    hass: HomeAssistant, setup: object, expected_count: int
) -> None:
    """With a TP-Link ID, each platform adds the app entities the router offers."""
    entry = _entry_with_snapshot(
        TpLinkDecoSnapshot(
            clients=[make_client()], nodes=[make_node(role="master")], performance=None
        )
    )
    app_coordinator = MagicMock()
    app_coordinator.data = TpLinkDecoAppSnapshot(
        beamforming=True,
        coverage_type="auto",
        network_quality=NetworkQuality(state="idle", checks={}),
    )
    entry.runtime_data.app_coordinator = app_coordinator
    added: list[object] = []

    def add_entities(items: object) -> None:
        added.extend(list(items))

    await setup(hass, entry, add_entities)
    assert len(added) == expected_count
