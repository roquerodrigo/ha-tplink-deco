import asyncio
import threading

import pytest
from tplink_deco_api import ApiError, AuthenticationError, DecoError, TransportError

from custom_components.tplink_deco.api import (
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
    TpLinkDecoApiClientError,
    TpLinkDecoApiClientResponseError,
    TpLinkDecoAppApiClient,
)
from custom_components.tplink_deco.models import TpLinkDecoAppSnapshot

from ..app_router import APP_EMAIL, APP_PASSWORD
from ..router import HOST


@pytest.fixture
def client(hass) -> TpLinkDecoAppApiClient:
    return TpLinkDecoAppApiClient(
        hass=hass, host=HOST, email=APP_EMAIL, password=APP_PASSWORD, timeout=7
    )


async def test_one_session_reads_every_setting(client, app_router):
    snapshot = await client.async_get_snapshot()
    assert app_router.logins == [(HOST, APP_EMAIL, APP_PASSWORD, 7)]
    assert app_router.sessions == 0
    read = {name: getattr(snapshot, name) for name in TpLinkDecoAppSnapshot.__slots__}
    assert None not in read.values()
    assert sorted(map(repr, read.values())) == sorted(
        map(repr, app_router.answers.values())
    )


async def test_two_equal_readings_are_equal(client):
    assert await client.async_get_snapshot() == await client.async_get_snapshot()


async def test_a_setting_the_model_does_not_offer(client, app_router):
    app_router.withdraw("eco.get_led", "wireless.get_beamforming")
    snapshot = await client.async_get_snapshot()
    assert snapshot.led is None
    assert snapshot.beamforming is None
    assert snapshot.upnp is True


async def test_a_router_that_offers_nothing(client, app_router):
    app_router.withdraw()
    assert await client.async_get_snapshot() == TpLinkDecoAppSnapshot()


@pytest.mark.parametrize(
    ("failure", "error"),
    [
        (AuthenticationError("secret"), TpLinkDecoApiClientAuthenticationError),
        (TransportError("secret"), TpLinkDecoApiClientCommunicationError),
        (TimeoutError("secret"), TpLinkDecoApiClientCommunicationError),
        (ApiError(-1), TpLinkDecoApiClientResponseError),
        (DecoError("secret"), TpLinkDecoApiClientError),
        (ValueError("secret"), TpLinkDecoApiClientError),
    ],
)
async def test_the_errors_do_not_repeat_the_library(client, app_router, failure, error):
    app_router.login_failure = failure
    with pytest.raises(TpLinkDecoApiClientError) as caught:
        await client.async_get_snapshot()
    assert type(caught.value) is error
    assert "secret" not in str(caught.value)
    assert caught.value.__suppress_context__


async def test_a_command_has_a_session_of_its_own(client, app_router):
    await client.async_execute(lambda app: app.eco.set_led(enabled=False))
    app_router.app.eco.set_led.assert_called_once_with(enabled=False)
    app_router.app.eco.get_led.assert_not_called()
    assert app_router.sessions == 0


async def test_a_command_the_router_refuses(client, app_router):
    app_router.app.eco.set_led.side_effect = ApiError(-3222)
    with pytest.raises(TpLinkDecoApiClientResponseError, match="error code -3222"):
        await client.async_execute(lambda app: app.eco.set_led(enabled=False))
    assert app_router.sessions == 0


async def test_the_credentials_are_tested_without_reading(client, app_router):
    await client.async_validate()
    assert len(app_router.logins) == 1
    app_router.app.eco.get_led.assert_not_called()


async def test_one_session_at_a_time(client, app_router):
    await asyncio.gather(
        client.async_get_snapshot(),
        client.async_execute(lambda app: app.eco.set_led(enabled=True)),
        client.async_get_snapshot(),
    )
    assert len(app_router.logins) == 3
    assert app_router.most_sessions_at_once == 1


async def test_closing_waits_for_the_session_in_flight(hass, client, app_router):
    was_asked, may_answer = threading.Event(), threading.Event()

    def command(_app) -> None:
        was_asked.set()
        assert may_answer.wait(5)

    running = hass.async_create_task(client.async_execute(command))
    assert await hass.async_add_executor_job(was_asked.wait, 5)
    closing = hass.async_create_task(client.async_close())
    await asyncio.sleep(0)
    assert not closing.done()
    may_answer.set()
    await closing
    await running
    with pytest.raises(TpLinkDecoApiClientError, match="closed"):
        await client.async_get_snapshot()
    assert len(app_router.logins) == 1


async def test_a_cancelled_caller_keeps_others_waiting(hass, client, app_router):
    """Its thread goes on, and two sessions would end each other."""
    was_asked, may_answer = threading.Event(), threading.Event()

    def command(_app) -> None:
        was_asked.set()
        assert may_answer.wait(5)

    cancelled = hass.async_create_task(client.async_execute(command))
    assert await hass.async_add_executor_job(was_asked.wait, 5)
    cancelled.cancel()
    with pytest.raises(asyncio.CancelledError):
        await cancelled
    waiting = hass.async_create_task(client.async_get_snapshot())
    await asyncio.sleep(0)
    assert len(app_router.logins) == 1
    may_answer.set()
    await waiting
    assert app_router.most_sessions_at_once == 1
