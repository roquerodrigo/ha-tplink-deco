import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from pytest_homeassistant.common import MockConfigEntry
from tplink_deco_api import AuthenticationError, TransportError

from custom_components.tplink_deco.const import DOMAIN

from .app_router import APP_EMAIL, APP_LOGIN, APP_PASSWORD
from .conftest import USER_INPUT
from .router import (
    HOST,
    OTHER_HOST,
    TOKEN,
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


async def test_the_form_does_not_wait_for_the_performance(hass, router):
    await _submit(hass, await _start_user_flow(hass), USER_INPUT)
    validation, setup = router.reads[:2], router.reads[2:4]
    assert validation == setup == ["get_client_list", "get_device_list"]


@ERRORS
async def test_user_recovers_from_an_error(hass, router, failure, error, caplog):
    flow = await _start_user_flow(hass)
    router.failures["get_client_list"] = failure
    result = await _submit(hass, flow, USER_INPUT)
    assert result["errors"] == {"base": error}
    assert result["data_schema"]({"password": "x"})["host"] == HOST
    router.failures.clear()
    result = await _submit(hass, flow, USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert TOKEN not in caplog.text


async def test_a_wrong_password(hass, router):
    flow = await _start_user_flow(hass)
    result = await _submit(hass, flow, {**USER_INPUT, "password": "wrong"})
    assert result["errors"] == {"base": "auth"}
    assert router.logins == 1


async def test_a_configured_router_is_recognized_without_a_login(
    hass, router, config_entry
):
    result = await _submit(hass, await _start_user_flow(hass), USER_INPUT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert router.logins == 0


@pytest.mark.parametrize(
    ("start", "reason", "logins"),
    [
        # One to test the credentials and one for the setup.
        ("start_reauth_flow", "reauth_successful", 2),
        # The credentials are the ones in use, so only the setup signs in.
        ("start_reconfigure_flow", "reconfigure_successful", 1),
    ],
)
async def test_an_update_reloads_a_loaded_entry_once(
    hass, router, loaded_entry, start, reason, logins
):
    hass.config_entries.async_update_entry(
        loaded_entry, data={**loaded_entry.data, "key_of_another_release": 1}
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    flow = await getattr(loaded_entry, start)(hass)
    router.logins = 0
    changes = {**USER_INPUT, "scan_interval": 60, "link_clients_by_mac": True}
    result = await _submit(hass, flow, changes)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == reason
    assert loaded_entry.data == changes | {"key_of_another_release": 1}
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert loaded_entry.runtime_data.coordinator.update_interval.total_seconds() == 60
    assert router.logins == logins


@pytest.mark.parametrize("password", [{}, {"password": ""}])
async def test_reconfigure_keeps_the_password_left_blank(hass, loaded_entry, password):
    flow = await loaded_entry.start_reconfigure_flow(hass)
    without_password = {k: v for k, v in USER_INPUT.items() if k != "password"}
    result = await _submit(hass, flow, without_password | password)
    assert result["reason"] == "reconfigure_successful"
    assert loaded_entry.data == USER_INPUT


@pytest.mark.parametrize(
    "change",
    [{"username": "other"}, {"password": "wrong"}, {"host": OTHER_HOST}],
    ids=["username", "password", "host"],
)
async def test_reconfigure_tests_what_it_never_used(hass, router, loaded_entry, change):
    flow = await loaded_entry.start_reconfigure_flow(hass)
    router.logins = 0
    router.failures["login"] = unreachable(OSError(113, "No route to host"))
    result = await _submit(hass, flow, {**USER_INPUT, **change})
    assert result["errors"] == {"base": "connection"}
    assert router.logins == 1


@BOTH
async def test_an_error_keeps_the_entry_and_the_form(hass, router, loaded_entry, start):
    flow = await getattr(loaded_entry, start)(hass)
    result = await _submit(hass, flow, {**USER_INPUT, "password": "wrong"})
    assert result["errors"] == {"base": "auth"}
    assert loaded_entry.data == USER_INPUT
    result = await _submit(hass, flow, USER_INPUT)
    assert result["type"] is FlowResultType.ABORT


async def test_reauth_refuses_another_address(hass, router, loaded_entry):
    flow = await loaded_entry.start_reauth_flow(hass)
    router.logins = 0
    result = await _submit(hass, flow, {**USER_INPUT, "host": OTHER_HOST})
    assert result["reason"] == "unique_id_mismatch"
    assert loaded_entry.data == USER_INPUT
    assert router.logins == 0


async def test_a_router_that_changed_its_address(hass, router, loaded_entry):
    """The next reauth finds it, and it cannot be added twice."""
    moved = {**USER_INPUT, "host": OTHER_HOST}
    flow = await loaded_entry.start_reconfigure_flow(hass)
    result = await _submit(hass, flow, moved)
    assert result["reason"] == "reconfigure_successful"
    assert loaded_entry.data == moved
    assert loaded_entry.unique_id == OTHER_HOST
    assert loaded_entry.title == OTHER_HOST

    flow = await loaded_entry.start_reauth_flow(hass)
    assert (await _submit(hass, flow, moved))["reason"] == "reauth_successful"
    result = await _submit(hass, await _start_user_flow(hass), moved)
    assert result["reason"] == "already_configured"
    # Another router may be at the address it left.
    result = await _submit(hass, await _start_user_flow(hass), USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_a_new_address_keeps_the_title_the_user_gave(hass, loaded_entry):
    hass.config_entries.async_update_entry(loaded_entry, title="Home")
    flow = await loaded_entry.start_reconfigure_flow(hass)
    await _submit(hass, flow, {**USER_INPUT, "host": OTHER_HOST})
    assert loaded_entry.title == "Home"


async def test_a_router_never_takes_the_address_of_another(
    hass, router, loaded_entry, other_entry
):
    flow = await loaded_entry.start_reconfigure_flow(hass)
    router.logins = 0
    result = await _submit(hass, flow, {**USER_INPUT, "host": OTHER_HOST})
    assert result["reason"] == "already_configured"
    assert loaded_entry.data == USER_INPUT
    assert router.logins == 0


@BOTH
async def test_a_router_that_was_added_twice_can_still_be_edited(
    hass, loaded_entry, start
):
    """The migration leaves the second entry of an address without a unique id."""
    twin = MockConfigEntry(
        domain=DOMAIN, data=USER_INPUT, unique_id=None, version=1, minor_version=3
    )
    twin.add_to_hass(hass)
    flow = await getattr(twin, start)(hass)
    result = await _submit(hass, flow, {**USER_INPUT, "scan_interval": 60})
    assert result["reason"].endswith("_successful")
    assert twin.data["scan_interval"] == 60
    assert twin.unique_id is None


async def test_a_tplink_id_is_tested_and_stored(hass, app_router):
    padded = {**USER_INPUT, **APP_LOGIN, "app_email": f" {APP_EMAIL} "}
    result = await _submit(hass, await _start_user_flow(hass), padded)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == USER_INPUT | APP_LOGIN
    # One to test it and the first poll of the entry.
    assert app_router.logins == [(HOST, APP_EMAIL, APP_PASSWORD, 30)] * 2


async def test_without_a_tplink_id_the_app_is_never_asked(hass, app_router):
    lonely = {**USER_INPUT, "app_password": APP_PASSWORD}
    result = await _submit(hass, await _start_user_flow(hass), lonely)
    assert result["data"] == USER_INPUT
    assert app_router.logins == []


async def test_a_tplink_id_needs_its_password(hass, router, app_router):
    half = {**USER_INPUT, "app_email": APP_EMAIL}
    result = await _submit(hass, await _start_user_flow(hass), half)
    assert result["errors"] == {"base": "app_auth"}
    assert router.logins == 0
    assert app_router.logins == []


@pytest.mark.parametrize(
    ("failure", "error"),
    [
        (AuthenticationError("rejected"), "app_auth"),
        (TransportError("down"), "app_connection"),
        (ValueError("odd"), "app_connection"),
    ],
)
async def test_a_tplink_id_that_fails(hass, app_router, failure, error):
    flow = await _start_user_flow(hass)
    app_router.login_failure = failure
    result = await _submit(hass, flow, {**USER_INPUT, **APP_LOGIN})
    assert result["errors"] == {"base": error}
    app_router.login_failure = None
    result = await _submit(hass, flow, {**USER_INPUT, **APP_LOGIN})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_a_router_that_fails_leaves_the_app_alone(hass, app_router):
    """A wrong password too many blocks the account for a while."""
    flow = await _start_user_flow(hass)
    wrong = {**USER_INPUT, **APP_LOGIN, "password": "wrong"}
    assert (await _submit(hass, flow, wrong))["errors"] == {"base": "auth"}
    assert app_router.logins == []


@BOTH
async def test_the_stored_app_password_is_kept_when_blank(hass, app_entry, start):
    flow = await getattr(app_entry, start)(hass)
    result = await _submit(hass, flow, {**USER_INPUT, "app_email": APP_EMAIL})
    assert result["type"] is FlowResultType.ABORT
    assert app_entry.data == USER_INPUT | APP_LOGIN


async def test_another_tplink_id_does_not_take_the_stored_password(
    hass, app_router, app_entry
):
    flow = await app_entry.start_reconfigure_flow(hass)
    app_router.logins.clear()
    other = {**USER_INPUT, "app_email": "other@example.com"}
    assert (await _submit(hass, flow, other))["errors"] == {"base": "app_auth"}
    assert app_router.logins == []


async def test_a_tplink_id_can_be_removed(hass, app_router, app_entry):
    flow = await app_entry.start_reconfigure_flow(hass)
    app_router.logins.clear()
    result = await _submit(hass, flow, USER_INPUT)
    assert result["reason"] == "reconfigure_successful"
    assert app_entry.data == USER_INPUT | {"app_email": "", "app_password": ""}
    assert app_entry.runtime_data.app_coordinator is None
    assert app_router.logins == []


async def test_a_tplink_id_can_be_added(hass, router, loaded_entry):
    flow = await loaded_entry.start_reconfigure_flow(hass)
    router.logins = 0
    result = await _submit(hass, flow, USER_INPUT | APP_LOGIN)
    assert result["reason"] == "reconfigure_successful"
    assert loaded_entry.runtime_data.app_coordinator.last_update_success
    assert router.logins == 1
