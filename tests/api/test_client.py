import asyncio
import gc
import threading
import traceback
from unittest.mock import patch

import pytest

from custom_components.tplink_deco.api import (
    TpLinkDecoApiClient,
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
    TpLinkDecoApiClientError,
    TpLinkDecoApiClientResponseError,
)

from ..router import (
    HOST,
    MASTER_MAC,
    PASSWORD,
    PHONE_MAC,
    PRINTER_MAC,
    SATELLITE_MAC,
    TOKEN,
    USERNAME,
    api_error,
    broken_connection,
    html_page,
    http_status,
    unreachable,
)

READS = ["get_client_list", "get_device_list", "get_performance"]
FAILURES = [
    api_error(-1),
    http_status(404),
    http_status(403),
    unreachable(OSError(113, "No route to host")),
    broken_connection(TimeoutError("timed out")),
    html_page(),
]


@pytest.fixture
def client(hass) -> TpLinkDecoApiClient:
    return TpLinkDecoApiClient(hass, HOST, USERNAME, PASSWORD, timeout=30)


async def test_it_reads_everything_over_one_session(client, router):
    for _ in range(3):
        snapshot = await client.async_get_snapshot()
    assert list(snapshot.clients) == [PHONE_MAC, PRINTER_MAC]
    assert list(snapshot.nodes) == [MASTER_MAC, SATELLITE_MAC]
    assert snapshot.performance.cpu_percent == 42.0
    assert router.reads == READS * 3
    assert router.logins == 1
    assert router.timeouts == [30]


async def test_it_skips_the_performance(client, router):
    snapshot = await client.async_get_snapshot(include_performance=False)
    assert snapshot.performance is None
    assert router.reads == READS[:2]


@pytest.mark.parametrize(
    "rejection", [http_status(401), http_status(403), api_error(-40401)]
)
async def test_a_session_that_ended_is_opened_again_once(client, router, rejection):
    router.rejection = rejection
    await client.async_get_snapshot()
    for _ in range(3):
        router.end_session()
        snapshot = await client.async_get_snapshot()
        assert list(snapshot.clients) == [PHONE_MAC, PRINTER_MAC]
    assert router.logins == 4


@pytest.mark.parametrize("failure", FAILURES)
async def test_the_mesh_survives_without_the_performance(client, router, failure):
    await client.async_get_snapshot()
    router.failures["get_performance"] = failure
    for _ in range(3):
        snapshot = await client.async_get_snapshot()
        assert list(snapshot.clients) == [PHONE_MAC, PRINTER_MAC]
        assert list(snapshot.nodes) == [MASTER_MAC, SATELLITE_MAC]
        assert snapshot.performance is None
    del router.failures["get_performance"]
    assert (await client.async_get_snapshot()).performance is not None
    assert router.logins == 1


async def test_a_session_that_ends_before_the_performance_costs_one_login(
    client, router
):
    await client.async_get_snapshot()
    router.failures["get_performance"] = http_status(403)
    await client.async_get_snapshot()
    router.end_session()
    router.failures.clear()
    assert (await client.async_get_snapshot()).performance is not None
    assert router.logins == 2


@pytest.mark.parametrize(
    ("failure", "logins"),
    [
        (api_error(-1), 5),
        (http_status(403), 5),
        (http_status(500), 4),
        (unreachable(OSError(113, "No route to host")), 4),
        # It says nothing about the session, so it gets a single chance.
        (html_page(), 1),
    ],
)
@pytest.mark.parametrize("read", READS[:2])
async def test_the_logins_of_an_outage(client, router, read, failure, logins):
    await client.async_get_snapshot()
    router.logins = 0
    router.failures[read] = failure
    for _ in range(5):
        with pytest.raises(TpLinkDecoApiClientError):
            await client.async_get_snapshot()
    assert router.logins == logins


async def test_a_session_whose_end_is_a_page_is_opened_again(client, router):
    router.rejection = html_page()
    await client.async_get_snapshot()
    for logins in (2, 3):
        router.end_session()
        with pytest.raises(TpLinkDecoApiClientError):
            await client.async_get_snapshot()
        snapshot = await client.async_get_snapshot()
        assert list(snapshot.clients) == [PHONE_MAC, PRINTER_MAC]
        assert router.logins == logins


async def test_a_router_that_only_answers_pages_ends_no_session(client, router):
    """The handshake fails before the credentials are sent."""
    await client.async_get_snapshot()
    token = router.current_token
    router.failures = dict.fromkeys(("login", *READS), html_page())
    for _ in range(5):
        with pytest.raises(TpLinkDecoApiClientError):
            await client.async_get_snapshot()
    assert router.current_token == token
    router.failures.clear()
    assert (await client.async_get_snapshot()).performance is not None


async def test_rejected_credentials(hass, router):
    client = TpLinkDecoApiClient(hass, HOST, USERNAME, "wrong", timeout=30)
    with pytest.raises(TpLinkDecoApiClientAuthenticationError, match="credentials"):
        await client.async_get_snapshot()
    assert router.logins == 1


