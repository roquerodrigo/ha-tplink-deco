"""TP-Link Deco integration for Home Assistant."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_SCAN_INTERVAL,
    CONF_TIMEOUT,
    CONF_USERNAME,
    Platform,
)
from homeassistant.loader import async_get_loaded_integration

from .api import TpLinkDecoApiClient, TpLinkDecoAppApiClient
from .app_coordinator import TpLinkDecoAppDataUpdateCoordinator
from .card_registration import TpLinkDecoCardRegistration
from .client_mac_linking import TpLinkDecoClientMacLinking
from .client_name_push import TpLinkDecoClientNamePush
from .const import (
    CONF_APP_EMAIL,
    CONF_APP_PASSWORD,
    DEFAULT_APP_SCAN_INTERVAL_SECONDS,
    DEFAULT_SCAN_INTERVAL_SECONDS,
    DEFAULT_TIMEOUT_SECONDS,
    DOMAIN,
    LOGGER,
)
from .coordinator import TpLinkDecoDataUpdateCoordinator
from .data import TpLinkDecoData
from .device_registry_sync import TpLinkDecoDeviceRegistrySync
from .node_registration import TpLinkDecoNodeRegistration

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.device_registry import AnyDeviceEntry

    from .data import TpLinkDecoConfigEntry

MINOR_VERSION_WITHOUT_LINK_DEVICES_BY_MAC = 2

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.DEVICE_TRACKER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.UPDATE,
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
) -> bool:
    """Set up TP-Link Deco from a config entry."""
    integration = async_get_loaded_integration(hass, entry.domain)

    await TpLinkDecoCardRegistration(hass, str(integration.version)).async_register()

    scan_interval = int(
        entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_SECONDS)
    )
    coordinator = TpLinkDecoDataUpdateCoordinator(
        hass=hass,
        logger=LOGGER,
        name=DOMAIN,
        update_interval=timedelta(seconds=scan_interval),
    )
    entry.runtime_data = TpLinkDecoData(
        client=TpLinkDecoApiClient(
            host=entry.data[CONF_HOST],
            username=entry.data[CONF_USERNAME],
            password=entry.data[CONF_PASSWORD],
            timeout=float(entry.data.get(CONF_TIMEOUT, DEFAULT_TIMEOUT_SECONDS)),
        ),
        integration=integration,
        coordinator=coordinator,
        app_coordinator=_build_app_coordinator(hass, entry),
    )

    await coordinator.async_config_entry_first_refresh()
    app_coordinator = entry.runtime_data.app_coordinator
    if app_coordinator is not None:
        await app_coordinator.async_refresh()
        entry.async_on_unload(TpLinkDecoClientNamePush(hass, entry).register())

    TpLinkDecoNodeRegistration(hass, entry).register(coordinator.data.nodes)
    TpLinkDecoClientMacLinking(hass, entry).prepare()
    device_registry_sync = TpLinkDecoDeviceRegistrySync(hass, entry)
    entry.async_on_unload(
        coordinator.async_add_listener(
            lambda: device_registry_sync.sync(coordinator.data)
        )
    )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    entry.async_create_background_task(
        hass, coordinator.async_refresh(), f"{DOMAIN} performance refresh"
    )

    return True


def _build_app_coordinator(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
) -> TpLinkDecoAppDataUpdateCoordinator | None:
    """Create the app-protocol coordinator when the entry has a TP-Link ID."""
    email = entry.data.get(CONF_APP_EMAIL)
    password = entry.data.get(CONF_APP_PASSWORD)
    if not email or not password:
        return None
    client = TpLinkDecoAppApiClient(
        host=entry.data[CONF_HOST],
        email=email,
        password=password,
        timeout=float(entry.data.get(CONF_TIMEOUT, DEFAULT_TIMEOUT_SECONDS)),
    )
    return TpLinkDecoAppDataUpdateCoordinator(
        hass,
        config_entry=entry,
        client=client,
        update_interval=timedelta(seconds=DEFAULT_APP_SCAN_INTERVAL_SECONDS),
    )


async def async_migrate_entry(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
) -> bool:
    """Drop the data of the options removed from the config flow."""
    if entry.minor_version < MINOR_VERSION_WITHOUT_LINK_DEVICES_BY_MAC:
        hass.config_entries.async_update_entry(
            entry,
            data={
                key: value
                for key, value in entry.data.items()
                if key != "link_devices_by_mac"
            },
            minor_version=MINOR_VERSION_WITHOUT_LINK_DEVICES_BY_MAC,
        )
    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
) -> bool:
    """Handle removal of an entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
) -> None:
    """Clean up the card registration when the last entry is removed."""
    if hass.config_entries.async_entries(DOMAIN):
        return
    integration = async_get_loaded_integration(hass, entry.domain)
    await TpLinkDecoCardRegistration(hass, str(integration.version)).async_remove()


async def async_reload_entry(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
) -> None:
    """Reload config entry."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_remove_config_entry_device(
    hass: HomeAssistant,  # noqa: ARG001 -- HA device-removal contract requires this parameter
    entry: TpLinkDecoConfigEntry,
    device_entry: AnyDeviceEntry,
) -> bool:
    """
    Allow removing a device that is not currently connected.

    Clients the router still reports as online and mesh nodes are refused,
    since the next update would immediately re-create them. Any other device —
    an offline client, including one the router still remembers but that is no
    longer connected — can be removed. A device that reconnects later is simply
    registered again.
    """
    snapshot = entry.runtime_data.coordinator.data
    device_macs = {
        identifier[1]
        for identifier in device_entry.identifiers
        if identifier[0] == DOMAIN
    }
    if snapshot is None or not device_macs:
        return True
    active_macs = {client.mac for client in snapshot.clients if client.online} | {
        node.mac for node in snapshot.nodes
    }
    return device_macs.isdisjoint(active_macs)
