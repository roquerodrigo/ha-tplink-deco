import pytest

from custom_components.tplink_deco.api.parsers import parse_clients
from custom_components.tplink_deco.models import TpLinkDecoClient

from ...factories import make_client
from ...router import PHONE_MAC


def test_a_client():
    clients = parse_clients(
        [
            make_client(
                mac=PHONE_MAC,
                ip="192.0.2.11",
                name="Phone",
                down_speed=200,
                up_speed=100,
                connection_type="band6",
                interface="mlo",
                online=False,
                client_mesh=True,
            )
        ]
    )
    assert clients == {
        PHONE_MAC: TpLinkDecoClient(
            mac=PHONE_MAC,
            name="Phone",
            ip="192.0.2.11",
            is_online=False,
            download_kbps=200,
            upload_kbps=100,
            connection_type="band6",
            interface="mlo",
            can_roam=True,
        )
    }


def test_what_the_router_leaves_out_or_nobody_named():
    [client] = parse_clients(
        [make_client(name="", connection_type="band7", interface="guest")]
    ).values()
    assert client.name is None
    assert client.connection_type is None
    assert client.interface is None


@pytest.mark.parametrize("clients", [[], [make_client(mac="")]])
def test_nobody(clients):
    assert parse_clients(clients) == {}


def test_a_client_without_an_address_takes_nobody_down():
    clients = parse_clients([make_client(mac=""), make_client(mac=PHONE_MAC)])
    assert list(clients) == [PHONE_MAC]
