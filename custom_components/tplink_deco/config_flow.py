"""Config flow for TP-Link Deco."""

from __future__ import annotations

from typing import TYPE_CHECKING, NotRequired, TypedDict, cast

import probatio
from homeassistant import config_entries
from homeassistant.const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_SCAN_INTERVAL,
    CONF_TIMEOUT,
    CONF_USERNAME,
    UnitOfTime,
)
from homeassistant.helpers import selector

from .api import TpLinkDecoApiClient, TpLinkDecoAppApiClient
from .api.errors import (
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
    TpLinkDecoApiClientError,
)
from .const import (
    CONF_APP_EMAIL,
    CONF_APP_PASSWORD,
    CONF_LINK_CLIENTS_BY_MAC,
    DEFAULT_LINK_CLIENTS_BY_MAC,
    DEFAULT_SCAN_INTERVAL_SECONDS,
    DEFAULT_TIMEOUT_SECONDS,
    DOMAIN,
    LOGGER,
    MAX_SCAN_INTERVAL_SECONDS,
    MAX_TIMEOUT_SECONDS,
    MIN_SCAN_INTERVAL_SECONDS,
    MIN_TIMEOUT_SECONDS,
)

if TYPE_CHECKING:
    from collections.abc import Mapping


class TpLinkDecoUserInput(TypedDict):
    """
    Shape of the user-submitted config flow payload.

    Every field beyond the credentials is ``NotRequired`` to keep older config
    entries (created before the field existed) loadable via the reconfigure
    step.
    """

    host: str
    username: str
    password: str
    scan_interval: NotRequired[int]
    timeout: NotRequired[int]
    link_clients_by_mac: NotRequired[bool]
    app_email: NotRequired[str]
    app_password: NotRequired[str]


class TpLinkDecoFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for TP-Link Deco."""

    VERSION = 1
    MINOR_VERSION = 2

    async def async_step_user(  # type: ignore[override]
        self,
        user_input: TpLinkDecoUserInput | None = None,
    ) -> config_entries.ConfigFlowResult:
        """
        Handle the initial configuration step.

        Narrows HA's ``dict[str, Any] | None`` signature to a TypedDict; the
        override is safe because the form schema only accepts these keys.
        """
        _errors: dict[str, str] = {}
        if user_input is not None:
            _errors = await self._validate(user_input)
            if not _errors:
                await self.async_set_unique_id(user_input[CONF_HOST])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input[CONF_HOST],
                    data=dict(user_input),
                )

        return self.async_show_form(
            step_id="user",
            data_schema=self._build_schema(user_input),
            errors=_errors,
        )

    async def async_step_reauth(
        self,
        entry_data: TpLinkDecoUserInput,  # noqa: ARG002 -- HA reauth contract requires this parameter
    ) -> config_entries.ConfigFlowResult:
        """Start reauthentication after the router rejected the credentials."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self,
        user_input: TpLinkDecoUserInput | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Revalidate the credentials and update the existing entry."""
        entry = self._get_reauth_entry()
        _errors: dict[str, str] = {}
        if user_input is not None:
            _errors = await self._validate(user_input)
            if not _errors:
                await self.async_set_unique_id(user_input[CONF_HOST])
                self._abort_if_unique_id_mismatch()
                return self.async_update_reload_and_abort(
                    entry,
                    data=dict(user_input),
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=self._build_schema(
                user_input or cast("TpLinkDecoUserInput", dict(entry.data)),
            ),
            errors=_errors,
        )

    async def async_step_reconfigure(
        self,
        user_input: TpLinkDecoUserInput | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Handle reconfiguration of an existing entry."""
        entry = self._get_reconfigure_entry()
        _errors: dict[str, str] = {}
        if user_input is not None:
            user_input = _keep_stored_passwords(user_input, entry.data)
            if _same_router_login(user_input, entry.data):
                _errors = await self._validate_app(user_input)
            else:
                _errors = await self._validate(user_input)
            if not _errors:
                return self.async_update_reload_and_abort(
                    entry,
                    data=dict(user_input),
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self._build_schema(
                user_input or cast("TpLinkDecoUserInput", dict(entry.data)),
                password_required=False,
            ),
            errors=_errors,
        )

    async def _validate(self, user_input: TpLinkDecoUserInput) -> dict[str, str]:
        """Validate credentials and return any flow errors."""
        try:
            await self.hass.async_add_executor_job(
                self._test_credentials,
                user_input[CONF_HOST],
                user_input[CONF_USERNAME],
                user_input[CONF_PASSWORD],
                float(user_input.get(CONF_TIMEOUT, DEFAULT_TIMEOUT_SECONDS)),
            )
        except TpLinkDecoApiClientAuthenticationError as exception:
            LOGGER.warning("Failed to authenticate with the router: %s", exception)
            return {"base": "auth"}
        except TpLinkDecoApiClientCommunicationError as exception:
            LOGGER.error("Failed to connect to the router: %s", exception)
            return {"base": "connection"}
        except TpLinkDecoApiClientError:
            LOGGER.exception("Failed to validate the router credentials")
            return {"base": "unknown"}
        return await self._validate_app(user_input)

    async def _validate_app(self, user_input: TpLinkDecoUserInput) -> dict[str, str]:
        """Check the optional TP-Link ID against the Deco app protocol."""
        email = user_input.get(CONF_APP_EMAIL)
        if not email:
            return {}
        password = user_input.get(CONF_APP_PASSWORD)
        if not password:
            return {"base": "app_auth"}
        client = TpLinkDecoAppApiClient(
            host=user_input[CONF_HOST],
            email=email,
            password=password,
            timeout=float(user_input.get(CONF_TIMEOUT, DEFAULT_TIMEOUT_SECONDS)),
        )
        try:
            await self.hass.async_add_executor_job(client.validate)
        except TpLinkDecoApiClientAuthenticationError as exception:
            LOGGER.warning("Failed to log in with the TP-Link ID: %s", exception)
            return {"base": "app_auth"}
        except TpLinkDecoApiClientError as exception:
            LOGGER.error("Failed to reach the router over TMP: %s", exception)
            return {"base": "app_connection"}
        return {}

    @staticmethod
    def _build_schema(
        defaults: TpLinkDecoUserInput | None,
        *,
        password_required: bool = True,
    ) -> probatio.Schema:
        """Build the credentials + options schema, prefilled with defaults."""
        password_marker = probatio.Required if password_required else probatio.Optional
        prefill: TpLinkDecoUserInput = defaults or TpLinkDecoUserInput(
            host="192.168.0.1",
            username="admin",
            password="",
        )
        return probatio.Schema(
            {
                probatio.Required(
                    CONF_HOST,
                    default=prefill.get(CONF_HOST, "192.168.0.1"),
                ): selector.TextSelector(
                    selector.TextSelectorConfig(
                        type=selector.TextSelectorType.TEXT,
                    ),
                ),
                probatio.Required(
                    CONF_USERNAME,
                    default=prefill.get(CONF_USERNAME, "admin"),
                ): selector.TextSelector(
                    selector.TextSelectorConfig(
                        type=selector.TextSelectorType.TEXT,
                    ),
                ),
                password_marker(CONF_PASSWORD): selector.TextSelector(
                    selector.TextSelectorConfig(
                        type=selector.TextSelectorType.PASSWORD,
                    ),
                ),
                probatio.Optional(
                    CONF_APP_EMAIL,
                    description={"suggested_value": prefill.get(CONF_APP_EMAIL)},
                ): selector.TextSelector(
                    selector.TextSelectorConfig(
                        type=selector.TextSelectorType.EMAIL,
                    ),
                ),
                probatio.Optional(CONF_APP_PASSWORD): selector.TextSelector(
                    selector.TextSelectorConfig(
                        type=selector.TextSelectorType.PASSWORD,
                    ),
                ),
                probatio.Required(
                    CONF_SCAN_INTERVAL,
                    default=prefill.get(
                        CONF_SCAN_INTERVAL,
                        DEFAULT_SCAN_INTERVAL_SECONDS,
                    ),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL_SECONDS,
                        max=MAX_SCAN_INTERVAL_SECONDS,
                        step=1,
                        unit_of_measurement=UnitOfTime.SECONDS,
                        mode=selector.NumberSelectorMode.BOX,
                    ),
                ),
                probatio.Required(
                    CONF_TIMEOUT,
                    default=prefill.get(CONF_TIMEOUT, DEFAULT_TIMEOUT_SECONDS),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=MIN_TIMEOUT_SECONDS,
                        max=MAX_TIMEOUT_SECONDS,
                        step=1,
                        unit_of_measurement=UnitOfTime.SECONDS,
                        mode=selector.NumberSelectorMode.BOX,
                    ),
                ),
                probatio.Required(
                    CONF_LINK_CLIENTS_BY_MAC,
                    default=prefill.get(
                        CONF_LINK_CLIENTS_BY_MAC,
                        DEFAULT_LINK_CLIENTS_BY_MAC,
                    ),
                ): selector.BooleanSelector(),
            }
        )

    def _test_credentials(
        self,
        host: str,
        username: str,
        password: str,
        timeout: float,
    ) -> None:
        """Validate credentials by connecting to the router (runs in executor)."""
        client = TpLinkDecoApiClient(
            host=host,
            username=username,
            password=password,
            timeout=timeout,
        )
        client.get_snapshot()


def _keep_stored_passwords(
    user_input: TpLinkDecoUserInput,
    stored: Mapping[str, str],
) -> TpLinkDecoUserInput:
    """Treat blank password fields as "keep the stored one"."""
    merged = dict(user_input)
    for key in (CONF_PASSWORD, CONF_APP_PASSWORD):
        if not merged.get(key) and stored.get(key):
            merged[key] = stored[key]
    return cast("TpLinkDecoUserInput", merged)


def _same_router_login(
    user_input: TpLinkDecoUserInput,
    stored: Mapping[str, str],
) -> bool:
    """
    Return whether the router address and credentials are the stored ones.

    The Deco allows one web session per account, so logging in again from the
    flow would collide with the running integration's session; credentials
    that are already in use need no second check.
    """
    return all(
        user_input.get(key) == stored.get(key)
        for key in (CONF_HOST, CONF_USERNAME, CONF_PASSWORD)
    )
