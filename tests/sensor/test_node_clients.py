from tplink_deco_api import TransportError

from ..app_router import SATELLITE_ID, make_link
from ..router import MASTER_MAC, PHONE_MAC, PRINTER_MAC, SATELLITE_MAC, TABLET_MAC


async def test_how_many_clients_each_node_has(
    hass, app_router, app_entry, poll_app, entity_id
):
    def counts() -> list[str]:
        return [
            hass.states.get(entity_id("sensor", mac, "node_clients")).state
            for mac in (MASTER_MAC, SATELLITE_MAC)
        ]

    assert counts() == ["1", "1"]
    app_router.answers["clients.get_client_links"] = tuple(
        make_link(mac, SATELLITE_ID) for mac in (PHONE_MAC, PRINTER_MAC, TABLET_MAC)
    )
    await poll_app()
    assert counts() == ["0", "3"]
    app_router.withdraw("clients.get_client_links")
    await poll_app()
    assert counts() == ["unknown", "unknown"]
    app_router.login_failure = TransportError("down")
    await poll_app()
    assert counts() == ["unavailable", "unavailable"]
