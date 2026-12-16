"""Tests for the per-client mesh switch."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot, TpLinkDecoSnapshot
from custom_components.tplink_deco.switch.client_mesh import TpLinkDecoClientMeshSwitch

from .factories import make_client

ROAMING = make_client(mac="AA:BB:CC:DD:EE:01", client_mesh=True)


def _coordinator(app: TpLinkDecoAppSnapshot | None) -> MagicMock:
    coordinator = MagicMock()
    coordinator.data = TpLinkDecoSnapshot(clients=[ROAMING], nodes=[], performance=None)
    coordinator.last_update_success = True
    app_coordinator = coordinator.config_entry.runtime_data.app_coordinator
    app_coordinator.data = app
    app_coordinator.async_execute = AsyncMock()
    return coordinator


async def test_client_mesh_switch() -> None:
    """The switch shows the client's mesh roaming and changes only that client."""
    coordinator = _coordinator(TpLinkDecoAppSnapshot())
    switch = TpLinkDecoClientMeshSwitch(coordinator, ROAMING)
    assert switch.unique_id == f"{ROAMING.mac}_client_mesh"
    assert switch.is_on is True
    assert switch.available is True
    execute = coordinator.config_entry.runtime_data.app_coordinator.async_execute
    for turn, value in ((switch.async_turn_off, False), (switch.async_turn_on, True)):
        execute.reset_mock()
        await turn()
        app = MagicMock()
        execute.call_args.args[0](app)
        app.clients.set_client_mesh.assert_called_once_with(ROAMING.mac, enabled=value)


def test_client_mesh_switch_needs_app_data() -> None:
    """Without the app protocol the switch cannot act, so it is unavailable."""
    switch = TpLinkDecoClientMeshSwitch(_coordinator(None), ROAMING)
    assert switch.available is False
    gone = TpLinkDecoClientMeshSwitch(
        _coordinator(TpLinkDecoAppSnapshot()), make_client(mac="AA:BB:CC:DD:EE:09")
    )
    assert gone.is_on is None
