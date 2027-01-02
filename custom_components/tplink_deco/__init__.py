"""TP-Link Deco integration for Home Assistant."""

from datetime import timedelta
from typing import TYPE_CHECKING, cast

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import callback
from homeassistant.loader import async_get_loaded_integration

from .api import TpLinkDecoApiClient
from .card import TpLinkDecoCardRegistration
from .const import DEFAULT_SCAN_INTERVAL_SECONDS, DEFAULT_TIMEOUT_SECONDS, DOMAIN
from .coordinators import TpLinkDecoSnapshotCoordinator, build_app_coordinator
from .devices import (
    TpLinkDecoClientMacLinking,
    TpLinkDecoClientNamePush,
    TpLinkDecoDeviceRegistrySync,
    macs_of,
    register_node,
)
from .migrations import migrate_host_unique_id, remove_link_devices_option
from .models import TpLinkDecoData

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.device_registry import AnyDeviceEntry

    from .models import TpLinkDecoConfigData, TpLinkDecoConfigEntry

PLATFORMS: tuple[Platform, ...] = (
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.DEVICE_TRACKER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.UPDATE,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
) -> bool:
    """Set up a mesh from a config entry."""
    integration = async_get_loaded_integration(hass, entry.domain)
    await TpLinkDecoCardRegistration(hass).async_register(str(integration.version))

    config = cast("TpLinkDecoConfigData", entry.data)
    client = TpLinkDecoApiClient(
        hass=hass,
        host=config["host"],
        username=config["username"],
        password=config["password"],
        timeout=float(config.get("timeout", DEFAULT_TIMEOUT_SECONDS)),
    )
    entry.async_on_unload(client.async_close)
    coordinator = TpLinkDecoSnapshotCoordinator(
        hass=hass,
        config_entry=entry,
        client=client,
        scan_interval=timedelta(
            seconds=int(config.get("scan_interval", DEFAULT_SCAN_INTERVAL_SECONDS)),
        ),
    )
    await coordinator.async_config_entry_first_refresh()
    app_coordinator = build_app_coordinator(hass, entry)
    entry.runtime_data = TpLinkDecoData(
        coordinator=coordinator, app_coordinator=app_coordinator
    )

    for node in coordinator.data.nodes.values():
        register_node(hass, entry, node)
    TpLinkDecoClientMacLinking(hass, entry).prepare()
    registry_sync = TpLinkDecoDeviceRegistrySync(hass, entry)

    @callback
    def _async_sync_devices() -> None:
        registry_sync.sync(coordinator.data)

    # Before the platforms, whose entities need the device of a new node.
    entry.async_on_unload(coordinator.async_add_listener(_async_sync_devices))
    if app_coordinator is not None:
        TpLinkDecoClientNamePush(hass, entry, app_coordinator).async_start()

    async def _async_refresh_the_rest() -> None:
        # One after the other, or the sample would include the load of the second.
        await coordinator.async_refresh()
        if app_coordinator is not None:
            await app_coordinator.async_refresh()

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_create_background_task(
        hass,
        _async_refresh_the_rest(),
        name=f"{DOMAIN} first performance sample and app settings",
    )
    return True


async def async_migrate_entry(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
) -> bool:
    """Bring an entry of an earlier version to the current one."""
    if entry.minor_version == 1:
        remove_link_devices_option(hass, entry)
    if entry.minor_version == 2:  # noqa: PLR2004 -- the version each migration starts from
        migrate_host_unique_id(hass, entry)
    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(
    hass: HomeAssistant,
    entry: TpLinkDecoConfigEntry,  # noqa: ARG001 -- part of the signature Home Assistant calls
) -> None:
    """Take the card out of the dashboards when the last entry is removed."""
    if hass.config_entries.async_entries(DOMAIN):
        return
    await TpLinkDecoCardRegistration(hass).async_remove()


async def async_remove_config_entry_device(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: TpLinkDecoConfigEntry,
    device_entry: AnyDeviceEntry,
) -> bool:
    """
    Allow deleting the device of a client that is offline or of a node that left.

    One the router still reports as active is refused, since the next poll would
    bring its device back. While the entry is not loaded, nothing tells which are.
    """
    if entry.state is not ConfigEntryState.LOADED:
        return True
    snapshot = entry.runtime_data.coordinator.data
    return not any(
        mac in snapshot.nodes
        or ((client := snapshot.clients.get(mac)) is not None and client.is_online)
        for mac in macs_of(device_entry)
    )
