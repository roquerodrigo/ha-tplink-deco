"""Sensor for the Wi-Fi signal a Deco receives from a client."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import SIGNAL_STRENGTH_DECIBELS_MILLIWATT, EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoClientAppDevice


class TpLinkDecoClientSignalSensor(TpLinkDecoClientAppDevice, SensorEntity):
    """Signal strength of a Wi-Fi client at its Deco; unknown for wired ones."""

    entity_description = SensorEntityDescription(
        key="signal",
        translation_key="signal",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    )

    @property
    def unique_id(self) -> str:
        """Return the unique entity ID."""
        return f"{self._client_mac}_signal"

    @property
    def native_value(self) -> int | None:
        """Return the signal in dBm."""
        link = self.client_link
        return link.signal_strength if link else None
