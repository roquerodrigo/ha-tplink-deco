import dataclasses

from ..router import http_status

SPEED = "sensor.deco_1_phone_download_speed"


def _states(hass, *names) -> list[str]:
    return [hass.states.get(f"sensor.deco_1_{name}").state for name in names]


async def test_the_values_of_a_client_follow_the_router(hass, router, poll):
    router.clients[0] = dataclasses.replace(
        router.clients[0],
        ip="192.0.2.55",
        connection_type="band7",
        interface="guest",
    )
    await poll()
    assert _states(
        hass, "phone_ip_address", "phone_connection_type", "phone_interface"
    ) == ["192.0.2.55", "unknown", "unknown"]


async def test_a_client_the_router_forgot_is_unavailable(hass, freezer, router, poll):
    router.clients.pop(0)
    router.nodes.pop()
    freezer.tick(601)
    await poll()
    assert (
        _states(
            hass,
            "phone_mac_address",
            "phone_ip_address",
            "phone_download_speed",
            "phone_upload_speed",
            "phone_connection_type",
            "phone_interface",
        )
        == ["unavailable"] * 6
    )
    for key in ("mac_address", "ip_address"):
        assert hass.states.get(f"sensor.deco_2_{key}").state == "unavailable"


async def test_the_figures_of_the_network(hass, router, poll):
    router.clients[1] = dataclasses.replace(router.clients[1], online=True)
    await poll()
    assert _states(
        hass, "online_clients", "total_download_speed", "total_upload_speed"
    ) == ["2", "230", "110"]
    router.clients = []
    await poll()
    assert _states(hass, "online_clients") == ["2"]


async def test_the_mesh_goes_on_without_the_performance(hass, router, poll):
    router.failures["get_performance"] = http_status(404)
    await poll()
    assert _states(hass, "cpu_usage", "memory_usage") == ["unavailable"] * 2
    assert _states(hass, "phone_ip_address", "online_clients") == ["192.0.2.11", "1"]
    del router.failures["get_performance"]
    await poll()
    assert _states(hass, "cpu_usage", "memory_usage") == ["42.0", "65.0"]
