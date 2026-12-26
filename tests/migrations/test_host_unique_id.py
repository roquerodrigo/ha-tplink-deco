import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

from custom_components.tplink_deco.const import DOMAIN

from ..conftest import USER_INPUT
from ..router import HOST, OTHER_HOST


@pytest.fixture
def stored_entry(hass):
    def _stored_entry(host: str, unique_id: str) -> MockConfigEntry:
        entry = MockConfigEntry(
            domain=DOMAIN,
            title=host,
            data={**USER_INPUT, "host": host},
            unique_id=unique_id,
            version=1,
            minor_version=2,
        )
        entry.add_to_hass(hass)
        return entry

    return _stored_entry


async def _start(hass) -> None:
    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done(wait_background_tasks=True)
    for entry in hass.config_entries.async_entries(DOMAIN):
        assert entry.state is ConfigEntryState.LOADED
        assert (entry.version, entry.minor_version) == (1, 3)


async def test_the_unique_id_of_an_earlier_address_is_replaced(hass, stored_entry):
    entry = stored_entry(OTHER_HOST, HOST)
    await _start(hass)
    assert entry.unique_id == OTHER_HOST
    assert entry.data == {**USER_INPUT, "host": OTHER_HOST}


async def test_two_routers_that_exchanged_addresses(hass, stored_entry, caplog):
    entries = [stored_entry(HOST, OTHER_HOST), stored_entry(OTHER_HOST, HOST)]
    await _start(hass)
    assert [entry.unique_id for entry in entries] == [HOST, OTHER_HOST]
    assert not [
        record
        for record in caplog.records
        if record.name == "homeassistant.config_entries"
        and record.levelname in ("WARNING", "ERROR")
    ]


@pytest.mark.parametrize("is_reversed", [False, True])
async def test_a_router_that_was_added_twice(hass, stored_entry, is_reversed):
    """Both entries keep working, and the earlier address is free again."""
    unique_ids = ["192.0.2.99", HOST]
    if is_reversed:
        unique_ids.reverse()
    entries = {unique_id: stored_entry(HOST, unique_id) for unique_id in unique_ids}
    await _start(hass)
    assert entries["192.0.2.99"].unique_id is None
    assert entries[HOST].unique_id == HOST
