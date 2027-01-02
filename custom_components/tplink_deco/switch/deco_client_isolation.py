"""Client isolation switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoClientIsolationSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """Isolation of the Wi-Fi clients from each other."""

    _attr_translation_key = "client_isolation"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:lan-disconnect"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_client_isolation"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.client_isolation is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether the clients are kept apart."""
        return self.coordinator.data.client_isolation

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_client_isolation(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_client_isolation(enabled=False)
        )
