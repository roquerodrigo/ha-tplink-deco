"""Switch for the SIP ALG of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoSipAlgSwitch(TpLinkDecoAppDevice, SwitchEntity):
    """Turns the SIP ALG on or off."""

    entity_description = SwitchEntityDescription(
        key="sip_alg",
        translation_key="sip_alg",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:phone-voip",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router offers this setting."""
        return snapshot.sip_alg is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether the SIP ALG is on."""
        value = self.app_data.sip_alg if self.app_data else None
        return None if value is None else value

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn the setting on."""
        await self.coordinator.async_execute(
            lambda app: app.router.set_sip_alg(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn the setting off."""
        await self.coordinator.async_execute(
            lambda app: app.router.set_sip_alg(enabled=False)
        )
