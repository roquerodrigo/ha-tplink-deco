import pytest

from ..app_router import MASTER_ID, SATELLITE_ID
from ..router import MASTER_MAC, SATELLITE_MAC

NODES = {MASTER_MAC: MASTER_ID, SATELLITE_MAC: SATELLITE_ID}


@pytest.mark.parametrize("mac", NODES)
@pytest.mark.parametrize("key", ["reboot", "wps"])
async def test_a_button_acts_on_its_node_alone(
    hass, app_router, app_entry, entity_id, mac, key
):
    commands = {
        "reboot": app_router.app.mesh.reboot,
        "wps": app_router.app.wireless.start_wps,
    }
    await hass.services.async_call(
        "button", "press", {"entity_id": entity_id("button", mac, key)}, blocking=True
    )
    commands.pop(key).assert_called_once_with([NODES[mac]])
    [other] = commands.values()
    other.assert_not_called()


@pytest.mark.parametrize("key", ["reboot", "wps"])
async def test_a_node_the_app_does_not_list_has_nothing_to_press(
    hass, app_router, poll_app, entity_id, key
):
    app_router.answers["mesh.get_devices"] = app_router.answers["mesh.get_devices"][:1]
    await poll_app()
    states = [
        hass.states.get(entity_id("button", mac, key)).state
        for mac in (MASTER_MAC, SATELLITE_MAC)
    ]
    assert states == ["unknown", "unavailable"]


async def test_without_a_tplink_id_there_are_none(loaded_entry, entity_id):
    assert entity_id("button", MASTER_MAC, "reboot") is None
