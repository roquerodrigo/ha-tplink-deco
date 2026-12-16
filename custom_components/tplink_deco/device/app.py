"""Base device for entities backed by the Deco app protocol (TMP)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from custom_components.tplink_deco.app_coordinator import (
    TpLinkDecoAppDataUpdateCoordinator,
)
from custom_components.tplink_deco.const import ATTRIBUTION, DOMAIN

if TYPE_CHECKING:
    from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot


class TpLinkDecoAppDevice(CoordinatorEntity[TpLinkDecoAppDataUpdateCoordinator]):
    """
    Mesh-wide setting the Deco app manages, shown on the main Deco's device.

    The settings apply to the whole mesh, so they live on the node the router
    reports as master; the web-API coordinator registers that device.
    """

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: TpLinkDecoAppDataUpdateCoordinator,
        node_mac: str,
    ) -> None:
        """Initialize the entity for the main Deco identified by ``node_mac``."""
        super().__init__(coordinator)
        self._node_mac = node_mac

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:  # noqa: ARG004 -- overridden per entity
        """Return whether the router offers the entity's setting."""
        return True

    @property
    def unique_id(self) -> str:
        """Return the unique entity ID, derived from the main Deco and the key."""
        return f"{self._node_mac}_{self.entity_description.key}"

    @property
    def device_info(self) -> DeviceInfo:
        """Attach the entity to the main Deco's device."""
        return DeviceInfo(identifiers={(DOMAIN, self._node_mac)})

    @property
    def available(self) -> bool:
        """Return whether the app settings have been read."""
        return super().available and self.coordinator.data is not None

    @property
    def app_data(self) -> TpLinkDecoAppSnapshot | None:
        """Return the latest app snapshot, or ``None`` before the first poll."""
        return self.coordinator.data
