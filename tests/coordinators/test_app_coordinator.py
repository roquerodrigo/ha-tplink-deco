import pytest
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.exceptions import HomeAssistantError
from tplink_deco_api import ApiError, AuthenticationError, TransportError

from custom_components.tplink_deco.models import TpLinkDecoAppSnapshot

from ..app_router import APP_EMAIL, APP_LOGIN, APP_PASSWORD
from ..conftest import USER_INPUT
from ..router import HOST


async def test_without_a_tplink_id_nobody_signs_in(app_router, loaded_entry):
    assert loaded_entry.runtime_data.app_coordinator is None
    assert app_router.logins == []


@pytest.mark.parametrize("missing", ["app_email", "app_password"])
async def test_half_a_tplink_id_is_none(hass, app_router, config_entry, missing):
    hass.config_entries.async_update_entry(
        config_entry, data={**USER_INPUT, **APP_LOGIN, missing: ""}
    )
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert config_entry.runtime_data.app_coordinator is None
    assert app_router.logins == []


async def test_the_setup_reads_the_settings_once(router, app_router, app_entry):
    coordinator = app_entry.runtime_data.app_coordinator
    assert coordinator.data.upnp is True
    assert coordinator.update_interval.total_seconds() == 300
    assert app_router.logins == [(HOST, APP_EMAIL, APP_PASSWORD, 30)]
    # The protocol of the app never touches the session of the web admin page.
    assert router.logins == 1


@pytest.mark.parametrize("failure", [TransportError("down"), ApiError(-1)])
async def test_the_mesh_goes_on_without_the_settings(
    hass, app_router, config_entry, failure
):
    app_router.login_failure = failure
    hass.config_entries.async_update_entry(
        config_entry, data={**USER_INPUT, **APP_LOGIN}
    )
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert config_entry.state is ConfigEntryState.LOADED
    coordinator = config_entry.runtime_data.app_coordinator
    assert not coordinator.last_update_success
    assert coordinator.data == TpLinkDecoAppSnapshot()
    app_router.login_failure = None
    await coordinator.async_refresh()
    assert coordinator.data.upnp is True


async def test_a_rejected_tplink_id_starts_reauth(
    hass, app_router, app_entry, poll_app
):
    app_router.login_failure = AuthenticationError("rejected")
    await poll_app()
    [flow] = hass.config_entries.flow.async_progress()
    assert flow["context"]["source"] == SOURCE_REAUTH
    assert app_entry.runtime_data.coordinator.last_update_success


async def test_a_command_reads_the_settings_again(app_router, app_entry):
    coordinator = app_entry.runtime_data.app_coordinator
    app_router.answers["router.get_upnp"] = False
    await coordinator.async_execute(lambda app: app.router.set_upnp(enabled=False))
    app_router.app.router.set_upnp.assert_called_once_with(enabled=False)
    assert coordinator.data.upnp is False


async def test_a_command_that_fails_reaches_the_user(app_router, app_entry):
    app_router.app.router.set_upnp.side_effect = ApiError(-3222)
    with pytest.raises(HomeAssistantError, match="-3222") as caught:
        await app_entry.runtime_data.app_coordinator.async_execute(
            lambda app: app.router.set_upnp(enabled=False)
        )
    assert caught.value.translation_key == "command_failed"


async def test_a_reload_closes_the_client(hass, app_router, app_entry):
    app_router.logins.clear()
    assert await hass.config_entries.async_reload(app_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(app_router.logins) == 1
