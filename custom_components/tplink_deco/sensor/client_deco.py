"""Node sensor of a client."""

from homeassistant.components.sensor import SensorEntity

from ..devices import name_decos
from ..entities import TpLinkDecoClientAppEntity


class TpLinkDecoClientDecoSensor(TpLinkDecoClientAppEntity, SensorEntity):
    """Node a client is connected through."""

    _attr_translation_key = "deco"
    _attr_icon = "mdi:router-wireless"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_deco"

    @property
    def native_value(self) -> str | None:
        """Return the name of the node."""
        if self.link is None:
            return None
        names = name_decos(self._app_coordinator.data.devices or ())
        return names.get(self.link.device_id)

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        """Return the MAC address of the node and the band the client uses."""
        link = self.link
        for device in self._app_coordinator.data.devices or ():
            if link and device.device_id == link.device_id:
                band = {"band": link.band} if link.band else {}
                return {"deco_mac": device.mac, **band}
        return {}
