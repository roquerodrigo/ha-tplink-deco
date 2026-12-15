"""Sends the names given to client devices in Home Assistant to the router."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.core import Event, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr

from .const import DOMAIN, LOGGER

if TYPE_CHECKING:
    from homeassistant.core import CALLBACK_TYPE, HomeAssistant

    from .api import TpLinkDecoSnapshot
    from .data import TpLinkDecoConfigEntry


class TpLinkDecoClientNamePush:
    """
    Rename a client on the router when the user renames its device.

    The router keeps one name per client, which the Deco app and the web
    page show; renaming the client's device in Home Assistant sets it, so
    both places agree. Only a name the user types is sent: clearing it, a
    name the router already has, a Deco node and devices of other entries
    are left alone. It needs the TP-Link ID, since only the app protocol can
    rename a client.
    """

    def __init__(self, hass: HomeAssistant, entry: TpLinkDecoConfigEntry) -> None:
        """Initialize the push for one config entry."""
        self._hass = hass
        self._entry = entry

    def register(self) -> CALLBACK_TYPE:
        """Start listening for device renames; return the function that stops it."""
        return self._hass.bus.async_listen(
            dr.EVENT_DEVICE_REGISTRY_UPDATED,
            self._handle,
        )

    @callback
    def _handle(self, event: Event[dr.EventDeviceRegistryUpdatedData]) -> None:
        data = event.data
        if data["action"] != "update" or "name_by_user" not in data["changes"]:
            return
        app_coordinator = self._entry.runtime_data.app_coordinator
        if app_coordinator is None:
            return
        device = dr.async_get(self._hass).async_get(data["device_id"])
        if device is None or device.config_entry_id != self._entry.entry_id:
            return
        name = device.name_by_user
        mac = self._client_mac(device)
        if not name or mac is None:
            return
        self._hass.async_create_task(self._push(mac, name), eager_start=True)

    def _client_mac(self, device: dr.AnyDeviceEntry) -> str | None:
        """Return the client MAC behind ``device``, unless its name is current."""
        snapshot: TpLinkDecoSnapshot | None = self._entry.runtime_data.coordinator.data
        if snapshot is None:
            return None
        macs = {value for domain, value in device.identifiers if domain == DOMAIN}
        client = next((c for c in snapshot.clients if c.mac in macs), None)
        if client is None or any(node.mac == client.mac for node in snapshot.nodes):
            return None
        if device.name_by_user == client.name:
            return None
        return client.mac

    async def _push(self, mac: str, name: str) -> None:
        app_coordinator = self._entry.runtime_data.app_coordinator
        if app_coordinator is None:
            return
        LOGGER.debug("Renaming client %s on the router", mac)
        try:
            await app_coordinator.async_execute(
                lambda app: app.clients.set_client_name(mac, name)
            )
        except HomeAssistantError as exception:
            LOGGER.warning(
                "Failed to rename client %s on the router: %s", mac, exception
            )
