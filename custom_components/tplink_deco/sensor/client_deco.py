"""Sensor for the Deco node a client is attached to."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription

from custom_components.tplink_deco.device import TpLinkDecoClientAppDevice


class TpLinkDecoClientDecoSensor(TpLinkDecoClientAppDevice, SensorEntity):
    """Which Deco the client is connected through."""

    entity_description = SensorEntityDescription(
        key="deco",
        translation_key="deco",
        icon="mdi:router-wireless",
    )

    @property
    def unique_id(self) -> str:
        """Return the unique entity ID."""
        return f"{self._client_mac}_deco"

    @property
    def native_value(self) -> str | None:
        """Return the name of the client's Deco."""
        link = self.client_link
        deco = self.deco_for(link.device_id) if link else None
        if deco is None:
            return None
        return deco.custom_nickname or deco.nickname or deco.device_model

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        """Expose the Deco's MAC and the band the client uses."""
        link = self.client_link
        deco = self.deco_for(link.device_id) if link else None
        if link is None or deco is None:
            return {}
        attributes = {"deco_mac": deco.mac}
        if link.band:
            attributes = {"band": link.band, **attributes}
        return attributes
