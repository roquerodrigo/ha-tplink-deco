"""Snapshot of the mesh."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .client import TpLinkDecoClient
    from .node import TpLinkDecoNode
    from .performance import TpLinkDecoPerformance


@dataclass(frozen=True, slots=True)
class TpLinkDecoSnapshot:
    """What one session read, with the clients and the nodes by MAC address."""

    clients: Mapping[str, TpLinkDecoClient]
    nodes: Mapping[str, TpLinkDecoNode]
    performance: TpLinkDecoPerformance | None

    @property
    def master(self) -> TpLinkDecoNode | None:
        """The main node, unless the router reports none."""
        return next((node for node in self.nodes.values() if node.is_master), None)

    @property
    def online_clients(self) -> int:
        """How many clients are connected."""
        return sum(client.is_online for client in self.clients.values())

    @property
    def download_kbps(self) -> int:
        """Download speed of every client together."""
        return sum(client.download_kbps for client in self.clients.values())

    @property
    def upload_kbps(self) -> int:
        """Upload speed of every client together."""
        return sum(client.upload_kbps for client in self.clients.values())
