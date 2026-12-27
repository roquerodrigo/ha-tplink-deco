import dataclasses

import pytest

from ..router import PHONE_MAC


@pytest.mark.parametrize(("service", "value"), [("turn_on", True), ("turn_off", False)])
async def test_a_client_that_may_roam_or_not(
    hass, router, app_router, app_entry, entity_id, service, value
):
    entity = entity_id("switch", PHONE_MAC, "client_mesh")
    assert hass.states.get(entity).state == "off"
    router.clients[0] = dataclasses.replace(router.clients[0], client_mesh=value)
    router.logins = 0
    await hass.services.async_call(
        "switch", service, {"entity_id": entity}, blocking=True
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    app_router.app.clients.set_client_mesh.assert_called_once_with(
        PHONE_MAC, enabled=value
    )
    # The web admin page tells it, so it is read again over the same session.
    assert hass.states.get(entity).state == ("on" if value else "off")
    assert router.logins == 0
