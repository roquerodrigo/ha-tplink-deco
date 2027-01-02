"""Automatic update switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoAutoUpdateSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """Firmware updates that install by themselves."""

    _attr_translation_key = "auto_update"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:update"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_auto_update"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.auto_update is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether the updates install by themselves."""
        auto_update = self.coordinator.data.auto_update
        return auto_update.enabled if auto_update else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(
            lambda app: app.firmware.set_auto_update(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(
            lambda app: app.firmware.set_auto_update(enabled=False)
        )
