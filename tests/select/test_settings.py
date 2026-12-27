import dataclasses

import pytest

from ..router import MASTER_MAC


async def _select(hass, entity_id, option) -> None:
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": entity_id, "option": option},
        blocking=True,
    )


async def test_the_qos_mode(hass, app_router, app_entry, entity_id):
    entity = entity_id("select", MASTER_MAC, "qos_mode")
    state = hass.states.get(entity)
    assert state.state == "fair"
    # It needs a priority for each category, which the app asks for.
    assert "custom" not in state.attributes["options"]
    await _select(hass, entity, "game")
    app_router.app.qos.set_qos.assert_called_once_with(mode="game")


async def test_a_custom_qos_mode_is_unknown(hass, app_router, poll_app, entity_id):
    app_router.answers["qos.get_qos"] = dataclasses.replace(
        app_router.answers["qos.get_qos"], mode="custom"
    )
    await poll_app()
    entity = entity_id("select", MASTER_MAC, "qos_mode")
    assert hass.states.get(entity).state == "unknown"


async def test_the_coverage_type(hass, app_router, app_entry, entity_id):
    entity = entity_id("select", MASTER_MAC, "coverage_type")
    state = hass.states.get(entity)
    assert state.state == "auto"
    assert state.attributes["options"] == ["auto", "horizontal", "vertical"]
    await _select(hass, entity, "vertical")
    app_router.app.wireless.set_coverage_type.assert_called_once_with("vertical")


@pytest.mark.parametrize("key", ["qos_mode", "coverage_type"])
async def test_a_setting_the_router_stops_giving(
    hass, app_router, poll_app, entity_id, key
):
    app_router.withdraw()
    await poll_app()
    assert hass.states.get(entity_id("select", MASTER_MAC, key)).state == "unknown"


async def test_a_model_without_the_settings(app_router, set_up_app, entity_id):
    app_router.withdraw()
    await set_up_app()
    assert entity_id("select", MASTER_MAC, "qos_mode") is None
    assert entity_id("select", MASTER_MAC, "coverage_type") is None
