import pytest
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant.common import MockConfigEntry
from tplink_deco_api import ApiError

from custom_components.tplink_deco.devices import find_device

from ..router import MASTER_MAC, PHONE_MAC


@pytest.fixture
def rename(hass, config_entry):
    async def _rename(name, mac=PHONE_MAC) -> None:
        registry = dr.async_get(hass)
        device = find_device(hass, config_entry.entry_id, mac)
        if isinstance(device, dr.ChildDeviceEntry):
            registry.async_update_child_device(device.id, name_by_user=name)
        else:
            registry.async_update_device(device.id, name_by_user=name)
        await hass.async_block_till_done(wait_background_tasks=True)

    return _rename


@pytest.fixture
def set_client_name(app_router):
    return app_router.app.clients.set_client_name


@pytest.mark.parametrize("linked", [False, True])
async def test_the_router_gets_the_name(
    hass, app_entry, rename, set_client_name, linked
):
    hass.config_entries.async_update_entry(
        app_entry, data={**app_entry.data, "link_clients_by_mac": linked}
    )
    await hass.config_entries.async_reload(app_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    set_client_name.assert_not_called()
    await rename("Kitchen lamp")
    set_client_name.assert_called_once_with(PHONE_MAC, "Kitchen lamp")


async def test_what_is_not_a_new_name_of_a_client(
    hass, app_entry, rename, set_client_name
):
    # The name the router has, none at all, and the name of a node.
    await rename("Phone")
    await rename(None)
    await rename("Attic", mac=MASTER_MAC)
    phone = find_device(hass, app_entry.entry_id, PHONE_MAC)
    area = ar.async_get(hass).async_create("Kitchen")
    dr.async_get(hass).async_update_child_device(phone.id, area_id=area.id)
    await hass.async_block_till_done(wait_background_tasks=True)
    set_client_name.assert_not_called()


async def test_a_device_of_another_integration(hass, app_entry, set_client_name):
    other = MockConfigEntry(domain="other")
    other.add_to_hass(hass)
    registry = dr.async_get(hass)
    device = registry.async_get_or_create(
        config_entry_id=other.entry_id, identifiers={("tplink_deco", PHONE_MAC)}
    )
    registry.async_update_device(device.id, name_by_user="Lamp")
    await hass.async_block_till_done(wait_background_tasks=True)
    set_client_name.assert_not_called()


async def test_without_a_tplink_id_the_name_stays_here(
    loaded_entry, rename, set_client_name, app_router
):
    await rename("Lamp")
    set_client_name.assert_not_called()
    assert app_router.logins == []


async def test_a_name_the_router_refuses(
    hass, app_entry, rename, set_client_name, caplog
):
    set_client_name.side_effect = ApiError(-1)
    await rename("Lamp")
    [warning] = [
        record.getMessage()
        for record in caplog.records
        if record.name == "custom_components.tplink_deco"
        and record.levelname == "WARNING"
    ]
    assert warning.startswith("Failed to rename a client on the router: ")
    assert "error code -1" in warning
    assert PHONE_MAC not in warning
    assert "Lamp" not in warning
    phone = find_device(hass, app_entry.entry_id, PHONE_MAC)
    assert phone.name_by_user == "Lamp"


async def test_an_unloaded_entry_sends_nothing(
    hass, app_entry, rename, set_client_name
):
    assert await hass.config_entries.async_unload(app_entry.entry_id)
    await rename("Lamp")
    set_client_name.assert_not_called()
