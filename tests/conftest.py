"""Common fixtures for the TP-Link Deco tests."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pytest

from custom_components.tplink_deco.api import TpLinkDecoSnapshot

from .factories import make_client, make_node, make_performance
from .router import FakeRouter

if TYPE_CHECKING:
    from collections.abc import Generator


@pytest.fixture(autouse=True)
def fail_on_deprecated_usage(caplog: pytest.LogCaptureFixture) -> Generator:
    """Fail the test when Home Assistant reports a deprecated use by the integration."""
    yield
    reports = [
        record.getMessage()
        for phase in ("setup", "call")
        for record in caplog.get_records(phase)
        if record.name == "homeassistant.helpers.frame"
    ]
    assert not reports


@pytest.fixture
def snapshot() -> TpLinkDecoSnapshot:
    """Return a snapshot with one client and one master node."""
    return TpLinkDecoSnapshot(
        clients=[make_client()],
        nodes=[make_node()],
        performance=make_performance(),
    )


@pytest.fixture
def coordinator(snapshot: TpLinkDecoSnapshot) -> MagicMock:
    """Return a mock coordinator exposing the snapshot as data."""
    mock = MagicMock()
    mock.data = snapshot
    mock.last_update_success = True
    return mock


@pytest.fixture
def router() -> Generator[FakeRouter]:
    """Stand in for the network, so that no test reaches a real router."""
    router = FakeRouter()
    with router.on_the_network():
        yield router
        router.may_answer.set()
