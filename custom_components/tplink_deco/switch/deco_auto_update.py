"""Switch for automatic firmware updates of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoAutoUpdateSwitch(TpLinkDecoAppDevice, SwitchEntity):
    """Turns automatic firmware updates on or off."""

    entity_description = SwitchEntityDescription(
        key="auto_update",
        translation_key="auto_update",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:update",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router offers this setting."""
        return snapshot.auto_update is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether firmware updates install by themselves."""
        value = self.app_data.auto_update if self.app_data else None
        return None if value is None else value.enabled

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn the setting on."""
        await self.coordinator.async_execute(
            lambda app: app.firmware.set_auto_update(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn the setting off."""
        await self.coordinator.async_execute(
            lambda app: app.firmware.set_auto_update(enabled=False)
        )
