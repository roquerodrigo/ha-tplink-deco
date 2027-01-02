"""IoT band switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoIotBand2gSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """IoT network on the 2.4 GHz band."""

    _attr_translation_key = "iot_band_2g"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:home-automation"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_iot_band_2g"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        network = snapshot.iot_network
        return network is not None and network.band2_4 is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether the IoT network uses the band."""
        iot_network = self.coordinator.data.iot_network
        return iot_network.band2_4 if iot_network else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_iot_network(band2_4=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_iot_network(band2_4=False)
        )
