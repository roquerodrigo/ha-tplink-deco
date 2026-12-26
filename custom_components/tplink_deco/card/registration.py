"""Registration of the bundled Lovelace card with the frontend."""

import hashlib
from pathlib import Path
from typing import TYPE_CHECKING, cast

from homeassistant.components.frontend import (
    DATA_EXTRA_MODULE_URL,
    add_extra_js_url,
    remove_extra_js_url,
)
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.components.lovelace.resources import ResourceStorageCollection

from ..const import DOMAIN, STATIC_URL_PREFIX

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .dashboard_resource import TpLinkDecoDashboardResource

_STATIC_PATH_REGISTERED_KEY = f"{DOMAIN}_static_path_registered"
_CARD_FILE_NAME = "tplink-deco-card.js"
_CARD_URL = f"{STATIC_URL_PREFIX}/{_CARD_FILE_NAME}"
_WWW_DIR = Path(__file__).parent.parent / "www"


class TpLinkDecoCardRegistration:
    """
    Serve the bundled card and keep it registered on the dashboards.

    The card is a dashboard resource of Lovelace, and not an extra module of the
    frontend: extra modules only reach the pages served after this integration is
    set up, so a dashboard opened while Home Assistant was starting would lack
    the card. Resources persist in storage and are fetched on every dashboard
    load. add_extra_js_url() is the fallback for resources in YAML mode, which
    code cannot manage.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the registration."""
        self._hass = hass

    async def async_register(self, version: str) -> None:
        """
        Serve the card files and make sure the dashboards load them.

        The URL carries the version of the integration and the content of the
        card: the files are served with cache headers, and only a new URL makes a
        browser fetch a card that changed without a new version.
        """
        await self._async_register_static_path()
        fingerprint = await self._hass.async_add_executor_job(_card_fingerprint)
        url = f"{_CARD_URL}?v={version}-{fingerprint}"
        if (resources := self._storage_resources()) is None:
            self._register_extra_module(url)
        else:
            await self._async_ensure_resource(resources, url)

    async def async_remove(self) -> None:
        """Drop the dashboard resource of the card."""
        if (resources := self._storage_resources()) is None:
            return
        for item in await _async_card_resources(resources):
            await resources.async_delete_item(item["id"])

    async def _async_register_static_path(self) -> None:
        if self._hass.data.get(_STATIC_PATH_REGISTERED_KEY):
            return
        await self._hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL_PREFIX, str(_WWW_DIR), cache_headers=True)]
        )
        self._hass.data[_STATIC_PATH_REGISTERED_KEY] = True

    def _register_extra_module(self, url: str) -> None:
        registered = {
            module
            for module in self._hass.data[DATA_EXTRA_MODULE_URL].urls
            if _is_card_url(module)
        }
        for stale in registered - {url}:
            remove_extra_js_url(self._hass, stale)
        if url not in registered:
            add_extra_js_url(self._hass, url)

    def _storage_resources(self) -> ResourceStorageCollection | None:
        if (lovelace := self._hass.data.get(LOVELACE_DATA)) is None:
            return None
        resources = lovelace.resources
        if not isinstance(resources, ResourceStorageCollection):
            return None
        return resources

    async def _async_ensure_resource(
        self, resources: ResourceStorageCollection, url: str
    ) -> None:
        card_resources = await _async_card_resources(resources)
        if not card_resources:
            await resources.async_create_item({"res_type": "module", "url": url})
        elif card_resources[0]["url"] != url:
            await resources.async_update_item(card_resources[0]["id"], {"url": url})


def _card_fingerprint() -> str:
    return hashlib.sha256((_WWW_DIR / _CARD_FILE_NAME).read_bytes()).hexdigest()[:8]


def _is_card_url(url: str) -> bool:
    """Tell whether a URL points at the card, in any version."""
    return url.partition("?")[0] == _CARD_URL


async def _async_card_resources(
    resources: ResourceStorageCollection,
) -> list[TpLinkDecoDashboardResource]:
    """Return the stored resources that point at the card, in any version."""
    # The only public method that loads the collection from disk just once.
    await resources.async_get_info()
    items = [
        cast("TpLinkDecoDashboardResource", item) for item in resources.async_items()
    ]
    return [item for item in items if _is_card_url(item["url"])]
