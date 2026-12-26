"""Config flow for tplink_deco."""

from typing import TYPE_CHECKING, cast

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .api import (
    TpLinkDecoApiClient,
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
    TpLinkDecoApiClientError,
)
from .const import DEFAULT_TIMEOUT_SECONDS, DOMAIN, LOGGER
from .flows import build_router_schema

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .models import TpLinkDecoConfigData


class TpLinkDecoFlowHandler(ConfigFlow, domain=DOMAIN):
    """Config flow for TP-Link Deco."""

    VERSION = 1
    MINOR_VERSION = 2

    # Home Assistant declares ``dict[str, Any] | None`` for the input of the
    # steps; the narrower type is what the form schema guarantees.
    async def async_step_user(  # type: ignore[override]
        self,
        user_input: TpLinkDecoConfigData | None = None,
    ) -> ConfigFlowResult:
        """Add a router."""
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = _normalize(user_input)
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
            user_input = _normalize(user_input)
            errors = await self._async_validate(user_input)
            if not errors:
                await self.async_set_unique_id(user_input["host"])
                self._abort_if_unique_id_mismatch()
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
            user_input = _normalize(user_input, stored_password=config["password"])
            errors = await self._async_validate(user_input)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates=user_input
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=build_router_schema(
                user_input or config, is_password_required=False
            ),
            errors=errors,
        )

    async def _async_validate(self, config: TpLinkDecoConfigData) -> dict[str, str]:
        """Read the router and return the form errors, empty on success."""
        client = TpLinkDecoApiClient(
            hass=self.hass,
            host=config["host"],
            username=config["username"],
            password=config["password"],
            timeout=float(config.get("timeout", DEFAULT_TIMEOUT_SECONDS)),
        )
        try:
            await client.async_get_snapshot()
        except TpLinkDecoApiClientAuthenticationError as exception:
            LOGGER.debug("Credentials rejected: %s", exception)
            return {"base": "auth"}
        except TpLinkDecoApiClientCommunicationError as exception:
            LOGGER.debug("Router unreachable: %s", exception)
            return {"base": "connection"}
        except TpLinkDecoApiClientError:
            LOGGER.exception("Failed to validate the router")
            return {"base": "unknown"}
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
