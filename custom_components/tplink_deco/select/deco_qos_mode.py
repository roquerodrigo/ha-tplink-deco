"""QoS mode select of the mesh."""

from typing import TYPE_CHECKING, cast

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from tplink_deco_api import QosMode

    from ..models import TpLinkDecoAppSnapshot

MODES = [
    "fair",
    "game",
    "media",
    "surf",
    "chat",
    "streaming_media",
    "online_conference",
    "social",
]


class TpLinkDecoDecoQosModeSelect(TpLinkDecoSettingEntity, SelectEntity):
    """
    Kind of traffic the router favours.

    The ``custom`` mode is left out, since it needs a priority for each category.
    """

    _attr_translation_key = "qos_mode"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:speedometer"
    _attr_options = MODES

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_qos_mode"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.qos is not None

    @property
    def current_option(self) -> str | None:
        """Return the option in use, or ``None`` for one that is not listed."""
        qos = self.coordinator.data.qos
        return qos.mode if qos and qos.mode in MODES else None

    async def async_select_option(self, option: str) -> None:
        """Change to an option."""
        mode = cast("QosMode", option)
        await self.coordinator.async_execute(lambda app: app.qos.set_qos(mode=mode))
