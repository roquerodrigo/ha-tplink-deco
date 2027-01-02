"""IoT network switch of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoIotNetworkSwitch(TpLinkDecoSettingEntity, SwitchEntity):
    """
    Wi-Fi network for smart-home devices, apart from the main one.

    Turning it on uses the 2.4 GHz band, the one those devices speak, as the app
    does. Turning it off stops it on every band.
    """

    _attr_translation_key = "iot_network"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:home-automation"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_iot_network"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.iot_network is not None

    @property
    def is_on(self) -> bool | None:
        """Return whether a band has the IoT network."""
        iot_network = self.coordinator.data.iot_network
        return iot_network.enabled if iot_network else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Turn it on."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_iot_network(band2_4=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Turn it off."""
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_iot_network(band2_4=False, band5=False)
        )
