import dataclasses

PHONE = "binary_sensor.deco_1_phone_connected"
SATELLITE = "binary_sensor.deco_2_internet"


async def test_a_client_is_off_when_it_leaves(hass, freezer, router, poll):
    assert hass.states.get(PHONE).state == "on"
    router.clients[0] = dataclasses.replace(router.clients[0], online=False)
    await poll()
    assert hass.states.get(PHONE).state == "off"
    router.clients.pop(0)
    freezer.tick(601)
    await poll()
    assert hass.states.get(PHONE).state == "off"


async def test_the_internet_of_a_node(hass, freezer, router, poll):
    assert hass.states.get(SATELLITE).state == "off"
    router.nodes[1] = dataclasses.replace(router.nodes[1], inet_status="online")
    await poll()
    assert hass.states.get(SATELLITE).state == "on"
    router.nodes.pop()
    freezer.tick(601)
    await poll()
    assert hass.states.get(SATELLITE).state == "unavailable"
