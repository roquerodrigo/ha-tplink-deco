"""Firmware update for one TP-Link Deco node."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.update import (
    UpdateDeviceClass,
    UpdateEntity,
    UpdateEntityDescription,
    UpdateEntityFeature,
)

from custom_components.tplink_deco.device import TpLinkDecoDecoAppDevice

if TYPE_CHECKING:
    from tplink_deco_api import FirmwareUpdate


class TpLinkDecoDecoFirmwareUpdate(TpLinkDecoDecoAppDevice, UpdateEntity):
    """
    Offers the firmware pending for this Deco's model.

    The router installs firmware on the whole mesh at once, as the app does:
    installing from any Deco upgrades every unit with a pending firmware,
    and those units reboot while it runs.
    """

    entity_description = UpdateEntityDescription(
        key="firmware",
        translation_key="firmware",
        device_class=UpdateDeviceClass.FIRMWARE,
    )
    _attr_supported_features = UpdateEntityFeature.INSTALL

    @property
    def unique_id(self) -> str:
        """Return the unique entity ID."""
        return f"{self._node_mac}_firmware"

    @property
    def installed_version(self) -> str | None:
        """Return the firmware this Deco runs."""
        node = self.app_node or self.node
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
        return (pending.release_note or None) if pending else None

    async def async_install(
        self,
        version: str | None,  # noqa: ARG002 -- the router only installs its latest firmware
        backup: bool,  # noqa: ARG002, FBT001 -- HA update contract; the router keeps no backup
        **_kwargs: object,
    ) -> None:
        """Download and install the pending firmware on the mesh."""
        await self.async_execute(lambda app: app.firmware.start_firmware_upgrade())

    def _pending(self) -> FirmwareUpdate | None:
        node = self.app_node
        updates = self.app_data.firmware_updates if self.app_data else None
        if node is None or not updates:
            return None
        return next(
            (
                update
                for update in updates
                if update.need_to_upgrade
                and update.device_model == node.device_model
                and (not update.device_ids or node.device_id in update.device_ids)
            ),
            None,
        )
