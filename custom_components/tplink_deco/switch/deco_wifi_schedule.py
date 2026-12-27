"""Wi-Fi schedule switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoWifiScheduleSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """Schedule that turns the Wi-Fi off."""

    _attr_translation_key = "wifi_schedule"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:wifi-clock"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_wifi_schedule"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.wifi_schedule is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether the schedule is on."""
        wifi_schedule = self.coordinator.data.wifi_schedule
        return wifi_schedule.enabled if wifi_schedule else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(
            lambda app: app.eco.set_wifi_schedule(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(
            lambda app: app.eco.set_wifi_schedule(enabled=False)
        )
