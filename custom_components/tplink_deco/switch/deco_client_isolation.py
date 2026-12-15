"""Switch for client isolation of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoClientIsolationSwitch(TpLinkDecoAppDevice, SwitchEntity):
    """Turns client isolation on or off."""

    entity_description = SwitchEntityDescription(
        key="client_isolation",
        translation_key="client_isolation",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:lan-disconnect",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router offers this setting."""
        return snapshot.client_isolation is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether Wi-Fi clients are kept apart."""
        value = self.app_data.client_isolation if self.app_data else None
        return None if value is None else value

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn the setting on."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_client_isolation(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn the setting off."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_client_isolation(enabled=False)
        )
