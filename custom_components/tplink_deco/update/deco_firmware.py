"""Firmware update of a node."""

from typing import TYPE_CHECKING

from homeassistant.components.update import (
    UpdateDeviceClass,
    UpdateEntity,
    UpdateEntityFeature,
)

from ..entities import TpLinkDecoDecoAppEntity

if TYPE_CHECKING:
    from tplink_deco_api import FirmwareUpdate


class TpLinkDecoDecoFirmwareUpdate(TpLinkDecoDecoAppEntity, UpdateEntity):
    """
    Firmware the router has for the model of one node.

    The router installs it on the whole mesh, as in the app: from any node, every
    one with a pending firmware is upgraded and restarts.
    """

    _attr_translation_key = "firmware"
    _attr_device_class = UpdateDeviceClass.FIRMWARE
    _attr_supported_features = UpdateEntityFeature.INSTALL

    @property
    def unique_id(self) -> str:
        """Return a stable unique id for this entity."""
        return f"{self._mac}_firmware"

    @property
    def installed_version(self) -> str | None:
        """Return the firmware the node runs."""
        return self.app_node.software_ver if self.app_node else None

    @property
    def latest_version(self) -> str | None:
        """Return the pending firmware, or the installed one when there is none."""
        return self.pending.version if self.pending else self.installed_version

    @property
    def release_summary(self) -> str | None:
        """Return the notes of the pending firmware."""
        return self.pending.release_note or None if self.pending else None

    @property
    def pending(self) -> FirmwareUpdate | None:
        """Return the firmware that is waiting to be installed on the node."""
        node = self.app_node
        if node is None:
            return None
        return next(
            (
                update
                for update in self._app_coordinator.data.firmware_updates or ()
                if update.need_to_upgrade
                and update.device_model == node.device_model
                and (not update.device_ids or node.device_id in update.device_ids)
            ),
            None,
        )

    async def async_install(
        self,
        version: str | None,  # noqa: ARG002 -- the router only has its latest one
        backup: bool,  # noqa: ARG002, FBT001 -- part of the signature Home Assistant calls
        **_kwargs: object,
    ) -> None:
        """Install the pending firmware on the mesh."""
        await self._app_coordinator.async_execute(
            lambda app: app.firmware.start_firmware_upgrade()
        )
