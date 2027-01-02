"""SIP ALG switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoSipAlgSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """SIP ALG of the router."""

    _attr_translation_key = "sip_alg"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:phone-voip"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_sip_alg"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.sip_alg is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether the SIP ALG is on."""
        return self.coordinator.data.sip_alg

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(
            lambda app: app.router.set_sip_alg(enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(
            lambda app: app.router.set_sip_alg(enabled=False)
        )
