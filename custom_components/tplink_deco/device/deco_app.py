"""Base device for per-Deco entities backed by the Deco app protocol (TMP)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .deco import TpLinkDecoDecoDevice

if TYPE_CHECKING:
    from collections.abc import Callable

    from tplink_deco_api import DecoAppClient, Device

    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot
    from custom_components.tplink_deco.app_coordinator import (
        TpLinkDecoAppDataUpdateCoordinator,
    )


class TpLinkDecoDecoAppDevice(TpLinkDecoDecoDevice):
    """
    A Deco node entity that reads and acts through the app protocol.

    It lives on the node's device, which the web-API coordinator manages, and
    also follows the app coordinator so its state changes with either.
    """

    async def async_added_to_hass(self) -> None:
        """Also refresh when the app settings change."""
        await super().async_added_to_hass()
        app_coordinator = self.app_coordinator
        if app_coordinator is not None:
            self.async_on_remove(
                app_coordinator.async_add_listener(self._handle_coordinator_update)
            )

    @property
    def available(self) -> bool:
        """Return whether the node is known to both the web API and the app."""
        return super().available and self.app_node is not None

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
    def app_node(self) -> Device | None:
        """Return this node as the app lists it (it carries the ``device_id``)."""
        devices = self.app_data.devices if self.app_data else None
        return next((d for d in devices or () if d.mac == self._node_mac), None)

    async def async_execute(self, action: Callable[[DecoAppClient], None]) -> None:
        """Run a command through the app coordinator."""
        app_coordinator = self.app_coordinator
        if app_coordinator is not None:
            await app_coordinator.async_execute(action)
