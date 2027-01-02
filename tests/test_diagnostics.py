import json

from custom_components.tplink_deco.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .app_router import APP_EMAIL, APP_PASSWORD
from .conftest import USER_INPUT
from .router import TOKEN, http_status


async def test_diagnostics_hold_no_identifier(hass, router, loaded_entry):
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    dump = json.dumps(diagnostics)
    personal = {
        *(USER_INPUT[key] for key in ("host", "username", "password")),
        *(
            value
            for client in router.clients
            for value in (client.mac, client.ip, client.name)
        ),
        *(
            value
            for node in router.nodes
            for value in (
                node.mac,
                node.device_ip,
                node.nickname,
                node.bssid_2g,
                node.bssid_5g,
            )
        ),
        TOKEN,
    }
    assert not [value for value in personal if value.lower() in dump.lower()]


async def test_diagnostics_describe_the_mesh(hass, loaded_entry):
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["entry"]["minor_version"] == 3
    assert diagnostics["entry"]["data"]["scan_interval"] == 20
    mesh = diagnostics["mesh"]
    assert [client["connection_type"] for client in mesh["clients"]] == [
        "band5",
        "wired",
    ]
    assert [node["is_master"] for node in mesh["nodes"]] == [True, False]
    assert mesh["nodes"][0]["software_version"] == "1.5.10"
    assert mesh["performance"] == {"cpu_percent": 42.0, "memory_percent": 65.0}


async def test_diagnostics_without_the_performance(hass, router, config_entry):
    router.failures["get_performance"] = http_status(404)
    await hass.config_entries.async_setup(config_entry.entry_id)
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)
    assert diagnostics["mesh"]["performance"] is None


async def test_diagnostics_of_an_entry_that_failed_to_load(hass, router, config_entry):
    router.failures["get_client_list"] = http_status(500)
    await hass.config_entries.async_setup(config_entry.entry_id)
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)
    assert diagnostics["mesh"] is None


async def test_diagnostics_hide_the_tplink_id(hass, app_entry):
    dump = json.dumps(await async_get_config_entry_diagnostics(hass, app_entry))
    assert APP_EMAIL not in dump
    assert APP_PASSWORD not in dump
