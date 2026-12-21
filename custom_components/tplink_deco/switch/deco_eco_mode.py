"""Switch for eco mode (lower transmit power) of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoEcoModeSwitch(TpLinkDecoAppDevice, SwitchEntity):
    """Turns eco mode (lower transmit power) on or off."""

    entity_description = SwitchEntityDescription(
        key="eco_mode",
        translation_key="eco_mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:leaf",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router offers this setting."""
        return snapshot.eco_mode is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether eco mode is on."""
        value = self.app_data.eco_mode if self.app_data else None
        return None if value is None else value.enabled

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn the setting on."""
        await self.coordinator.async_execute(
            lambda app: app.eco.set_eco_mode(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn the setting off."""
        await self.coordinator.async_execute(
            lambda app: app.eco.set_eco_mode(enabled=False)
        )
