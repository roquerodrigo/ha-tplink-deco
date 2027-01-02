import pytest

from ..app_router import MASTER_ID, SATELLITE_ID, make_firmware
from ..router import MASTER_MAC, SATELLITE_MAC


@pytest.fixture
def firmware(hass, entity_id):
    return lambda mac: hass.states.get(entity_id("update", mac, "firmware"))


async def test_each_node_shows_the_firmware_of_its_model(app_entry, firmware):
    master, satellite = firmware(MASTER_MAC), firmware(SATELLITE_MAC)
    assert master.state == "off"
    assert master.attributes["installed_version"] == "1.5.10"
    assert master.attributes["latest_version"] == "1.5.10"
    assert master.attributes["release_summary"] is None
    assert satellite.state == "on"
    assert satellite.attributes["installed_version"] == "1.5.10"
    assert satellite.attributes["latest_version"] == "1.6.0"
    assert satellite.attributes["release_summary"] == "Fixes"


@pytest.mark.parametrize(
    ("update", "state"),
    [
        (make_firmware("X1500", "1.6.0", ()), "on"),
        (make_firmware("X1500", "1.6.0", (MASTER_ID,)), "off"),
        (make_firmware("X50", "1.6.0", (SATELLITE_ID,)), "off"),
        (make_firmware("X1500", "1.6.0", (SATELLITE_ID,), is_pending=False), "off"),
    ],
    ids=["whole-model", "another-node", "another-model", "installed"],
)
async def test_what_the_update_is_for(app_router, poll_app, firmware, update, state):
    app_router.answers["firmware.get_firmware_updates"] = (update,)
    await poll_app()
    assert firmware(SATELLITE_MAC).state == state


async def test_a_router_that_does_not_tell_the_updates(app_router, poll_app, firmware):
    app_router.withdraw("firmware.get_firmware_updates")
    await poll_app()
    assert firmware(SATELLITE_MAC).state == "off"


async def test_installing_upgrades_the_mesh(hass, app_router, app_entry, entity_id):
    await hass.services.async_call(
        "update",
        "install",
        {"entity_id": entity_id("update", SATELLITE_MAC, "firmware")},
        blocking=True,
    )
    app_router.app.firmware.start_firmware_upgrade.assert_called_once_with()


async def test_a_node_the_app_does_not_list(app_router, poll_app, firmware):
    app_router.withdraw("mesh.get_devices")
    await poll_app()
    assert firmware(SATELLITE_MAC).state == "unavailable"
