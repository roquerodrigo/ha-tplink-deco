"""Antenna coverage select of the mesh."""

from typing import TYPE_CHECKING, cast

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory

from ..entities import TpLinkDecoSettingEntity

if TYPE_CHECKING:
    from tplink_deco_api import CoverageType

    from ..models import TpLinkDecoAppSnapshot

COVERAGES = ["auto", "horizontal", "vertical"]


class TpLinkDecoDecoCoverageTypeSelect(TpLinkDecoSettingEntity, SelectEntity):
    """Where the antennas point: anywhere, along a floor or across floors."""

    _attr_translation_key = "coverage_type"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:antenna"
    _attr_options = COVERAGES

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_coverage_type"

    @staticmethod
    def is_offered(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the model has the setting."""
        return snapshot.coverage_type is not None

    @property
    def current_option(self) -> str | None:
        """Return the option in use, or ``None`` for one that is not listed."""
        coverage = self.coordinator.data.coverage_type
        return coverage if coverage in COVERAGES else None

    async def async_select_option(self, option: str) -> None:
        """Change to an option."""
        coverage = cast("CoverageType", option)
        await self.coordinator.async_execute(
            lambda app: app.wireless.set_coverage_type(coverage)
        )
