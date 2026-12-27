"""Scheduled reboot switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoRebootScheduleSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """Reboot of the mesh on a schedule."""

    _attr_translation_key = "reboot_schedule"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:restart"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_reboot_schedule"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.reboot_schedule is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether the mesh reboots on a schedule."""
        reboot_schedule = self.coordinator.data.reboot_schedule
        return reboot_schedule.enabled if reboot_schedule else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(
            lambda app: app.firmware.set_reboot_schedule(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(
            lambda app: app.firmware.set_reboot_schedule(enabled=False)
        )
