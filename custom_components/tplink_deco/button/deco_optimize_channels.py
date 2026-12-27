"""Channel optimization button of the mesh."""

from typing import TYPE_CHECKING

from homeassistant.components.button import ButtonEntity

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from ..models import TpLinkDecoAppSnapshot


class TpLinkDecoDecoOptimizeChannelsButton(TpLinkDecoSettingEntity, ButtonEntity):
    """Move of the mesh to the channels the last scan recommends."""

    _attr_translation_key = "optimize_channels"
    _attr_icon = "mdi:auto-fix"

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_optimize_channels"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.network_quality is not None

    async def async_press(self) -> None:
        """Start it."""
        await self.coordinator.async_execute(
            lambda app: app.optimization.optimize_channels()
        )
