"""Form schema of the address, the credentials and the polling of a router."""

from typing import TYPE_CHECKING

import probatio
from homeassistant.const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_SCAN_INTERVAL,
    CONF_TIMEOUT,
    CONF_USERNAME,
    UnitOfTime,
)
from homeassistant.helpers import selector

from ..const import (
    CONF_APP_EMAIL,
    CONF_APP_PASSWORD,
    CONF_LINK_CLIENTS_BY_MAC,
    DEFAULT_HOST,
    DEFAULT_LINK_CLIENTS_BY_MAC,
    DEFAULT_SCAN_INTERVAL_SECONDS,
    DEFAULT_TIMEOUT_SECONDS,
    DEFAULT_USERNAME,
    MAX_SCAN_INTERVAL_SECONDS,
    MAX_TIMEOUT_SECONDS,
    MIN_SCAN_INTERVAL_SECONDS,
    MIN_TIMEOUT_SECONDS,
)

if TYPE_CHECKING:
    from ..models import TpLinkDecoConfigData


def build_router_schema(
    config: TpLinkDecoConfigData | None, *, is_password_required: bool = True
) -> probatio.Schema:
    """Return the form, filled in with a configuration except for its passwords."""
    password_marker = probatio.Required if is_password_required else probatio.Optional
    filled: TpLinkDecoConfigData = config or {
        "host": DEFAULT_HOST,
        "username": DEFAULT_USERNAME,
        "password": "",
    }
    return probatio.Schema(
        {
            probatio.Required(
                CONF_HOST, default=filled["host"]
            ): selector.TextSelector(),
            probatio.Required(
                CONF_USERNAME, default=filled["username"]
            ): selector.TextSelector(),
            password_marker(CONF_PASSWORD): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD),
            ),
            # A suggestion can be emptied, which is how the TP-Link ID is removed.
            probatio.Optional(
                CONF_APP_EMAIL,
                description={"suggested_value": filled.get("app_email")},
            ): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.EMAIL),
            ),
            probatio.Optional(CONF_APP_PASSWORD): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD),
            ),
            probatio.Required(
                CONF_SCAN_INTERVAL,
                default=filled.get("scan_interval", DEFAULT_SCAN_INTERVAL_SECONDS),
            ): _build_seconds_selector(
                MIN_SCAN_INTERVAL_SECONDS, MAX_SCAN_INTERVAL_SECONDS
            ),
            probatio.Required(
                CONF_TIMEOUT,
                default=filled.get("timeout", DEFAULT_TIMEOUT_SECONDS),
            ): _build_seconds_selector(MIN_TIMEOUT_SECONDS, MAX_TIMEOUT_SECONDS),
            probatio.Required(
                CONF_LINK_CLIENTS_BY_MAC,
                default=filled.get("link_clients_by_mac", DEFAULT_LINK_CLIENTS_BY_MAC),
            ): selector.BooleanSelector(),
        }
    )


def _build_seconds_selector(minimum: int, maximum: int) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=minimum,
            max=maximum,
            step=1,
            unit_of_measurement=UnitOfTime.SECONDS,
            mode=selector.NumberSelectorMode.BOX,
        ),
    )
