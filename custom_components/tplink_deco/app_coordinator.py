"""Coordinator for the settings read over the Deco app protocol (TMP)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api.errors import (
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientError,
)
from .const import DOMAIN, LOGGER

if TYPE_CHECKING:
    from collections.abc import Callable
    from datetime import timedelta

    from homeassistant.core import HomeAssistant
    from tplink_deco_api import DecoAppClient

    from .api import TpLinkDecoAppApiClient, TpLinkDecoAppSnapshot
    from .data import TpLinkDecoConfigEntry


class TpLinkDecoAppDataUpdateCoordinator(
    DataUpdateCoordinator["TpLinkDecoAppSnapshot"]
):
    """Polls the mesh-wide settings the app manages and runs commands on them."""

    config_entry: TpLinkDecoConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        *,
        config_entry: TpLinkDecoConfigEntry,
        client: TpLinkDecoAppApiClient,
        update_interval: timedelta,
    ) -> None:
        """Initialize the coordinator with its TMP client."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN} app",
            update_interval=update_interval,
        )
        self._client = client

    async def _async_update_data(self) -> TpLinkDecoAppSnapshot:
        try:
            return await self.hass.async_add_executor_job(self._client.get_snapshot)
        except TpLinkDecoApiClientAuthenticationError as exception:
            LOGGER.warning("TP-Link ID authentication failed: %s", exception)
            raise ConfigEntryAuthFailed(exception) from exception
        except TpLinkDecoApiClientError as exception:
            LOGGER.warning("Failed to fetch the app settings: %s", exception)
            raise UpdateFailed(exception) from exception

    async def async_execute(self, action: Callable[[DecoAppClient], None]) -> None:
        """Run a command against the router, then refresh the settings."""
        try:
            await self.hass.async_add_executor_job(self._client.execute, action)
        except TpLinkDecoApiClientError as exception:
            raise HomeAssistantError(str(exception)) from exception
        await self.async_request_refresh()
