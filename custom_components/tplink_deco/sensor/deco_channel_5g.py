"""Sensor for the 5 GHz channel of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot

_BAND = "band5"


class TpLinkDecoDecoChannel5gSensor(TpLinkDecoAppDevice, SensorEntity):
    """The 5 GHz channel in use."""

    entity_description = SensorEntityDescription(
        key="channel_5g",
        translation_key="channel_5g",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:wifi",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router reported this band."""
        return bool(snapshot.channel_widths and _BAND in snapshot.channel_widths)

    @property
    def native_value(self) -> int | None:
        """Return the 5 GHz channel."""
        widths = self.app_data.channel_widths if self.app_data else None
        band = widths.get(_BAND) if widths else None
        return band.channel if band else None