@pytest.mark.parametrize("step", ["login", "get_client_list", "get_device_list"])
@pytest.mark.parametrize(
    ("failure", "error", "message"),
    [
        (
            http_status(500),
            TpLinkDecoApiClientResponseError,
            "Failed to query the router: HTTP 500",
        ),
        (
            api_error(-40401),
            TpLinkDecoApiClientResponseError,
            "Failed to query the router: error code -40401",
        ),
        (
            unreachable(OSError(113, "No route to host")),
            TpLinkDecoApiClientCommunicationError,
            "Failed to reach the router: No route to host",
        ),
        (
            unreachable(TimeoutError("timed out")),
            TpLinkDecoApiClientCommunicationError,
            "Failed to reach the router: no response within 30 s",
        ),
        (
            broken_connection(TimeoutError("timed out")),
            TpLinkDecoApiClientCommunicationError,
            "Failed to reach the router: no response within 30 s",
        ),
        (
            broken_connection(ConnectionResetError()),
            TpLinkDecoApiClientCommunicationError,
            "Failed to reach the router: ConnectionResetError",
        ),
        (
            html_page(),
            TpLinkDecoApiClientError,
            "Failed to read the answer of the router: JSONDecodeError",
        ),
    ],
)
async def test_errors_never_carry_the_session(
    client, router, step, failure, error, message
):
    router.failures[step] = failure
    with pytest.raises(TpLinkDecoApiClientError) as raised:
        await client.async_get_snapshot()
    assert type(raised.value) is error
    assert str(raised.value) == message
    printed = "".join(traceback.format_exception(raised.value))
    assert TOKEN not in printed
    assert "stok=" not in printed


@pytest.mark.parametrize("failure", FAILURES)
async def test_the_log_never_carries_the_session(client, router, failure, caplog):
    router.failures["get_performance"] = failure
    await client.async_get_snapshot()
    router.end_session()
    await client.async_get_snapshot()
    assert "Performance not available: Failed to" in caplog.text
    assert TOKEN not in caplog.text


async def _wait_until_asked(hass, router):
    assert await hass.async_add_executor_job(router.was_asked.wait, 5)


async def test_snapshots_wait_for_each_other_without_a_thread(hass, client, router):
    router.may_answer.clear()
    with patch.object(
        hass, "async_add_executor_job", wraps=hass.async_add_executor_job
    ) as run:
        snapshots = asyncio.gather(*(client.async_get_snapshot() for _ in range(5)))
        assert await asyncio.to_thread(router.was_asked.wait, 5)
        await asyncio.sleep(0.1)
        waiting_for_the_router = run.call_count
        router.may_answer.set()
        await snapshots
    assert waiting_for_the_router == 1
    assert router.most_reads_at_once == 1
    assert router.logins == 1


async def test_a_cancelled_snapshot_holds_the_router_until_it_ends(
    hass, client, router, caplog
):
    router.may_answer.clear()
    cancelled = asyncio.create_task(client.async_get_snapshot())
    await _wait_until_asked(hass, router)
    cancelled.cancel()
    await asyncio.wait({cancelled}, timeout=1)
    assert cancelled.cancelled()

    following = asyncio.create_task(client.async_get_snapshot())
    await asyncio.wait({following}, timeout=0.1)
    assert router.logins == 1

    router.failures["get_client_list"] = http_status(500)
    router.may_answer.set()
    with pytest.raises(TpLinkDecoApiClientResponseError):
        await following
    assert router.most_reads_at_once == 1
    del cancelled
    gc.collect()
    await asyncio.sleep(0)
    assert "never retrieved" not in caplog.text


async def test_a_snapshot_in_the_queue_of_a_closed_client_never_signs_in(
    hass, client, router
):
    is_free = threading.Event()
    threads = hass.loop._default_executor._max_workers
    jobs = [hass.async_add_executor_job(is_free.wait, 10) for _ in range(threads)]
    cancelled = asyncio.create_task(client.async_get_snapshot())
    await asyncio.sleep(0)
    cancelled.cancel()
    closing = asyncio.create_task(client.async_close())
    await asyncio.wait({cancelled, closing}, timeout=0.1)
    is_free.set()
    await asyncio.gather(*jobs)
    await closing
    assert router.logins == 0


async def test_a_closed_client_never_signs_in_again(hass, client, router):
    """What it still reads after the next entry signed in is rejected."""
    await client.async_get_snapshot()
    router.was_asked.clear()
    router.may_answer.clear()
    in_flight = asyncio.create_task(client.async_get_snapshot())
    await _wait_until_asked(hass, router)
    closing = asyncio.create_task(client.async_close())
    await asyncio.wait({closing}, timeout=0.1)
    assert not closing.done()

    router.failures["get_client_list"] = http_status(403)
    router.may_answer.set()
    with pytest.raises(TpLinkDecoApiClientError, match="closed"):
        await in_flight
    await closing
    router.failures.clear()
    with pytest.raises(TpLinkDecoApiClientError, match="closed"):
        await client.async_get_snapshot()
    assert router.logins == 1


async def test_the_clients_of_a_node_are_read_over_the_same_session(client, router):
    router.attached = {PHONE_MAC: SATELLITE_MAC}
    await client.async_get_snapshot()
    assert await client.async_get_connected_macs(SATELLITE_MAC) == {PHONE_MAC}
    assert await client.async_get_connected_macs(MASTER_MAC) == set()
    assert router.logins == 1


@pytest.mark.parametrize("failure", FAILURES)
async def test_a_node_that_fails_costs_no_login(client, router, failure):
    await client.async_get_snapshot()
    router.failures["clients of 02-00-00-00-00-B0"] = failure
    for _ in range(3):
        with pytest.raises(TpLinkDecoApiClientError) as raised:
            await client.async_get_connected_macs(SATELLITE_MAC)
        await client.async_get_snapshot()
    assert router.logins == 1
    assert TOKEN not in "".join(traceback.format_exception(raised.value))


async def test_the_clients_of_a_node_never_sign_in(client, router):
    with pytest.raises(TpLinkDecoApiClientError, match="no session"):
        await client.async_get_connected_macs(MASTER_MAC)
    await client.async_get_snapshot()
    router.end_session()
    with pytest.raises(TpLinkDecoApiClientError):
        await client.async_get_connected_macs(MASTER_MAC)
    assert router.logins == 1
    await client.async_get_snapshot()
    assert router.logins == 2
