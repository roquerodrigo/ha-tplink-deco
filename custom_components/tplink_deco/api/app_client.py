"""Client that reads and changes what the router only offers to the Deco app."""

import asyncio
from typing import TYPE_CHECKING

from tplink_deco_api import ApiError, DecoAppClient, DecoError

from ..const import LOGGER
from ..models import TpLinkDecoAppSnapshot
from .error_translation import translate_error
from .exceptions import TpLinkDecoApiClientError

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant.core import HomeAssistant


class TpLinkDecoAppApiClient:
    """
    Run the synchronous library in the executor, one session at a time.

    The app has a protocol of its own (TMP, over SSH), which signs in with the
    TP-Link ID that owns the mesh and leaves the session of the web admin page
    alone. The router drops an idle session within seconds, so each call opens one
    and closes it.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        host: str,
        email: str,
        password: str,
        timeout: float,
    ) -> None:
        """Initialize the client without connecting."""
        self._hass = hass
        self._host = host
        self._email = email
        self._password = password
        self._timeout = timeout
        self._lock = asyncio.Lock()
        self._is_closed = False

    async def async_validate(self) -> None:
        """Sign in and leave, to test the TP-Link ID."""
        await self.async_execute(lambda _app: None)

    async def async_get_snapshot(self) -> TpLinkDecoAppSnapshot:
        """Read every setting the model offers in one session."""
        return await self._async_run(_read_snapshot)

    async def async_execute[Result](
        self, action: Callable[[DecoAppClient], Result]
    ) -> None:
        """Run a command in a session of its own."""
        await self._async_run(action)

    async def async_close(self) -> None:
        """Never sign in again and wait for the session in flight."""
        self._is_closed = True
        async with self._lock:
            pass

    async def _async_run[Result](
        self, action: Callable[[DecoAppClient], Result]
    ) -> Result:
        """
        Run an action once nobody else has a session.

        A cancelled caller leaves at once, but its job does not, so the lock is
        released by the job.
        """
        await self._lock.acquire()
        job = self._hass.async_add_executor_job(self._run, action)
        job.add_done_callback(self._async_finish)
        await asyncio.wait({job})
        return job.result()

    def _async_finish[Result](self, job: asyncio.Future[Result]) -> None:
        """Let the next session open."""
        self._lock.release()
        if not job.cancelled():
            # Nobody else reads the error of a job whose caller was cancelled.
            job.exception()

    def _run[Result](self, action: Callable[[DecoAppClient], Result]) -> Result:
        """Run an action in a session, which is closed whatever happens."""
        if self._is_closed:
            msg = "Failed to query the router: the client is closed"
            raise TpLinkDecoApiClientError(msg)
        try:
            with DecoAppClient(
                self._host, self._email, self._password, timeout=self._timeout
            ) as app:
                return action(app)
        except (DecoError, OSError, ValueError) as exception:
            raise translate_error(exception, self._timeout) from None


def _read_snapshot(app: DecoAppClient) -> TpLinkDecoAppSnapshot:
    """Read every setting over an open session."""
    return TpLinkDecoAppSnapshot(
        led=_read_offered(app.eco.get_led),
        eco_mode=_read_offered(app.eco.get_eco_mode),
        wifi_schedule=_read_offered(app.eco.get_wifi_schedule),
        beamforming=_read_offered(app.wireless.get_beamforming),
        ofdma=_read_offered(app.wireless.get_ofdma),
        client_isolation=_read_offered(app.wireless.get_client_isolation),
        coverage_type=_read_offered(app.wireless.get_coverage_type),
        channel_widths=_read_offered(app.wireless.get_channel_widths),
        network_quality=_read_offered(app.optimization.get_network_quality),
        firmware_updates=_read_offered(app.firmware.get_firmware_updates),
        auto_update=_read_offered(app.firmware.get_auto_update),
        reboot_schedule=_read_offered(app.firmware.get_reboot_schedule),
        qos=_read_offered(app.qos.get_qos),
        antivirus=_read_offered(app.homeshield.get_antivirus),
        protection=_read_offered(app.homeshield.get_protection),
        upnp=_read_offered(app.router.get_upnp),
        sip_alg=_read_offered(app.router.get_sip_alg),
        smart_dhcp=_read_offered(app.router.get_smart_dhcp),
        devices=_read_offered(app.mesh.get_devices),
        client_links=_read_offered(app.clients.get_client_links),
        iot_network=_read_offered(app.wireless.get_iot_network),
    )


def _read_offered[Setting](read: Callable[[], Setting]) -> Setting | None:
    """Return a setting, or ``None`` when the router refuses to give it."""
    try:
        return read()
    except ApiError as exception:
        LOGGER.debug(
            "The router does not offer %s: error code %s",
            getattr(read, "__name__", "a setting"),
            exception.error_code,
        )
        return None
