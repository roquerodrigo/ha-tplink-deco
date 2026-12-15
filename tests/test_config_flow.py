"""Tests for the TP-Link Deco config flow."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import patch

from homeassistant import config_entries, data_entry_flow
from homeassistant.const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_SCAN_INTERVAL,
    CONF_TIMEOUT,
    CONF_USERNAME,
)
from pytest_homeassistant.common import MockConfigEntry

from custom_components.tplink_deco.api import TpLinkDecoApiClient
from custom_components.tplink_deco.api.errors import (
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
    TpLinkDecoApiClientError,
)
from custom_components.tplink_deco.const import (
    CONF_LINK_CLIENTS_BY_MAC,
    DEFAULT_SCAN_INTERVAL_SECONDS,
    DEFAULT_TIMEOUT_SECONDS,
    DOMAIN,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from custom_components.tplink_deco.api import TpLinkDecoSnapshot

USER_INPUT = {
    CONF_HOST: "192.168.0.1",
    CONF_USERNAME: "admin",
    CONF_PASSWORD: "secret",
    CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL_SECONDS,
    CONF_TIMEOUT: DEFAULT_TIMEOUT_SECONDS,
    CONF_LINK_CLIENTS_BY_MAC: False,
}


async def _start_flow(hass: HomeAssistant) -> dict:
    """Start the user flow and return the form result."""
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )


async def test_form_shown(hass: HomeAssistant) -> None:
    """Initial flow shows the user form."""
    result = await _start_flow(hass)
    assert result["type"] == data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "user"


async def test_create_entry_on_valid_credentials(hass: HomeAssistant) -> None:
    """Submitting valid credentials creates an entry."""
    result = await _start_flow(hass)
    with patch(
        "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
        return_value=None,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )
    assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
    assert result["title"] == USER_INPUT[CONF_HOST]
    assert result["data"] == USER_INPUT


async def test_create_entry_defaults_polling_fields(hass: HomeAssistant) -> None:
    """Omitting the polling fields falls back to the documented defaults."""
    result = await _start_flow(hass)
    credentials_only = {
        CONF_HOST: USER_INPUT[CONF_HOST],
        CONF_USERNAME: USER_INPUT[CONF_USERNAME],
        CONF_PASSWORD: USER_INPUT[CONF_PASSWORD],
    }
    with patch(
        "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
        return_value=None,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], credentials_only
        )
    assert result["data"][CONF_SCAN_INTERVAL] == DEFAULT_SCAN_INTERVAL_SECONDS
    assert result["data"][CONF_TIMEOUT] == DEFAULT_TIMEOUT_SECONDS
    assert result["data"][CONF_LINK_CLIENTS_BY_MAC] is False


async def test_auth_error_shows_form_with_error(hass: HomeAssistant) -> None:
    """Auth errors return the form with an auth error message."""
    result = await _start_flow(hass)
    with patch(
        "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
        side_effect=TpLinkDecoApiClientAuthenticationError("bad creds"),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )
    assert result["type"] == data_entry_flow.FlowResultType.FORM
    assert result["errors"] == {"base": "auth"}


async def test_communication_error_shows_form_with_error(hass: HomeAssistant) -> None:
    """Communication errors return the form with a connection error message."""
    result = await _start_flow(hass)
    with patch(
        "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
        side_effect=TpLinkDecoApiClientCommunicationError("offline"),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )
    assert result["errors"] == {"base": "connection"}


async def test_unknown_error_shows_form_with_error(hass: HomeAssistant) -> None:
    """Generic errors return the form with an unknown error message."""
    result = await _start_flow(hass)
    with patch(
        "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
        side_effect=TpLinkDecoApiClientError("oops"),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )
    assert result["errors"] == {"base": "unknown"}


def _existing_entry(hass: HomeAssistant) -> MockConfigEntry:
    """Add a configured entry to hass and return it."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data=USER_INPUT,
        unique_id=USER_INPUT[CONF_HOST],
    )
    entry.add_to_hass(hass)
    return entry


async def test_reconfigure_updates_polling_fields(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """Reconfigure flow persists a new update interval and request timeout."""
    entry = _existing_entry(hass)
    result = await entry.start_reconfigure_flow(hass)

    updated = {**USER_INPUT, CONF_SCAN_INTERVAL: 60, CONF_TIMEOUT: 45}
    with patch(
        "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
        return_value=snapshot,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], updated
        )
        await hass.async_block_till_done()
    assert result["type"] == data_entry_flow.FlowResultType.ABORT
    assert entry.data[CONF_SCAN_INTERVAL] == 60
    assert entry.data[CONF_TIMEOUT] == 45


