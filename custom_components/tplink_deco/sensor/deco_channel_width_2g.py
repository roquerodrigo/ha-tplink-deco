"""Sensor for the 2.4 GHz channel width of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.const import EntityCategory, UnitOfFrequency

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot

_BAND = "band2_4"


class TpLinkDecoDecoChannelWidth2gSensor(TpLinkDecoAppDevice, SensorEntity):
    """The 2.4 GHz channel width in use."""

    entity_description = SensorEntityDescription(
        key="channel_width_2g",
        translation_key="channel_width_2g",
        entity_category=EntityCategory.DIAGNOSTIC,
        native_unit_of_measurement=UnitOfFrequency.MEGAHERTZ,
        icon="mdi:arrow-expand-horizontal",
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router reported this band."""
        return bool(snapshot.channel_widths and _BAND in snapshot.channel_widths)

    @property
    def native_value(self) -> int | None:
        """Return the 2.4 GHz channel width."""
        widths = self.app_data.channel_widths if self.app_data else None
        band = widths.get(_BAND) if widths else None
        return band.bandwidth if band else None
