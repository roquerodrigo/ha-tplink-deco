"""Coordinator that polls the settings the Deco app manages."""

from datetime import timedelta
from typing import TYPE_CHECKING, cast

from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
    UpdateFailedUnreachable,
)

from ..api import (
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
    TpLinkDecoApiClientError,
    TpLinkDecoAppApiClient,
)
from ..const import APP_SCAN_INTERVAL_SECONDS, DEFAULT_TIMEOUT_SECONDS, DOMAIN, LOGGER
from ..models import TpLinkDecoAppSnapshot

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant.core import HomeAssistant
    from tplink_deco_api import DecoAppClient

    from ..models import TpLinkDecoConfigData, TpLinkDecoConfigEntry


class TpLinkDecoAppCoordinator(DataUpdateCoordinator[TpLinkDecoAppSnapshot]):
    """
    Poll the settings of the app and run its commands.

    The mesh works without them, so the setup never waits for the first refresh.
    Until it lands the snapshot is empty, as if the model offered nothing.
    """

    config_entry: TpLinkDecoConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: TpLinkDecoConfigEntry,
        client: TpLinkDecoAppApiClient,
    ) -> None:
        """Initialize the coordinator with an empty snapshot."""
        super().__init__(
            hass=hass,
            logger=LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN} app",
            update_interval=timedelta(seconds=APP_SCAN_INTERVAL_SECONDS),
            always_update=False,
        )
        self._client = client
        self.data = TpLinkDecoAppSnapshot()

    async def _async_update_data(self) -> TpLinkDecoAppSnapshot:
        """Read the settings."""
        try:
            return await self._client.async_get_snapshot()
        except TpLinkDecoApiClientAuthenticationError as exception:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN,
                translation_key="invalid_app_auth",
            ) from exception
        except TpLinkDecoApiClientError as exception:
            failure = (
                UpdateFailedUnreachable
                if isinstance(exception, TpLinkDecoApiClientCommunicationError)
                else UpdateFailed
            )
            raise failure(
                translation_domain=DOMAIN,
                translation_key="app_update_failed",
                translation_placeholders={"error": str(exception)},
            ) from exception

    async def async_execute[Result](
        self, action: Callable[[DecoAppClient], Result]
    ) -> None:
        """Run a command, then read the settings again."""
        try:
            await self._client.async_execute(action)
        except TpLinkDecoApiClientError as exception:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(exception)},
            ) from exception
        await self.async_request_refresh()


def build_app_coordinator(
    hass: HomeAssistant, entry: TpLinkDecoConfigEntry
) -> TpLinkDecoAppCoordinator | None:
    """Return the coordinator of an entry, or ``None`` when it has no TP-Link ID."""
    config = cast("TpLinkDecoConfigData", entry.data)
    email, password = config.get("app_email"), config.get("app_password")
    if not email or not password:
        return None
    client = TpLinkDecoAppApiClient(
        hass=hass,
        host=config["host"],
        email=email,
        password=password,
        timeout=float(config.get("timeout", DEFAULT_TIMEOUT_SECONDS)),
    )
    entry.async_on_unload(client.async_close)
    return TpLinkDecoAppCoordinator(hass=hass, config_entry=entry, client=client)
