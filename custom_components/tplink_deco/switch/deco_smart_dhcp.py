"""Smart DHCP switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoSmartDhcpSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """Smart DHCP of the router."""

    _attr_translation_key = "smart_dhcp"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:ip-network"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_smart_dhcp"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.smart_dhcp is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether smart DHCP is on."""
        return self.coordinator.data.smart_dhcp

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(
            lambda app: app.router.set_smart_dhcp(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(
            lambda app: app.router.set_smart_dhcp(enabled=False)
        )
