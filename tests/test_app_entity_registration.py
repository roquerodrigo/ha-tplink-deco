"""Tests for the registration of entities backed by the Deco app protocol."""

from __future__ import annotations

from unittest.mock import MagicMock

from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot, TpLinkDecoSnapshot
from custom_components.tplink_deco.app_entity_registration import (
    TpLinkDecoAppEntityRegistration,
)
from custom_components.tplink_deco.switch.deco_beamforming import (
    TpLinkDecoDecoBeamformingSwitch,
)
from custom_components.tplink_deco.switch.deco_upnp import TpLinkDecoDecoUpnpSwitch

from .factories import make_node

MASTER = "11:22:33:44:55:66"


def _entry(
    app_data: TpLinkDecoAppSnapshot | None, *, with_app: bool = True
) -> MagicMock:
    entry = MagicMock()
    entry.runtime_data.coordinator.data = TpLinkDecoSnapshot(
        clients=[],
        nodes=[make_node(mac="AA:AA:AA:AA:AA:AA", role="slave"), make_node(mac=MASTER)],
        performance=None,
    )
    if with_app:
        entry.runtime_data.app_coordinator.data = app_data
    else:
        entry.runtime_data.app_coordinator = None
    return entry


def test_adds_only_supported_entities_on_the_master() -> None:
    """Entities appear for the settings the router reported, on the master node."""
    entry = _entry(TpLinkDecoAppSnapshot(beamforming=True))
    add = MagicMock()
    TpLinkDecoAppEntityRegistration(
        entry, add, (TpLinkDecoDecoBeamformingSwitch, TpLinkDecoDecoUpnpSwitch)
    ).register()
    added = list(add.call_args.args[0])
    assert [type(entity) for entity in added] == [TpLinkDecoDecoBeamformingSwitch]
    assert added[0].unique_id == f"{MASTER}_beamforming"


def test_adds_late_entities_once() -> None:
    """A setting that shows up in a later poll is added then, and only once."""
    entry = _entry(None)
    add = MagicMock()
    TpLinkDecoAppEntityRegistration(entry, add, (TpLinkDecoDecoUpnpSwitch,)).register()
    add.assert_not_called()
    listener = entry.runtime_data.app_coordinator.async_add_listener.call_args.args[0]
    entry.runtime_data.app_coordinator.data = TpLinkDecoAppSnapshot(upnp=True)
    listener()
    listener()
    assert add.call_count == 1


def test_does_nothing_without_tplink_id() -> None:
    """Entries without a TP-Link ID get no app entities."""
    add = MagicMock()
    TpLinkDecoAppEntityRegistration(
        _entry(None, with_app=False), add, (TpLinkDecoDecoUpnpSwitch,)
    ).register()
    add.assert_not_called()


def test_does_nothing_without_nodes() -> None:
    """Without a known Deco there is no device to attach the entities to."""
    entry = _entry(TpLinkDecoAppSnapshot(upnp=True))
    entry.runtime_data.coordinator.data = TpLinkDecoSnapshot(
        clients=[], nodes=[], performance=None
    )
    add = MagicMock()
    TpLinkDecoAppEntityRegistration(entry, add, (TpLinkDecoDecoUpnpSwitch,)).register()
    add.assert_not_called()
