"""Switch for OFDMA of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoOfdmaSwitch(TpLinkDecoAppDevice, SwitchEntity):
    """Turns OFDMA on or off."""

    entity_description = SwitchEntityDescription(
        key="ofdma",
        translation_key="ofdma",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:wifi-cog",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router offers this setting."""
        return snapshot.ofdma is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether OFDMA is on."""
        value = self.app_data.ofdma if self.app_data else None
        return None if value is None else value.enabled

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn the setting on."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_ofdma(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn the setting off."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_ofdma(enabled=False)
        )
