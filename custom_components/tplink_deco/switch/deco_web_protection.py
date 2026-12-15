"""Switch for HomeShield web protection of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoWebProtectionSwitch(TpLinkDecoAppDevice, SwitchEntity):
    """Turns HomeShield web protection on or off."""

    entity_description = SwitchEntityDescription(
        key="web_protection",
        translation_key="web_protection",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:web-check",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router offers this setting."""
        return snapshot.protection is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether web protection is on."""
        value = self.app_data.protection if self.app_data else None
        return None if value is None else value.web_protection

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn the setting on."""
        await self.coordinator.async_execute(
            lambda app: app.homeshield.set_protection(web_protection=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn the setting off."""
        await self.coordinator.async_execute(
            lambda app: app.homeshield.set_protection(web_protection=False)
        )
