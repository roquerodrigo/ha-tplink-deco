import dataclasses

import pytest
from homeassistant.helpers import entity_registry as er

from ..router import PHONE_MAC

TRACKER = "device_tracker.deco_1_phone"


@pytest.fixture
async def tracker(hass, loaded_entry):
    """Enable the tracker, which Home Assistant leaves disabled."""
    registry = er.async_get(hass)
    assert registry.async_get(TRACKER).disabled
    registry.async_update_entity(TRACKER, disabled_by=None)
    await hass.config_entries.async_reload(loaded_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_a_client_is_away_when_it_leaves(hass, tracker, freezer, router, poll):
    state = hass.states.get(TRACKER)
    assert state.state == "home"
    assert state.attributes["ip"] == "192.0.2.11"
    assert state.attributes["mac"] == PHONE_MAC

    router.clients[0] = dataclasses.replace(router.clients[0], online=False)
    await poll()
    assert hass.states.get(TRACKER).state == "not_home"
    router.clients.pop(0)
    freezer.tick(601)
    await poll()
    state = hass.states.get(TRACKER)
    assert state.state == "not_home"
    assert "ip" not in state.attributes