async def test_reconfigure_turns_on_linking_clients_by_mac(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """Reconfigure flow stores the choice to link clients by MAC address."""
    entry = _existing_entry(hass)
    result = await entry.start_reconfigure_flow(hass)

    updated = {**USER_INPUT, CONF_LINK_CLIENTS_BY_MAC: True}
    with patch(
        "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
        return_value=snapshot,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], updated
        )
        await hass.async_block_till_done()
    assert result["type"] == data_entry_flow.FlowResultType.ABORT
    assert entry.data[CONF_LINK_CLIENTS_BY_MAC] is True


async def test_reconfigure_keeps_stored_password_when_left_blank(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """A blank password keeps the stored one without logging in again."""
    entry = _existing_entry(hass)
    result = await entry.start_reconfigure_flow(hass)

    updated = {key: value for key, value in USER_INPUT.items() if key != CONF_PASSWORD}
    updated[CONF_SCAN_INTERVAL] = 60
    with (
        patch(
            "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
            return_value=snapshot,
        ),
        patch(
            "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient",
            wraps=TpLinkDecoApiClient,
        ) as client_class,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], updated
        )
        await hass.async_block_till_done()
    assert result["type"] == data_entry_flow.FlowResultType.ABORT
    client_class.assert_not_called()
    assert entry.data[CONF_PASSWORD] == "secret"
    assert entry.data[CONF_SCAN_INTERVAL] == 60


async def test_reconfigure_treats_empty_password_as_unchanged(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """An empty password string also keeps the stored password."""
    entry = _existing_entry(hass)
    result = await entry.start_reconfigure_flow(hass)

    with patch(
        "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
        return_value=snapshot,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {**USER_INPUT, CONF_PASSWORD: ""}
        )
        await hass.async_block_till_done()
    assert result["type"] == data_entry_flow.FlowResultType.ABORT
    assert entry.data[CONF_PASSWORD] == "secret"


async def test_reconfigure_replaces_password_when_filled(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """A filled password replaces the stored one."""
    entry = _existing_entry(hass)
    result = await entry.start_reconfigure_flow(hass)

    with patch(
        "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
        return_value=snapshot,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {**USER_INPUT, CONF_PASSWORD: "new-secret"}
        )
        await hass.async_block_till_done()
    assert result["type"] == data_entry_flow.FlowResultType.ABORT
    assert entry.data[CONF_PASSWORD] == "new-secret"


async def test_reconfigure_surfaces_credential_errors(hass: HomeAssistant) -> None:
    """Reconfigure flow keeps the form and reports validation errors."""
    entry = _existing_entry(hass)
    result = await entry.start_reconfigure_flow(hass)

    with patch(
        "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
        side_effect=TpLinkDecoApiClientAuthenticationError("bad creds"),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {**USER_INPUT, CONF_PASSWORD: "wrong"}
        )
    assert result["type"] == data_entry_flow.FlowResultType.FORM
    assert result["errors"] == {"base": "auth"}


async def test_reconfigure_skips_router_login_when_credentials_unchanged(
    hass: HomeAssistant,
) -> None:
    """
    Unchanged router credentials are not tried again.

    The Deco allows one web session per account, so a second login from the
    flow would collide with the running integration and fail.
    """
    entry = _existing_entry(hass)
    result = await entry.start_reconfigure_flow(hass)

    with (
        patch(
            "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
            side_effect=TpLinkDecoApiClientCommunicationError("session taken"),
        ) as get_snapshot,
        patch("custom_components.tplink_deco.async_setup_entry", return_value=True),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {**USER_INPUT, CONF_SCAN_INTERVAL: 90}
        )
        await hass.async_block_till_done()
    assert result["type"] == data_entry_flow.FlowResultType.ABORT
    get_snapshot.assert_not_called()
    assert entry.data[CONF_SCAN_INTERVAL] == 90


async def test_reconfigure_logs_in_again_when_host_changes(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """A new router address is checked against the router."""
    entry = _existing_entry(hass)
    result = await entry.start_reconfigure_flow(hass)

    with (
        patch(
            "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
            return_value=snapshot,
        ) as get_snapshot,
        patch("custom_components.tplink_deco.async_setup_entry", return_value=True),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {**USER_INPUT, CONF_HOST: "192.168.0.2"}
        )
        await hass.async_block_till_done()
    assert result["type"] == data_entry_flow.FlowResultType.ABORT
    get_snapshot.assert_called_once()


async def test_reauth_shows_confirm_form(hass: HomeAssistant) -> None:
    """A reauth trigger opens the reauth_confirm form."""
    entry = _existing_entry(hass)
    result = await entry.start_reauth_flow(hass)
    assert result["type"] == data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"


async def test_reauth_updates_entry_on_valid_credentials(
    hass: HomeAssistant,
    snapshot: TpLinkDecoSnapshot,
) -> None:
    """Valid credentials update the entry data and finish the reauth flow."""
    entry = _existing_entry(hass)
    result = await entry.start_reauth_flow(hass)

    updated = {**USER_INPUT, CONF_PASSWORD: "new-secret"}
    with patch(
        "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
        return_value=snapshot,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], updated
        )
        await hass.async_block_till_done()
    assert result["type"] == data_entry_flow.FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_PASSWORD] == "new-secret"


async def test_reauth_keeps_form_on_invalid_credentials(hass: HomeAssistant) -> None:
    """Invalid credentials keep the reauth form open with an auth error."""
    entry = _existing_entry(hass)
    result = await entry.start_reauth_flow(hass)

    with patch(
        "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
        side_effect=TpLinkDecoApiClientAuthenticationError("bad creds"),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )
    assert result["type"] == data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"
    assert result["errors"] == {"base": "auth"}
    assert entry.data[CONF_PASSWORD] == USER_INPUT[CONF_PASSWORD]


async def test_reauth_rejects_a_different_router(hass: HomeAssistant) -> None:
    """Entering another router's address aborts instead of hijacking the entry."""
    entry = _existing_entry(hass)
    result = await entry.start_reauth_flow(hass)

    other_router = {**USER_INPUT, CONF_HOST: "192.168.0.2"}
    with patch(
        "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot",
        return_value=None,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], other_router
        )
    assert result["type"] == data_entry_flow.FlowResultType.ABORT
    assert result["reason"] == "unique_id_mismatch"
    assert entry.data[CONF_HOST] == USER_INPUT[CONF_HOST]


