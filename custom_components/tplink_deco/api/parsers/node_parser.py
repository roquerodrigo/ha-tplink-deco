"""Parser of the nodes of the mesh."""

from typing import TYPE_CHECKING

from ...const import LOGGER
from ...models import TpLinkDecoNode

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from tplink_deco_api import Device

_MASTER_ROLE = "master"
_INTERNET_CONNECTED = "online"
_LEFT_THE_MESH = "disconnected"


def parse_nodes(nodes: Iterable[Device]) -> Mapping[str, TpLinkDecoNode]:
    """Return the nodes by MAC address, without the ones that have none."""
    parsed: dict[str, TpLinkDecoNode] = {}
    for node in nodes:
        if node.mac:
            parsed[node.mac] = _parse_node(node)
        else:
            LOGGER.debug("Skipping a node without a MAC address")
    return parsed


def _parse_node(node: Device) -> TpLinkDecoNode:
    """
    Return one node.

    The ``bssid_sta_*`` fields are left out: they hold the access point a
    satellite is joined to, and not a radio of its own. In the device registry
    they would merge the satellite into the main node.
    """
    return TpLinkDecoNode(
        mac=node.mac,
        name=node.custom_nickname or node.nickname or None,
        ip=node.device_ip,
        is_master=node.role == _MASTER_ROLE,
        has_internet=node.inet_status == _INTERNET_CONNECTED,
        is_connected=node.group_status != _LEFT_THE_MESH,
        radio_macs=frozenset(filter(None, (node.bssid_2g, node.bssid_5g))),
        model=node.device_model,
        hardware_version=node.hardware_ver,
        software_version=node.software_ver,
    )
