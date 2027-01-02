"""Channel quality sensor of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot

OPTIONS = [
    "optimal",
    "optimizable",
    "optimizing",
    "checking",
    "waiting",
    "abort",
]


class TpLinkDecoDecoChannelQualitySensor(TpLinkDecoSettingEntity, SensorEntity):
    """Verdict of the last scan on the channels the mesh uses."""

    _attr_translation_key = "channel_quality"
    _attr_icon = "mdi:wifi-check"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = OPTIONS

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_channel_quality"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.network_quality is not None

    @property
    def native_value(self) -> str | None:
        """Return the verdict, or ``None`` for an unknown one."""
        quality = self.coordinator.data.network_quality
        verdict = quality.channel_quality if quality else None
        return verdict if verdict in OPTIONS else None

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        """Return whether a scan is running."""
        quality = self.coordinator.data.network_quality
        return {"scan_state": quality.state} if quality else {}
