"""IoT protection switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoIotProtectionSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """IoT protection of HomeShield."""

    _attr_translation_key = "iot_protection"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:shield-home"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_iot_protection"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.protection is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether IoT protection is on."""
        protection = self.coordinator.data.protection
        return protection.iot_protection if protection else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(
            lambda app: app.homeshield.set_protection(iot_protection=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(
            lambda app: app.homeshield.set_protection(iot_protection=False)
        )
