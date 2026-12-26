"""The entities of a client or a node that leaves and comes back."""

import dataclasses

import pytest
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.tplink_deco import async_remove_config_entry_device
from custom_components.tplink_deco.const import DOMAIN
from custom_components.tplink_deco.devices import find_device

from ..factories import make_client, make_node, make_performance
from ..router import MASTER_MAC, PHONE_MAC, SATELLITE_MAC, TABLET_MAC

CLIENT_KEYS = {
    "connected",
    "connection_type",
    "download",
    "interface",
    "ip",
    "mac",
    "tracker",
    "upload",
}
NODE_KEYS = {"internet", "ip", "mac"}
MASTER_KEYS = {
    "clients_online",
    "cpu_usage",
    "mem_usage",
    "total_download",
    "total_upload",
}


@pytest.fixture
def keys(hass, loaded_entry):
    """Return which entities of a device are registered and which have a state."""

    def _keys(mac) -> tuple[set[str], set[str]]:
        entities = [
            entity
            for entity in er.async_entries_for_config_entry(
                er.async_get(hass), loaded_entry.entry_id
            )
            if entity.unique_id.startswith(mac)
        ]
        return (
            {entity.unique_id.removeprefix(f"{mac}_") for entity in entities},
            {
                entity.unique_id.removeprefix(f"{mac}_")
                for entity in entities
                if hass.states.get(entity.entity_id)
            },
        )

    return _keys


async def _set_linked(hass, entry, linked) -> None:
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, "link_clients_by_mac": linked}
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


async def _delete_device(hass, entry, mac) -> None:
    device = find_device(hass, entry.entry_id, mac)
    assert await async_remove_config_entry_device(hass, entry, device)
    dr.async_get(hass).async_remove_device(device.id)
    await hass.async_block_till_done()


async def test_a_client_that_only_went_offline_keeps_its_entities(
    router, poll, keys, caplog
):
    phone = router.clients[0]
    router.clients[0] = dataclasses.replace(phone, online=False)
    await poll()
    router.clients[0] = phone
    await poll()
    assert keys(PHONE_MAC) == (CLIENT_KEYS, CLIENT_KEYS - {"tracker"})
    assert "does not generate unique IDs" not in caplog.text


async def test_what_connects_for_the_first_time(router, poll, keys):
    router.clients.append(make_client(mac=TABLET_MAC, name="Tablet"))
    router.nodes.append(
        make_node(mac="02:00:00:00:00:C0", role="slave", bssid_2g="", bssid_5g="")
    )
    await poll()
    assert keys(TABLET_MAC)[0] == CLIENT_KEYS
    assert keys("02:00:00:00:00:C0")[0] == NODE_KEYS


async def test_an_entity_that_was_refused_is_not_tried_again(
    hass, router, loaded_entry, poll, keys, caplog
):
    """The device registry never nests a device registered in the same run."""
    dr.async_get(hass).async_get_or_create(
        config_entry_id=loaded_entry.entry_id, identifiers={(DOMAIN, TABLET_MAC)}
    )
    router.clients.append(make_client(mac=TABLET_MAC, name="Tablet"))
    for cpu in (0.1, 0.2, 0.3):
        router.performance = make_performance(cpu=cpu)
        await poll()
    assert keys(TABLET_MAC) == (set(), set())
    refusals = [
        message
        for message in caplog.messages
        if "Not adding entity, error adding device" in message
    ]
    assert len(refusals) == len(CLIENT_KEYS)


async def test_only_the_master_has_the_figures_of_the_network(keys):
    assert keys(MASTER_MAC)[0] == NODE_KEYS | MASTER_KEYS
    assert keys(SATELLITE_MAC)[0] == NODE_KEYS
