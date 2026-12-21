"""Tests for the TpLinkDecoAppApiClient wrapper around ``DecoAppClient``."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from tplink_deco_api import (
    ClientLink,
    EcoMode,
    LedSettings,
    NetworkQuality,
    OfdmaSettings,
)
from tplink_deco_api.exceptions import (
    ApiError,
    AuthenticationError,
    DecoError,
    TransportError,
)

from custom_components.tplink_deco.api import TpLinkDecoAppApiClient
from custom_components.tplink_deco.api.errors import (
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
    TpLinkDecoApiClientError,
)

from .factories import make_node

_LED = LedSettings(enabled=True, night_mode=False, night_start=1320, night_end=420)
_QUALITY = NetworkQuality(state="idle", checks={"channel_quality": "optimal"})
_NODE = make_node(device_id="AAAA")
_LINK = ClientLink(
    mac="AA:BB:CC:DD:EE:01",
    device_id="AAAA",
    band="band5",
    signal_strength=-50,
    signal_level=4,
    preferred_device_id=None,
)


def _app() -> MagicMock:
    """Return a mock connected ``DecoAppClient`` answering every read."""
    app = MagicMock()
    app.__enter__.return_value = app
    app.eco.get_led.return_value = _LED
    app.eco.get_eco_mode.return_value = MagicMock(spec=EcoMode, enabled=False)
    app.wireless.get_ofdma.return_value = OfdmaSettings(enabled=True, mode="ofdma")
    app.wireless.get_beamforming.return_value = True
    app.optimization.get_network_quality.return_value = _QUALITY
    app.mesh.get_devices.return_value = (_NODE,)
    app.clients.get_client_links.return_value = (_LINK,)
    return app


def _patch(app: MagicMock) -> object:
    return patch(
        "custom_components.tplink_deco.api.app_client.DecoAppClient",
        MagicMock(return_value=app),
    )


def test_get_snapshot_reads_every_feature_in_one_session() -> None:
    """Every feature is read through a single connected client."""
    app = _app()
    with _patch(app) as factory:
        snapshot = TpLinkDecoAppApiClient(
            "host", "a@b.c", "pw", timeout=7
        ).get_snapshot()
    factory.assert_called_once_with("host", "a@b.c", "pw", timeout=7)
    app.__enter__.assert_called_once()
    app.__exit__.assert_called_once()
    assert snapshot.led == _LED
    assert snapshot.beamforming is True
    assert snapshot.ofdma == OfdmaSettings(enabled=True, mode="ofdma")
    assert snapshot.network_quality == _QUALITY
    assert snapshot.devices == (_NODE,)
    assert snapshot.client_links == (_LINK,)
    assert snapshot.iot_network is app.wireless.get_iot_network.return_value


def test_unsupported_features_read_as_none() -> None:
    """A feature the router refuses (ApiError) is left out, not fatal."""
    app = _app()
    app.eco.get_led.side_effect = ApiError(-3222)
    app.wireless.get_beamforming.side_effect = ApiError(-3222)
    with _patch(app):
        snapshot = TpLinkDecoAppApiClient("host", "a@b.c", "pw").get_snapshot()
    assert snapshot.led is None
    assert snapshot.beamforming is None
    assert snapshot.network_quality == _QUALITY


@pytest.mark.parametrize(
    ("raised", "expected"),
    [
        (AuthenticationError("bad"), TpLinkDecoApiClientAuthenticationError),
        (TransportError("gone"), TpLinkDecoApiClientCommunicationError),
        (TimeoutError("slow"), TpLinkDecoApiClientCommunicationError),
        (OSError("down"), TpLinkDecoApiClientCommunicationError),
        (DecoError("odd"), TpLinkDecoApiClientError),
    ],
)
def test_connection_errors_are_wrapped(
    raised: Exception, expected: type[Exception]
) -> None:
    """SDK and socket failures map onto the integration's hierarchy."""
    app = _app()
    app.__enter__.side_effect = raised
    with _patch(app), pytest.raises(expected):
        TpLinkDecoAppApiClient("host", "a@b.c", "pw").get_snapshot()


def test_execute_runs_the_action_in_a_session() -> None:
    """A command runs against a freshly connected client."""
    app = _app()
    with _patch(app):
        TpLinkDecoAppApiClient("host", "a@b.c", "pw").execute(
            lambda client: client.eco.set_led(enabled=False)
        )
    app.eco.set_led.assert_called_once_with(enabled=False)
    app.__exit__.assert_called_once()


def test_execute_wraps_a_refused_command() -> None:
    """A command the router refuses surfaces as a communication error."""
    app = _app()
    app.eco.set_led.side_effect = ApiError(-3222)
    with _patch(app), pytest.raises(TpLinkDecoApiClientCommunicationError):
        TpLinkDecoAppApiClient("host", "a@b.c", "pw").execute(
            lambda client: client.eco.set_led(enabled=False)
        )


def test_validate_connects_and_closes() -> None:
    """Validation only logs in and disconnects."""
    app = _app()
    with _patch(app):
        TpLinkDecoAppApiClient("host", "a@b.c", "pw").validate()
    app.__enter__.assert_called_once()
    app.eco.get_led.assert_not_called()
