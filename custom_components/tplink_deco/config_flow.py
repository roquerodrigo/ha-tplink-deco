"""Config flow for tplink_deco."""

from typing import TYPE_CHECKING, cast

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST

from .api import (
    TpLinkDecoApiClient,
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
    TpLinkDecoApiClientError,
    TpLinkDecoApiClientResponseError,
    TpLinkDecoAppApiClient,
)
from .const import DEFAULT_TIMEOUT_SECONDS, DOMAIN, LOGGER
from .flows import build_router_schema

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .models import TpLinkDecoConfigData, TpLinkDecoConfigEntry


class TpLinkDecoFlowHandler(ConfigFlow, domain=DOMAIN):
    """
    Config flow for TP-Link Deco.

    The address is the only identity there is. The router gives no serial number,
    and the MAC address of the main node changes when the mesh elects another. So
    the unique id moves with the address.

    What the address alone can refuse is refused before the credentials are tested,
    because each login signs the user out of the Deco app.
    """

    VERSION = 1
    MINOR_VERSION = 3

    # Home Assistant declares ``dict[str, Any] | None`` for the input of the
    # steps; the narrower type is what the form schema guarantees.
    async def async_step_user(  # type: ignore[override]
        self,
        user_input: TpLinkDecoConfigData | None = None,
    ) -> ConfigFlowResult:
        """Add a router."""
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = _normalize_app_login(_normalize(user_input))
            self._async_abort_entries_match({CONF_HOST: user_input["host"]})
            errors = await self._async_validate(user_input)
            if not errors:
                await self.async_set_unique_id(user_input["host"])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input["host"],
                    data=user_input,
                )
        return self.async_show_form(
            step_id="user",
            data_schema=build_router_schema(user_input),
            errors=errors,
        )

    async def async_step_reauth(
        self,
        entry_data: Mapping[str, str],  # noqa: ARG002 -- part of the signature Home Assistant calls
    ) -> ConfigFlowResult:
        """Start reauthentication after the router rejected the credentials."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self,
        user_input: TpLinkDecoConfigData | None = None,
    ) -> ConfigFlowResult:
        """Ask for new credentials of the same router."""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        config = cast("TpLinkDecoConfigData", entry.data)
        if user_input is not None:
            user_input = _normalize_app_login(_normalize(user_input), config)
            if user_input["host"] != config["host"]:
                return self.async_abort(reason="unique_id_mismatch")
            errors = await self._async_validate(user_input)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates=user_input
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=build_router_schema(user_input or config),
            errors=errors,
        )

    async def async_step_reconfigure(
        self,
        user_input: TpLinkDecoConfigData | None = None,
    ) -> ConfigFlowResult:
        """Edit an entry, whose password is kept when the field is left empty."""
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()
        config = cast("TpLinkDecoConfigData", entry.data)
        if user_input is not None:
            user_input = _normalize_app_login(
                _normalize(user_input, stored_password=config["password"]), config
            )
            if user_input["host"] != config["host"]:
                self._async_abort_entries_match({CONF_HOST: user_input["host"]})
            errors = await self._async_validate(user_input, in_use=config)
            if not errors:
                return self._async_update_router(entry, user_input)
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=build_router_schema(
                user_input or config, is_password_required=False
            ),
            errors=errors,
        )

    def _async_update_router(
        self, entry: TpLinkDecoConfigEntry, user_input: TpLinkDecoConfigData
    ) -> ConfigFlowResult:
        """Store the new configuration, with an identity that follows the address."""
        old_host, new_host = entry.data[CONF_HOST], user_input["host"]
        if new_host == old_host:
            return self.async_update_reload_and_abort(entry, data_updates=user_input)
        return self.async_update_reload_and_abort(
            entry,
            unique_id=new_host,
            title=new_host if entry.title == old_host else entry.title,
            data_updates=user_input,
        )

    async def _async_validate(
        self,
        config: TpLinkDecoConfigData,
        in_use: TpLinkDecoConfigData | None = None,
    ) -> dict[str, str]:
        """Test what the form asks for and return its errors, empty on success."""
        if config.get("app_email") and not config.get("app_password"):
            return {"base": "app_auth"}
        if in_use is None or not _is_same_login(config, in_use):
            errors = await self._async_validate_router(config)
            if errors:
                return errors
        return await self._async_validate_app(config)

    async def _async_validate_router(
        self, config: TpLinkDecoConfigData
    ) -> dict[str, str]:
        """Read the router over a session of its own."""
        client = TpLinkDecoApiClient(
            hass=self.hass,
            host=config["host"],
            username=config["username"],
            password=config["password"],
            timeout=float(config.get("timeout", DEFAULT_TIMEOUT_SECONDS)),
        )
        try:
            await client.async_get_snapshot(include_performance=False)
        except TpLinkDecoApiClientAuthenticationError as exception:
            LOGGER.debug("Credentials rejected: %s", exception)
            return {"base": "auth"}
        except TpLinkDecoApiClientCommunicationError as exception:
            LOGGER.debug("Router unreachable: %s", exception)
            return {"base": "connection"}
        except TpLinkDecoApiClientResponseError as exception:
            LOGGER.debug("Router refused the request: %s", exception)
            return {"base": "refused"}
        except TpLinkDecoApiClientError:
            LOGGER.exception("Failed to validate the router")
            return {"base": "unknown"}
        return {}

    async def _async_validate_app(self, config: TpLinkDecoConfigData) -> dict[str, str]:
        """Sign in as the Deco app does, when there is a TP-Link ID."""
        email, password = config.get("app_email"), config.get("app_password")
        if not email or not password:
            return {}
        client = TpLinkDecoAppApiClient(
            hass=self.hass,
            host=config["host"],
            email=email,
            password=password,
            timeout=float(config.get("timeout", DEFAULT_TIMEOUT_SECONDS)),
        )
        try:
            await client.async_validate()
        except TpLinkDecoApiClientAuthenticationError as exception:
            LOGGER.debug("TP-Link ID rejected: %s", exception)
            return {"base": "app_auth"}
        except TpLinkDecoApiClientError as exception:
            LOGGER.debug("App protocol not available: %s", exception)
            return {"base": "app_connection"}
        return {}


def _normalize(
    user_input: TpLinkDecoConfigData, stored_password: str = ""
) -> TpLinkDecoConfigData:
    """Return the input as it is stored, with the password that was left empty."""
    return {
        **user_input,
        "host": user_input["host"].strip(),
        "password": user_input.get("password") or stored_password,
    }


def _normalize_app_login(
    user_input: TpLinkDecoConfigData, config: TpLinkDecoConfigData | None = None
) -> TpLinkDecoConfigData:
    """
    Return the input with the TP-Link ID as it is stored.

    An empty password keeps the stored one, but only for the same account: the
    router blocks an account for a while after several wrong passwords. An update of
    the entry keeps the keys it does not get, so one that is removed is emptied.
    """
    normalized = user_input.copy()
    email = normalized.pop("app_email", "").strip()
    password = normalized.pop("app_password", "")
    stored_email = config.get("app_email", "") if config else ""
    if not email and not stored_email:
        return normalized
    if config and email == stored_email:
        password = password or config.get("app_password", "")
    return {
        **normalized,
        "app_email": email,
        "app_password": password if email else "",
    }


def _is_same_login(
    user_input: TpLinkDecoConfigData, config: TpLinkDecoConfigData
) -> bool:
    """
    Tell whether the router and its credentials are the ones the entry uses.

    Testing them again would end the session of the entry, whose next poll signs in
    and ends the one of the form: the form then fails with credentials that work.
    """
    return (
        user_input["host"] == config["host"]
        and user_input["username"] == config["username"]
        and user_input["password"] == config["password"]
    )
