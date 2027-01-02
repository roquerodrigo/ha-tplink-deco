"""Common fixtures for the TP-Link Deco tests."""

from typing import TYPE_CHECKING

import pytest
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

from custom_components.tplink_deco.const import DOMAIN

from .app_router import APP_LOGIN, FakeAppRouter
from .router import HOST, PASSWORD, USERNAME, FakeRouter

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Generator

USER_INPUT = {
    "host": HOST,
    "username": USERNAME,
    "password": PASSWORD,
    "scan_interval": 20,
    "timeout": 30,
    "link_clients_by_mac": False,
}


@pytest.fixture(autouse=True)
def fail_on_deprecated_usage(caplog) -> Generator:
    yield
    assert not [
        record.getMessage()
        for phase in ("setup", "call")
        for record in caplog.get_records(phase)
        if record.name == "homeassistant.helpers.frame"
    ]


@pytest.fixture(autouse=True)
def router() -> Generator[FakeRouter]:
    """Stand in for the network, so that no test reaches a real router."""
    router = FakeRouter()
    with router.on_the_network():
        yield router
        router.may_answer.set()


@pytest.fixture(autouse=True)
def app_router() -> Generator[FakeAppRouter]:
    """Stand in for the protocol of the app, which is another connection."""
    app_router = FakeAppRouter()
    with app_router.on_the_network():
        yield app_router


@pytest.fixture
def config_entry(hass) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=HOST,
        data=USER_INPUT,
        unique_id=HOST,
        version=1,
        minor_version=3,
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
async def loaded_entry(hass, config_entry) -> MockConfigEntry:
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return config_entry


@pytest.fixture
def set_up_app(hass, config_entry) -> Callable[[], Awaitable[None]]:
    async def _set_up_app() -> None:
        hass.config_entries.async_update_entry(
            config_entry, data={**USER_INPUT, **APP_LOGIN}
        )
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)

    return _set_up_app


@pytest.fixture
async def app_entry(config_entry, set_up_app) -> MockConfigEntry:
    """Entry with a TP-Link ID, on a router that offers every setting."""
    await set_up_app()
    return config_entry


@pytest.fixture
def entity_id(hass) -> Callable[[str, str, str], str | None]:
    """Find an entity by what existing installations store of it."""

    def _entity_id(domain, mac, key) -> str | None:
        return er.async_get(hass).async_get_entity_id(domain, DOMAIN, f"{mac}_{key}")

    return _entity_id


@pytest.fixture
def poll_app(hass, app_entry) -> Callable[[], Awaitable[None]]:
    async def _poll_app() -> None:
        await app_entry.runtime_data.app_coordinator.async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)

    return _poll_app


@pytest.fixture
def poll(hass, loaded_entry) -> Callable[[], Awaitable[None]]:
    async def _poll() -> None:
        await loaded_entry.runtime_data.coordinator.async_refresh()
        await hass.async_block_till_done(wait_background_tasks=True)

    return _poll


@pytest.fixture
async def resources(hass):
    """Dashboard resources kept in storage, the default of Home Assistant."""
    assert await async_setup_component(hass, "lovelace", {})
    collection = hass.data[LOVELACE_DATA].resources
    await collection.async_get_info()
    return collection
