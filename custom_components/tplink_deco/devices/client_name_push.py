"""Delivery to the router of the names the user gives to the clients."""

from typing import TYPE_CHECKING

from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr

from ..const import DOMAIN, LOGGER
from .lookup import macs_of

if TYPE_CHECKING:
    from homeassistant.core import Event, HomeAssistant

    from ..coordinators import TpLinkDecoAppCoordinator
    from ..models import TpLinkDecoConfigEntry


class TpLinkDecoClientNamePush:
    """
    Rename a client on the router when the user renames its device.

    The router keeps one name for each client, which the Deco app shows, and only
    the protocol of the app can change it. Clearing the name of the device sends
    nothing, since the device then takes the one of the router.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        entry: TpLinkDecoConfigEntry,
        app_coordinator: TpLinkDecoAppCoordinator,
    ) -> None:
        """Initialize the delivery for one config entry."""
        self._hass = hass
        self._entry = entry
        self._app_coordinator = app_coordinator

    @callback
    def async_start(self) -> None:
        """Follow the device registry until the entry is unloaded."""
        self._entry.async_on_unload(
            self._hass.bus.async_listen(
                dr.EVENT_DEVICE_REGISTRY_UPDATED, self._async_handle
            )
        )

    @callback
    def _async_handle(self, event: Event[dr.EventDeviceRegistryUpdatedData]) -> None:
        """Send the name when a client of this entry got a new one."""
        data = event.data
        if data["action"] != "update" or "name_by_user" not in data["changes"]:
            return
        device = dr.async_get(self._hass).async_get(data["device_id"])
        if device is None or device.config_entry_id != self._entry.entry_id:
            return
        name = device.name_by_user
        snapshot = self._entry.runtime_data.coordinator.data
        for mac in macs_of(device) - snapshot.nodes.keys():
            client = snapshot.clients.get(mac)
            if name and client is not None and client.name != name:
                self._entry.async_create_task(
                    self._hass,
                    self._async_push(mac, name),
                    name=f"{DOMAIN} name of a client",
                )

    async def _async_push(self, mac: str, name: str) -> None:
        """Rename the client, or log why the router did not."""
        try:
            await self._app_coordinator.async_execute(
                lambda app: app.clients.set_client_name(mac, name)
            )
        except HomeAssistantError as exception:
            LOGGER.warning("Failed to rename a client on the router: %s", exception)
