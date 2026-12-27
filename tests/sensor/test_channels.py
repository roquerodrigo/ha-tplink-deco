import pytest
from tplink_deco_api import NetworkQuality

from ..app_router import make_width
from ..router import MASTER_MAC

CHANNELS = {
    "channel_2g": "10",
    "channel_5g": "48",
    "channel_width_2g": "40",
    "channel_width_5g": "80",
}


@pytest.mark.parametrize("key", CHANNELS)
async def test_a_channel(hass, app_router, app_entry, poll_app, entity_id, key):
    entity = entity_id("sensor", MASTER_MAC, key)
    assert hass.states.get(entity).state == CHANNELS[key]
    app_router.withdraw()
    await poll_app()
    assert hass.states.get(entity).state == "unknown"


async def test_a_band_the_model_lacks(app_router, set_up_app, entity_id):
    app_router.answers["wireless.get_channel_widths"] = {
        "band2_4": make_width("band2_4", 40, 10)
    }
    await set_up_app()
    assert {key for key in CHANNELS if entity_id("sensor", MASTER_MAC, key)} == {
        "channel_2g",
        "channel_width_2g",
    }


async def test_the_verdict_of_the_scan(
    hass, app_router, app_entry, poll_app, entity_id
):
    entity = entity_id("sensor", MASTER_MAC, "channel_quality")
    state = hass.states.get(entity)
    assert state.state == "optimizable"
    assert state.attributes["scan_state"] == "idle"

    app_router.answers["optimization.get_network_quality"] = NetworkQuality(
        state="scanning", checks={"channel_quality": "something new"}
    )
    await poll_app()
    state = hass.states.get(entity)
    assert state.state == "unknown"
    assert state.attributes["scan_state"] == "scanning"

    app_router.withdraw()
    await poll_app()
    state = hass.states.get(entity)
    assert state.state == "unknown"
    assert "scan_state" not in state.attributes


async def test_a_model_without_the_scan(app_router, set_up_app, entity_id):
    app_router.withdraw()
    await set_up_app()
    assert entity_id("sensor", MASTER_MAC, "channel_quality") is None
