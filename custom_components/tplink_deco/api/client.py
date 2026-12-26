"""Client that reads the router over the local network."""

import asyncio
from typing import TYPE_CHECKING

from tplink_deco_api import (
    ApiError,
    AuthenticationError,
    DecoClient,
    DecoError,
    TransportError,
)

from ..const import LOGGER
from ..models import TpLinkDecoSnapshot
from .error_translation import translate_error
from .exceptions import TpLinkDecoApiClientError
from .parsers import parse_clients, parse_nodes, parse_performance

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from ..models import TpLinkDecoPerformance

SESSION_REJECTED_STATUS_CODES = frozenset({401, 403})


class TpLinkDecoApiClient:
    """
    Run the synchronous library in the executor, one snapshot at a time.

    The router keeps one session per account, so each login costs a handshake and
    signs the user out of the Deco app. The session stays open across the
    snapshots, and there is another login only after the router rejects it or a
    snapshot fails.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        host: str,
        username: str,
        password: str,
        timeout: float,
    ) -> None:
        """Initialize the client without connecting."""
        self._hass = hass
        self._host = host
        self._username = username
        self._password = password
        self._timeout = timeout
        self._session: DecoClient | None = None
        self._has_session_worked = False
        self._lock = asyncio.Lock()
        self._is_closed = False

    async def async_get_snapshot(
        self, *, include_performance: bool = True
    ) -> TpLinkDecoSnapshot:
        """
        Read the clients, the nodes and the performance.

        The router samples its load for about three seconds before it answers, so
        ``include_performance=False`` is for who cannot wait. The performance is
        never read together with the rest: the router would measure the load of
        answering it.

        A cancelled caller leaves at once, but its job does not. So the lock is
        released by the job, and nobody else talks to the router until then.
        """
        await self._lock.acquire()
        job = self._hass.async_add_executor_job(self._get_snapshot, include_performance)
        job.add_done_callback(self._async_finish)
        await asyncio.wait({job})
        return job.result()

    async def async_close(self) -> None:
        """
        Never sign in again and wait for the snapshot in flight.

        An entry that reloads signs in with a client of its own, and a snapshot
        still running here would take its session as rejected and sign in too.
        """
        self._is_closed = True
        async with self._lock:
            self._session = None

    def _async_finish(self, job: asyncio.Future[TpLinkDecoSnapshot]) -> None:
        """Let the next snapshot run."""
        self._lock.release()
        if not job.cancelled():
            # Nobody else reads the error of a job whose caller was cancelled.
            job.exception()

    def _get_snapshot(
        self,
        include_performance: bool,  # noqa: FBT001 -- the executor takes no keywords
    ) -> TpLinkDecoSnapshot:
        """Read a snapshot over the open session, signing in when there is none."""
        try:
            if self._session is not None:
                try:
                    return self._read(
                        self._session, include_performance=include_performance
                    )
                except DecoError as exception:
                    if not _is_session_rejected(exception):
                        raise
                    LOGGER.debug("Router rejected the open session, signing in again")
            return self._read(self._login(), include_performance=include_performance)
        except (DecoError, OSError) as exception:
            self._session = None
            raise translate_error(exception, self._timeout) from None
        except ValueError as exception:
            # The library lets this through when the answer is not JSON, which may
            # be how the router ends a session. One that never gave a snapshot is
            # kept, or a router that always answers so would cost a login per poll.
            if self._has_session_worked:
                self._session = None
            raise translate_error(exception, self._timeout) from None

    def _login(self) -> DecoClient:
        """Open a session and keep it for the next snapshots, unless it is closed."""
        if self._is_closed:
            msg = "Failed to query the router: the client is closed"
            raise TpLinkDecoApiClientError(msg)
        session = DecoClient(
            self._host, self._username, self._password, timeout=self._timeout
        )
        session.login()
        self._session = session
        self._has_session_worked = False
        return session

    def _read(
        self, session: DecoClient, *, include_performance: bool
    ) -> TpLinkDecoSnapshot:
        """Read a snapshot over one session."""
        snapshot = TpLinkDecoSnapshot(
            clients=parse_clients(session.get_client_list()),
            nodes=parse_nodes(session.get_device_list()),
            performance=self._read_performance(session)
            if include_performance
            else None,
        )
        self._has_session_worked = True
        return snapshot

    def _read_performance(self, session: DecoClient) -> TpLinkDecoPerformance | None:
        """
        Return the performance, or ``None`` when the router does not give it.

        The session has just answered, so it is kept whatever the error is: one
        that ended here is rejected on the next snapshot, which signs in once.
        """
        try:
            return parse_performance(session.get_performance())
        except (DecoError, OSError, ValueError) as exception:
            LOGGER.debug(
                "Performance not available: %s",
                translate_error(exception, self._timeout),
            )
            return None


def _is_session_rejected(exception: DecoError) -> bool:
    """Tell a session the router dropped from any other failure."""
    if isinstance(exception, TransportError):
        return exception.status_code in SESSION_REJECTED_STATUS_CODES
    return isinstance(exception, AuthenticationError | ApiError)
