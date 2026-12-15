"""Select for the antenna coverage of a TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from tplink_deco_api import CoverageType

    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoDecoCoverageTypeSelect(TpLinkDecoAppDevice, SelectEntity):
    """Points the antennas: automatic, along a floor or across floors."""

    entity_description = SelectEntityDescription(
        key="coverage_type",
        translation_key="coverage_type",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:antenna",
        options=["auto", "horizontal", "vertical"],
    )

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has steerable antennas."""
        return snapshot.coverage_type is not None

    @property
    def current_option(self) -> str | None:
        """Return the coverage in use."""
        return self.app_data.coverage_type if self.app_data else None

    async def async_select_option(self, option: str) -> None:
        """Switch to the chosen coverage."""
        coverage = cast("CoverageType", option)
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_coverage_type(coverage)
        )
