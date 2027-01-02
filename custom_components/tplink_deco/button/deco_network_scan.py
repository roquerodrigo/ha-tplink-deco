"""Network scan button of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.button import ButtonEntity

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoNetworkScanButton(TpLinkDecoSettingEntity, ButtonEntity):
    """Scan of the channels around the mesh, looking for interference."""

    _attr_translation_key = "network_scan"
    _attr_icon = "mdi:radar"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_network_scan"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.network_quality is not None

    async def async_press(self) -> None:
        """Start it."""
        await self.coordinator.async_execute(
            lambda app: app.optimization.start_quality_scan()
        )
