"""Parser of the clients of the mesh."""

from typing import TYPE_CHECKING

from ...const import CONNECTION_TYPES, INTERFACES, LOGGER
from ...models import TpLinkDecoClient

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from tplink_deco_api import ClientDevice

# The wire type of the clients that every node lists although none has them.
_NOT_CONNECTED = "unknown"


def parse_clients(clients: Iterable[ClientDevice]) -> Mapping[str, TpLinkDecoClient]:
    """Return the clients by MAC address, without the ones that have none."""
    parsed: dict[str, TpLinkDecoClient] = {}
    for client in clients:
        if client.mac:
            parsed[client.mac] = _parse_client(client)
        else:
            LOGGER.debug("Skipping a client without a MAC address")
    return parsed


def parse_connected_macs(clients: Iterable[ClientDevice]) -> frozenset[str]:
    """
    Return the MAC addresses of the clients connected to one node.

    The list of a node also has every client the router knows and that is not
    connected, the same ones for all nodes.
    """
    return frozenset(
        client.mac
        for client in clients
        if client.mac and client.wire_type != _NOT_CONNECTED
    )


def _parse_client(client: ClientDevice) -> TpLinkDecoClient:
    return TpLinkDecoClient(
        mac=client.mac,
        name=client.name or None,
        ip=client.ip,
        is_online=client.online,
        download_kbps=client.down_speed,
        upload_kbps=client.up_speed,
        connection_type=_known(client.connection_type, CONNECTION_TYPES),
        interface=_known(client.interface, INTERFACES),
    )


def _known(value: str, options: tuple[str, ...]) -> str | None:
    """Return a value the sensors have a name for."""
    return value if value in options else None
