"""Sensor for the verdict of the Deco app's network-quality scan."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoChannelQualitySensor(TpLinkDecoAppDevice, SensorEntity):
    """Whether the Wi-Fi channels are optimal or could be improved."""

    entity_description = SensorEntityDescription(
        key="channel_quality",
        translation_key="channel_quality",
        device_class=SensorDeviceClass.ENUM,
        icon="mdi:wifi-check",
        options=[
            "optimal",
            "optimizable",
            "optimizing",
            "checking",
            "waiting",
            "abort",
            "unknown",
        ],
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router offers the network-quality scan."""
        return snapshot.network_quality is not None

    @property
    def native_value(self) -> str | None:
        """Return the last scan's verdict on the channels."""
        quality = self.app_data.network_quality if self.app_data else None
        return quality.channel_quality if quality else None

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        """Expose whether a scan is running."""
        quality = self.app_data.network_quality if self.app_data else None
        return {"scan_state": quality.state} if quality else {}
