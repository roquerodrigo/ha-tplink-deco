import pytest

from ..app_router import MASTER_ID, make_link
from ..router import PHONE_MAC, SATELLITE_MAC


@pytest.fixture
def state(hass, entity_id):
    return lambda key: hass.states.get(entity_id("sensor", PHONE_MAC, key))


async def test_the_node_and_the_signal_of_a_client(app_entry, state):
    assert state("deco").state == "Deco 2"
    assert state("deco").attributes["band"] == "band5"
    assert state("deco").attributes["deco_mac"] == SATELLITE_MAC
    assert state("signal").state == "-61"


async def test_a_wired_client_has_no_signal(app_router, poll_app, state):
    app_router.answers["clients.get_client_links"] = (
        make_link(PHONE_MAC, MASTER_ID, band=None),
    )
    await poll_app()
    assert state("deco").state == "Deco 1"
    assert "band" not in state("deco").attributes
    assert state("signal").state == "unknown"


@pytest.mark.parametrize("withdrawn", ["clients.get_client_links", "mesh.get_devices"])
async def test_a_client_whose_node_is_unknown(app_router, poll_app, state, withdrawn):
    app_router.withdraw(withdrawn)
    await poll_app()
    assert state("deco").state == "unknown"
    assert "deco_mac" not in state("deco").attributes


async def test_without_a_tplink_id_there_are_none(loaded_entry, entity_id):
    assert entity_id("sensor", PHONE_MAC, "deco") is None
