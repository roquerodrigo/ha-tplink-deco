import pytest

from ..router import MASTER_MAC

BUTTONS = {
    "network_scan": "start_quality_scan",
    "optimize_channels": "optimize_channels",
}


@pytest.mark.parametrize("key", BUTTONS)
async def test_a_button_sends_its_command(hass, app_router, app_entry, entity_id, key):
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": entity_id("button", MASTER_MAC, key)},
        blocking=True,
    )
    for name in BUTTONS.values():
        command = getattr(app_router.app.optimization, name)
        assert command.call_count == (name == BUTTONS[key])


@pytest.mark.parametrize("key", BUTTONS)
async def test_a_model_without_the_scan(app_router, set_up_app, entity_id, key):
    app_router.withdraw("optimization.get_network_quality")
    await set_up_app()
    assert entity_id("button", MASTER_MAC, key) is None
