"""Switch for HomeShield IoT protection of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoIotProtectionSwitch(TpLinkDecoAppDevice, SwitchEntity):
    """Turns HomeShield IoT protection on or off."""

    entity_description = SwitchEntityDescription(
        key="iot_protection",
        translation_key="iot_protection",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:shield-home",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router offers this setting."""
        return snapshot.protection is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether IoT protection is on."""
        value = self.app_data.protection if self.app_data else None
        return None if value is None else value.iot_protection

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn the setting on."""
        await self.coordinator.async_execute(
            lambda app: app.homeshield.set_protection(iot_protection=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn the setting off."""
        await self.coordinator.async_execute(
            lambda app: app.homeshield.set_protection(iot_protection=False)
        )
