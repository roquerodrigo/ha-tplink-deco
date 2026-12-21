"""Select for the Deco node a client should connect through."""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoClientAppDevice

if TYPE_CHECKING:
    from tplink_deco_api import Device

_AUTO = "auto"


class TpLinkDecoClientPreferredDecoSelect(TpLinkDecoClientAppDevice, SelectEntity):
    """Pins a client to one Deco, or lets the mesh choose (``auto``)."""

    entity_description = SelectEntityDescription(
        key="preferred_deco",
        translation_key="preferred_deco",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:access-point-check",
    )

    @property
    def unique_id(self) -> str:
        """Return the unique entity ID."""
        return f"{self._client_mac}_preferred_deco"

    @property
    def options(self) -> list[str]:
        """Return ``auto`` followed by every Deco's name."""
        return [_AUTO, *self._labels().values()]

    @property
    def current_option(self) -> str | None:
        """Return the pinned Deco, ``auto``, or ``None`` before the first read."""
        link = self.client_link
        if link is None:
            return None
        if link.preferred_device_id is None:
            return _AUTO
        return self._labels().get(link.preferred_device_id)

    async def async_select_option(self, option: str) -> None:
        """Pin the client to the chosen Deco, or let the mesh choose."""
        device_id = next(
            (key for key, label in self._labels().items() if label == option), None
        )
        mac = self._client_mac
        await self.async_execute(
            lambda app: app.clients.set_preferred_deco(mac, device_id)
        )

    def _labels(self) -> dict[str, str]:
        """Map each Deco's ``device_id`` to a unique, readable name."""
        names = {device.device_id: _name(device) for device in self.app_devices}
        repeated = {
            name for name, count in Counter(names.values()).items() if count > 1
        }
        return {
            device.device_id: (
                f"{names[device.device_id]} ({device.mac})"
                if names[device.device_id] in repeated
                else names[device.device_id]
            )
            for device in self.app_devices
        }


def _name(device: Device) -> str:
    return device.custom_nickname or device.nickname or device.device_model
