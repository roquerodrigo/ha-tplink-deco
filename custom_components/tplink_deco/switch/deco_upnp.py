"""Switch for UPnP of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoUpnpSwitch(TpLinkDecoAppDevice, SwitchEntity):
    """Turns UPnP on or off."""

    entity_description = SwitchEntityDescription(
        key="upnp",
        translation_key="upnp",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:router-network",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router offers this setting."""
        return snapshot.upnp is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether UPnP is on."""
        value = self.app_data.upnp if self.app_data else None
        return None if value is None else value

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn the setting on."""
        await self.coordinator.async_execute(
            lambda app: app.router.set_upnp(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn the setting off."""
        await self.coordinator.async_execute(
            lambda app: app.router.set_upnp(enabled=False)
        )
