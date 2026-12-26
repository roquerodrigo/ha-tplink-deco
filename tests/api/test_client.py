import pytest

from custom_components.tplink_deco.api import (
    TpLinkDecoApiClient,
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientError,
)

from ..router import (
    HOST,
    MASTER_MAC,
    PASSWORD,
    PHONE_MAC,
    PRINTER_MAC,
    SATELLITE_MAC,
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


async def _wait_until_asked(hass, router):
    assert await hass.async_add_executor_job(router.was_asked.wait, 5)
