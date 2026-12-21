"""Tests for the coordinator of the Deco app protocol (TMP) data."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pytest
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot
from custom_components.tplink_deco.api.errors import (
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
)
from custom_components.tplink_deco.app_coordinator import (
    TpLinkDecoAppDataUpdateCoordinator,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def _coordinator(
    hass: HomeAssistant, client: MagicMock
) -> TpLinkDecoAppDataUpdateCoordinator:
    return TpLinkDecoAppDataUpdateCoordinator(
        hass,
        config_entry=MagicMock(),
        client=client,
        update_interval=timedelta(minutes=5),
    )


async def test_update_returns_the_snapshot(hass: HomeAssistant) -> None:
    """A successful poll hands the snapshot to the entities."""
    client = MagicMock()
    client.get_snapshot.return_value = TpLinkDecoAppSnapshot(beamforming=True)
    coordinator = _coordinator(hass, client)
    assert (await coordinator._async_update_data()).beamforming is True


async def test_update_maps_auth_failure_to_reauth(hass: HomeAssistant) -> None:
    """Rejected TP-Link ID credentials start the reauthentication flow."""
    client = MagicMock()
    client.get_snapshot.side_effect = TpLinkDecoApiClientAuthenticationError("bad")
    with pytest.raises(ConfigEntryAuthFailed):
        await _coordinator(hass, client)._async_update_data()


async def test_update_maps_other_failures_to_update_failed(hass: HomeAssistant) -> None:
    """Link failures mark the data stale and retry on the next poll."""
    client = MagicMock()
    client.get_snapshot.side_effect = TpLinkDecoApiClientCommunicationError("gone")
    with pytest.raises(UpdateFailed):
        await _coordinator(hass, client)._async_update_data()


async def test_execute_runs_the_command_and_refreshes(hass: HomeAssistant) -> None:
    """A command runs in the executor, then the data is refreshed."""
    client = MagicMock()
    client.get_snapshot.return_value = TpLinkDecoAppSnapshot(beamforming=False)
    coordinator = _coordinator(hass, client)
    action = MagicMock()
    await coordinator.async_execute(action)
    client.execute.assert_called_once_with(action)
    await coordinator.async_refresh()
    client.get_snapshot.assert_called()
    await coordinator.async_shutdown()


async def test_execute_surfaces_failures(hass: HomeAssistant) -> None:
    """A refused command reaches the user as a Home Assistant error."""
    client = MagicMock()
    client.execute.side_effect = TpLinkDecoApiClientCommunicationError("refused")
    with pytest.raises(HomeAssistantError, match="refused"):
        await _coordinator(hass, client).async_execute(MagicMock())
