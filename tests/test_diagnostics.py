"""Tests for the TP-Link Deco diagnostics platform."""

from __future__ import annotations

from unittest.mock import MagicMock

from homeassistant.components.diagnostics import REDACTED
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME

from custom_components.tplink_deco.diagnostics import (
    TO_REDACT,
    async_get_config_entry_diagnostics,
)


async def test_password_is_redacted() -> None:
    """The diagnostics payload redacts the password but keeps host/username."""
    entry = MagicMock()
    entry.data = {
        CONF_HOST: "192.168.0.1",
        CONF_USERNAME: "admin",
        CONF_PASSWORD: "supersecret",
    }
    entry.options = {}

    result = await async_get_config_entry_diagnostics(MagicMock(), entry)

    assert result["entry"]["data"][CONF_HOST] == "192.168.0.1"
    assert result["entry"]["data"][CONF_USERNAME] == "admin"
    assert result["entry"]["data"][CONF_PASSWORD] == REDACTED
    assert result["entry"]["options"] == {}


def test_to_redact_only_targets_credentials() -> None:
    """TO_REDACT is a frozenset limited to the router password and the TP-Link ID."""
    assert isinstance(TO_REDACT, frozenset)
    assert frozenset({CONF_PASSWORD, "app_email", "app_password"}) == TO_REDACT


async def test_tplink_id_is_redacted() -> None:
    """The TP-Link ID e-mail and password never reach the diagnostics."""
    entry = MagicMock()
    entry.data = {
        CONF_HOST: "192.168.0.1",
        CONF_USERNAME: "admin",
        CONF_PASSWORD: "secret",
        "app_email": "owner@example.com",
        "app_password": "tplink",
    }
    entry.options = {}
    result = await async_get_config_entry_diagnostics(MagicMock(), entry)
    assert result["entry"]["data"]["app_email"] == REDACTED
    assert result["entry"]["data"]["app_password"] == REDACTED
