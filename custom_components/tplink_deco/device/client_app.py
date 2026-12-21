"""Base device for per-client entities backed by the Deco app protocol (TMP)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .client import TpLinkDecoClientDevice

if TYPE_CHECKING:
    from collections.abc import Callable

    from tplink_deco_api import ClientLink, DecoAppClient, Device

    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot
    from custom_components.tplink_deco.app_coordinator import (
        TpLinkDecoAppDataUpdateCoordinator,
    )


class TpLinkDecoClientAppDevice(TpLinkDecoClientDevice):
    """
    A client entity that reads and acts through the app protocol.

    It lives on the client's device and also follows the app coordinator.
    """

    async def async_added_to_hass(self) -> None:
        """Also refresh when the app data change."""
        await super().async_added_to_hass()
        app_coordinator = self.app_coordinator
        if app_coordinator is not None:
            self.async_on_remove(
                app_coordinator.async_add_listener(self._handle_coordinator_update)
            )

    @property
    def available(self) -> bool:
        """Return whether the app data have been read."""
        return super().available and self.app_data is not None

    @property
    def app_coordinator(self) -> TpLinkDecoAppDataUpdateCoordinator | None:
        """Return the app coordinator, or ``None`` without a TP-Link ID."""
        return self.coordinator.config_entry.runtime_data.app_coordinator

    @property
    def app_data(self) -> TpLinkDecoAppSnapshot | None:
        """Return the latest app snapshot."""
        app_coordinator = self.app_coordinator
        return app_coordinator.data if app_coordinator else None

    @property
    def app_devices(self) -> tuple[Device, ...]:
        """Return the mesh's Deco nodes as the app lists them."""
        devices = self.app_data.devices if self.app_data else None
        return devices or ()

    @property
    def client_link(self) -> ClientLink | None:
        """Return which Deco this client uses, from the app's client list."""
        links = self.app_data.client_links if self.app_data else None
        return next(
            (link for link in links or () if link.mac == self._client_mac), None
        )

    def deco_for(self, device_id: str | None) -> Device | None:
        """Return the Deco node with ``device_id``."""
        return next((d for d in self.app_devices if d.device_id == device_id), None)

    async def async_execute(self, action: Callable[[DecoAppClient], None]) -> None:
        """Run a command through the app coordinator."""
        app_coordinator = self.app_coordinator
        if app_coordinator is not None:
            await app_coordinator.async_execute(action)
