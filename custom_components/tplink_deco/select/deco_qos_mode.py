"""Select for the QoS mode of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from tplink_deco_api import QosMode

    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot

_MODES = [
    "fair",
    "game",
    "media",
    "surf",
    "chat",
    "streaming_media",
    "online_conference",
    "social",
]


class TpLinkDecoDecoQosModeSelect(TpLinkDecoAppDevice, SelectEntity):
    """
    Chooses which kind of traffic QoS favours.

    The ``custom`` mode is left out: it needs per-category priorities, which
    the app sets on a screen of its own.
    """

    entity_description = SelectEntityDescription(
        key="qos_mode",
        translation_key="qos_mode",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:speedometer",
        options=_MODES,
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router reported its QoS settings."""
        return snapshot.qos is not None

    @property
    def current_option(self) -> str | None:
        """Return the QoS mode in use."""
        qos = self.app_data.qos if self.app_data else None
        return qos.mode if qos else None

    async def async_select_option(self, option: str) -> None:
        """Switch to the chosen QoS mode."""
        mode = cast("QosMode", option)
        await self.coordinator.async_execute(lambda app: app.qos.set_qos(mode=mode))
