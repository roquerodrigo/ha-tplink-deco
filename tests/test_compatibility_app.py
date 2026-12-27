"""
Contract with the installations that have a TP-Link ID.

As in ``test_compatibility.py``, nothing here can change without a migration.
"""

from homeassistant.helpers import entity_registry as er

from .router import MASTER_MAC, PHONE_MAC, SATELLITE_MAC

CLIENT = {
    "select": {"preferred_deco"},
    "sensor": {"deco", "signal"},
    "switch": {"client_mesh"},
}
NODE = {"button": {"reboot", "wps"}, "sensor": {"node_clients"}, "update": {"firmware"}}
MESH = {
    "button": {"network_scan", "optimize_channels"},
    "select": {"coverage_type", "qos_mode"},
    "sensor": {
        "channel_2g",
        "channel_5g",
        "channel_quality",
        "channel_width_2g",
        "channel_width_5g",
    },
    "switch": {
        "antivirus",
        "auto_update",
        "beamforming",
        "client_isolation",
        "eco_mode",
        "intrusion_prevention",
        "iot_band_2g",
        "iot_band_5g",
        "iot_network",
        "iot_protection",
        "led",
        "led_night_mode",
        "ofdma",
        "reboot_schedule",
        "sip_alg",
        "smart_dhcp",
        "upnp",
        "web_protection",
        "wifi_schedule",
    },
}


def _unique_ids(mac, *groups) -> set[tuple[str, str]]:
    return {
        (domain, f"{mac}_{key}")
        for group in groups
        for domain, keys in group.items()
        for key in keys
    }


async def test_the_unique_ids_of_the_entities(hass, config_entry, set_up_app):
    def _stored() -> set[tuple[str, str]]:
        return {
            (entity.domain, entity.unique_id)
            for entity in er.async_entries_for_config_entry(
                er.async_get(hass), config_entry.entry_id
            )
        }

    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    without_the_app = _stored()
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    await set_up_app()
    assert _stored() - without_the_app == (
        _unique_ids(MASTER_MAC, NODE, MESH)
        | _unique_ids(SATELLITE_MAC, NODE)
        | _unique_ids(PHONE_MAC, CLIENT)
    )
