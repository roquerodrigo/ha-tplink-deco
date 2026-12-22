"""DataUpdateCoordinator for the node each client is connected to."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api.errors import TpLinkDecoApiClientError
from .const import CLIENT_NODES_SCAN_INTERVAL_SECONDS, DOMAIN, LOGGER

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import TpLinkDecoConfigEntry


class TpLinkDecoClientNodeCoordinator(DataUpdateCoordinator[dict[str, str]]):
    """
    Map the MAC address of each client to the one of its node.

    Finding it out takes one request per node, too many for the regular poll,
    so it runs on its own slower schedule over the same router session.
    """

    config_entry: TpLinkDecoConfigEntry

    def __init__(self, hass: HomeAssistant, entry: TpLinkDecoConfigEntry) -> None:
        """Initialize the coordinator with an empty association."""
        super().__init__(
            hass=hass,
            logger=LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} client nodes",
            update_interval=timedelta(seconds=CLIENT_NODES_SCAN_INTERVAL_SECONDS),
        )
        self.data: dict[str, str] = {}

    async def _async_update_data(self) -> dict[str, str]:
        try:
            clients_by_node = await self.hass.async_add_executor_job(
                self.config_entry.runtime_data.client.get_clients_by_node
            )
        except TpLinkDecoApiClientError as exception:
            raise UpdateFailed(exception) from exception
        LOGGER.debug(
            "Client nodes fetched: %s",
            {node: len(clients) for node, clients in clients_by_node.items()},
        )
        return self._merge(clients_by_node)

    def _merge(self, clients_by_node: dict[str, frozenset[str]]) -> dict[str, str]:
        """
        Update the last known node of each client.

        A roaming client is briefly listed by two nodes; it stays on the one it
        was on until that node stops listing it. A client no node lists keeps
        its last node.
        """
        merged = dict(self.data)
        for node_mac, client_macs in clients_by_node.items():
            for client_mac in client_macs:
                known = merged.get(client_mac)
                if known is None or client_mac not in clients_by_node.get(
                    known, frozenset()
                ):
                    merged[client_mac] = node_mac
        return merged
