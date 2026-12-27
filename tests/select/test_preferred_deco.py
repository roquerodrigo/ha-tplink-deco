import dataclasses

import pytest
from homeassistant.exceptions import ServiceValidationError
from tplink_deco_api import TransportError

from ..app_router import MASTER_ID, make_link
from ..router import MASTER_MAC, PHONE_MAC, SATELLITE_MAC


@pytest.fixture
def entity(app_entry, entity_id):
    return entity_id("select", PHONE_MAC, "preferred_deco")


async def _select(hass, entity, option) -> None:
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": entity, "option": option},
        blocking=True,
    )


@pytest.mark.parametrize(("option", "node"), [("Deco 1", MASTER_ID), ("auto", None)])
async def test_a_client_can_be_pinned_to_a_node(hass, app_router, entity, option, node):
    state = hass.states.get(entity)
    assert state.state == "Deco 2"
    assert state.attributes["options"] == ["auto", "Deco 1", "Deco 2"]
    await _select(hass, entity, option)
    app_router.app.clients.set_preferred_deco.assert_called_once_with(PHONE_MAC, node)


async def test_a_node_that_does_not_exist_changes_nothing(hass, app_router, entity):
    with pytest.raises(ServiceValidationError):
        await _select(hass, entity, "Deco 9")
    app_router.app.clients.set_preferred_deco.assert_not_called()


@pytest.mark.parametrize(
    ("links", "state"),
    [
        ((make_link(PHONE_MAC, MASTER_ID),), "auto"),
        ((make_link(PHONE_MAC, MASTER_ID, preferred="GONE"),), "unknown"),
        ((), "unknown"),
    ],
    ids=["mesh-chooses", "node-that-left", "not-listed"],
)
async def test_what_is_preferred(hass, app_router, poll_app, entity, links, state):
    app_router.answers["clients.get_client_links"] = links
    await poll_app()
    assert hass.states.get(entity).state == state


async def test_two_nodes_with_the_same_name_are_told_apart(
    hass, app_router, poll_app, entity
):
    app_router.answers["mesh.get_devices"] = tuple(
        dataclasses.replace(device, nickname="Attic", custom_nickname="")
        for device in app_router.answers["mesh.get_devices"]
    )
    await poll_app()
    assert hass.states.get(entity).attributes["options"] == [
        "auto",
        f"Attic ({MASTER_MAC})",
        f"Attic ({SATELLITE_MAC})",
    ]


async def test_it_needs_the_app(hass, app_router, poll_app, entity):
    app_router.login_failure = TransportError("down")
    await poll_app()
    assert hass.states.get(entity).state == "unavailable"