APP_INPUT = {**USER_INPUT, "app_email": "owner@example.com", "app_password": "tplink"}
_PATCH_SNAPSHOT = (
    "custom_components.tplink_deco.config_flow.TpLinkDecoApiClient.get_snapshot"
)
_PATCH_APP_VALIDATE = (
    "custom_components.tplink_deco.config_flow.TpLinkDecoAppApiClient.validate"
)


async def test_create_entry_with_app_credentials(hass: HomeAssistant) -> None:
    """A TP-Link ID is checked against the app protocol and stored."""
    result = await _start_flow(hass)
    with (
        patch(_PATCH_SNAPSHOT, return_value=None),
        patch(_PATCH_APP_VALIDATE, return_value=None) as validate,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], APP_INPUT
        )
    assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
    assert result["data"] == APP_INPUT
    validate.assert_called_once()


async def test_app_credentials_are_optional(hass: HomeAssistant) -> None:
    """Without a TP-Link ID the app protocol is never contacted."""
    result = await _start_flow(hass)
    with (
        patch(_PATCH_SNAPSHOT, return_value=None),
        patch(_PATCH_APP_VALIDATE) as validate,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], USER_INPUT
        )
    assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
    validate.assert_not_called()


async def test_app_email_needs_a_password(hass: HomeAssistant) -> None:
    """A TP-Link ID without its password is refused before contacting the router."""
    result = await _start_flow(hass)
    incomplete = {**USER_INPUT, "app_email": "owner@example.com"}
    with (
        patch(_PATCH_SNAPSHOT, return_value=None),
        patch(_PATCH_APP_VALIDATE) as validate,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], incomplete
        )
    assert result["errors"] == {"base": "app_auth"}
    validate.assert_not_called()


async def test_app_errors_show_their_own_messages(hass: HomeAssistant) -> None:
    """Rejected or unreachable app logins get distinct errors."""
    result = await _start_flow(hass)
    with (
        patch(_PATCH_SNAPSHOT, return_value=None),
        patch(
            _PATCH_APP_VALIDATE,
            side_effect=TpLinkDecoApiClientAuthenticationError("bad"),
        ),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], APP_INPUT
        )
    assert result["errors"] == {"base": "app_auth"}
    with (
        patch(_PATCH_SNAPSHOT, return_value=None),
        patch(
            _PATCH_APP_VALIDATE,
            side_effect=TpLinkDecoApiClientCommunicationError("gone"),
        ),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], APP_INPUT
        )
    assert result["errors"] == {"base": "app_connection"}


async def test_reconfigure_keeps_stored_app_password_when_left_blank(
    hass: HomeAssistant,
) -> None:
    """A blank TP-Link ID password keeps the one already stored."""
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=USER_INPUT[CONF_HOST], data=APP_INPUT
    )
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    updated = {
        key: value
        for key, value in APP_INPUT.items()
        if key not in {CONF_PASSWORD, "app_password"}
    }
    with (
        patch(_PATCH_SNAPSHOT, return_value=None),
        patch(_PATCH_APP_VALIDATE, return_value=None),
        patch("custom_components.tplink_deco.async_setup_entry", return_value=True),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], updated
        )
        await hass.async_block_till_done()
    assert result["type"] == data_entry_flow.FlowResultType.ABORT
    assert entry.data["app_password"] == APP_INPUT["app_password"]
