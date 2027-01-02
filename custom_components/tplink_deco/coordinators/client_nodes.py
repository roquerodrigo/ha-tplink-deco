"""Memory of the node each client is connected to."""

import time
from dataclasses import replace
from typing import TYPE_CHECKING

from ..api import TpLinkDecoApiClientCommunicationError, TpLinkDecoApiClientError
from ..const import LOGGER

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ..api import TpLinkDecoApiClient
    from ..models import TpLinkDecoClient, TpLinkDecoNode


class TpLinkDecoClientNodes:
    """
    Find out the node of each client, and remember it.

    The list of all clients does not tell: on some models ``access_host`` is the
    same for everyone. Asking each node takes a request per node, so it is done at
    most once per interval. What a node does not answer changes nothing, and a
    client no node lists keeps its last one.
    """

    def __init__(self, client: TpLinkDecoApiClient, interval: float) -> None:
        """Initialize with the interval, in seconds, and no node known."""
        self._client = client
        self._interval = interval
        self._read_at: float | None = None
        self._known: dict[str, str] = {}

    async def async_refresh(self, nodes: Mapping[str, TpLinkDecoNode]) -> None:
        """Ask the nodes for their clients, unless it was done a short while ago."""
        now = time.monotonic()
        if self._read_at is not None and now - self._read_at < self._interval:
            return
        self._read_at = now
        self._learn(await self._async_read(nodes), nodes)

    def update(
        self, clients: Mapping[str, TpLinkDecoClient]
    ) -> dict[str, TpLinkDecoClient]:
        """Return the clients with their node, and forget who is not among them."""
        self._known = {
            mac: node_mac for mac, node_mac in self._known.items() if mac in clients
        }
        return {
            mac: replace(client, node_mac=self._known.get(mac))
            for mac, client in clients.items()
        }

    async def _async_read(
        self, nodes: Mapping[str, TpLinkDecoNode]
    ) -> dict[str, frozenset[str]]:
        """Return the clients of the nodes that answer; one that left has none."""
        listed: dict[str, frozenset[str]] = {}
        for mac, node in nodes.items():
            if not node.is_connected:
                listed[mac] = frozenset()
                continue
            try:
                listed[mac] = await self._client.async_get_connected_macs(mac)
            except TpLinkDecoApiClientCommunicationError as exception:
                LOGGER.debug("Clients of the nodes not available: %s", exception)
                break
            except TpLinkDecoApiClientError as exception:
                LOGGER.debug("Clients of a node not available: %s", exception)
        return listed

    def _learn(
        self,
        listed: Mapping[str, frozenset[str]],
        nodes: Mapping[str, TpLinkDecoNode],
    ) -> None:
        """
        Move the clients whose node does not list them anymore.

        Two nodes may list a client that is moving from one to the other. It stays
        where it was until that node lets it go.
        """
        for node_mac, macs in listed.items():
            for mac in macs:
                known = self._known.get(mac)
                if (
                    known is None
                    or known not in nodes
                    or mac not in listed.get(known, macs)
                ):
                    self._known[mac] = node_mac
