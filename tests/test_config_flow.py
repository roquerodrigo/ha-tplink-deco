import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from pytest_homeassistant.common import MockConfigEntry

from custom_components.tplink_deco.const import DOMAIN

from .conftest import USER_INPUT
from .router import (
    HOST,
    OTHER_HOST,
    api_error,
    html_page,
    http_status,
    unreachable,
)

ERRORS = pytest.mark.parametrize(
    ("failure", "error"),
    [
        (unreachable(OSError(113, "No route to host")), "connection"),
        (http_status(500), "refused"),
        (api_error(-40401), "refused"),
        (html_page(), "unknown"),
    ],
)
BOTH = pytest.mark.parametrize("start", ["start_reauth_flow", "start_reconfigure_flow"])


@pytest.fixture
def other_entry(hass) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Cabin",
        data={**USER_INPUT, "host": OTHER_HOST},
        unique_id=OTHER_HOST,
        version=1,
        minor_version=3,
    )
    entry.add_to_hass(hass)
    return entry


async def _start_user_flow(hass):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )


async def _submit(hass, flow, user_input):
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], user_input)
    await hass.async_block_till_done(wait_background_tasks=True)
    return result


async def test_user_creates_the_entry(hass, router):
    flow = await _start_user_flow(hass)
    assert flow["type"] is FlowResultType.FORM
    result = await _submit(hass, flow, USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == HOST
    assert result["data"] == USER_INPUT
    assert result["result"].unique_id == HOST
    # One to test the credentials, and the one the entry keeps.
    assert router.logins == 2


async def test_spaces_around_the_address(hass, router, config_entry):
    padded = {**USER_INPUT, "host": f" {HOST} "}
    result = await _submit(hass, await _start_user_flow(hass), padded)
    assert result["reason"] == "already_configured"


async def test_the_fields_that_already_have_a_value(hass):
    flow = await _start_user_flow(hass)
    result = await _submit(
        hass,
        flow,
        {key: USER_INPUT[key] for key in ("host", "username", "password")},
    )
    assert result["data"] == USER_INPUT


@pytest.mark.parametrize(
    ("field", "lowest", "highest"), [("scan_interval", 10, 600), ("timeout", 5, 120)]
)
async def test_the_limits_of_the_seconds(hass, router, field, lowest, highest):
    flow = await _start_user_flow(hass)
    for seconds in (lowest - 1, highest + 1):
        with pytest.raises(InvalidData):
            await _submit(hass, flow, {**USER_INPUT, field: seconds})
    assert router.logins == 0
    for seconds in (lowest, highest):
        assert flow["data_schema"]({**USER_INPUT, field: seconds})[field] == seconds


async def test_the_form_waits_as_long_as_the_user_asked(hass, router):
    await _submit(hass, await _start_user_flow(hass), {**USER_INPUT, "timeout": 45})
    assert router.timeouts == [45, 45]


async def test_a_wrong_password(hass, router):
    flow = await _start_user_flow(hass)
    result = await _submit(hass, flow, {**USER_INPUT, "password": "wrong"})
    assert result["errors"] == {"base": "auth"}
    assert router.logins == 1


async def test_a_new_address_keeps_the_title_the_user_gave(hass, loaded_entry):
    hass.config_entries.async_update_entry(loaded_entry, title="Home")
    flow = await loaded_entry.start_reconfigure_flow(hass)
    await _submit(hass, flow, {**USER_INPUT, "host": OTHER_HOST})
    assert loaded_entry.title == "Home"
