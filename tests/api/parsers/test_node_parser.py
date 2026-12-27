import pytest

from custom_components.tplink_deco.api.parsers import parse_nodes
from custom_components.tplink_deco.models import TpLinkDecoNode

from ...factories import make_node
from ...router import MASTER_MAC


def test_a_node():
    nodes = parse_nodes(
        [
            make_node(
                mac=MASTER_MAC,
                device_ip="192.0.2.1",
                bssid_2g="02:00:00:00:00:A2",
                bssid_5g="",
                bssid_sta_2g="02:00:00:00:00:F2",
                bssid_sta_5g="02:00:00:00:00:F5",
            )
        ]
    )
    assert nodes == {
        MASTER_MAC: TpLinkDecoNode(
            mac=MASTER_MAC,
            name="Living Room",
            ip="192.0.2.1",
            is_master=True,
            has_internet=True,
            is_connected=True,
            radio_macs=frozenset({"02:00:00:00:00:A2"}),
            model="X20",
            hardware_version="1.0",
            software_version="1.5.10",
        )
    }


@pytest.mark.parametrize(
    ("fields", "attribute", "value"),
    [
        ({"role": "slave"}, "is_master", False),
        ({"inet_status": "offline"}, "has_internet", False),
        ({"group_status": "disconnected"}, "is_connected", False),
        ({"custom_nickname": "Attic"}, "name", "Attic"),
        ({"nickname": ""}, "name", None),
    ],
)
def test_each_field(fields, attribute, value):
    [node] = parse_nodes([make_node(**fields)]).values()
    assert getattr(node, attribute) == value


def test_a_node_without_an_address_takes_nobody_down():
    nodes = parse_nodes([make_node(mac=""), make_node(mac=MASTER_MAC)])
    assert list(nodes) == [MASTER_MAC]
