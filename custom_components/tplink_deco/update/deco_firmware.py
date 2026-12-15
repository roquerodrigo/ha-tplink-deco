"""Firmware update for the TP-Link Deco mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.update import (
    UpdateDeviceClass,
    UpdateEntity,
    UpdateEntityDescription,
    UpdateEntityFeature,
)

from custom_components.tplink_deco.device import TpLinkDecoAppDevice

if TYPE_CHECKING:
    from tplink_deco_api import Device, FirmwareUpdate

    from custom_components.tplink_deco.api import (
        TpLinkDecoAppSnapshot,
        TpLinkDecoSnapshot,
    )


class TpLinkDecoDecoFirmwareUpdate(TpLinkDecoAppDevice, UpdateEntity):
    """
    Offers the main Deco's pending firmware and installs it on the mesh.

    Installing upgrades every unit that needs it, as the app does; the units
    reboot while it runs.
    """

    entity_description = UpdateEntityDescription(
        key="firmware",
        translation_key="firmware",
        device_class=UpdateDeviceClass.FIRMWARE,
    )
    _attr_supported_features = UpdateEntityFeature.INSTALL

    @staticmethod
    def is_supported(snapshot: TpLinkDecoAppSnapshot) -> bool:
        """Return whether the router reported its firmware list."""
        return snapshot.firmware_updates is not None

    @property
    def installed_version(self) -> str | None:
        """Return the firmware the main Deco runs."""
        node = self._node()
        return node.software_ver if node else None

    @property
    def latest_version(self) -> str | None:
        """Return the pending firmware, or the installed one when up to date."""
        pending = self._pending()
        return pending.version if pending else self.installed_version

    @property
    def release_summary(self) -> str | None:
        """Return the pending firmware's release notes."""
        pending = self._pending()
        return pending.release_note or None if pending else None

    async def async_install(
        self,
        version: str | None,  # noqa: ARG002 -- the router only installs its latest firmware
        backup: bool,  # noqa: ARG002, FBT001 -- HA update contract; the router keeps no backup
        **_kwargs: object,
    ) -> None:
        """Download and install the pending firmware."""
        await self.coordinator.async_execute(
            lambda app: app.firmware.start_firmware_upgrade()
        )

    def _node(self) -> Device | None:
        snapshot: TpLinkDecoSnapshot | None = (
            self.coordinator.config_entry.runtime_data.coordinator.data
        )
        nodes = snapshot.nodes if snapshot else []
        return next((node for node in nodes if node.mac == self._node_mac), None)

    def _pending(self) -> FirmwareUpdate | None:
        node = self._node()
        updates = self.app_data.firmware_updates if self.app_data else None
        if node is None or not updates:
            return None
        return next(
            (
                update
                for update in updates
                if update.device_model == node.device_model and update.need_to_upgrade
            ),
            None,
        )
