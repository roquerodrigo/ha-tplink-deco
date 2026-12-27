"""Coordinator that polls the mesh."""

from typing import TYPE_CHECKING

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
    UpdateFailedUnreachable,
)

from ..api import (
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
    TpLinkDecoApiClientError,
)
from ..const import (
    CLIENT_NODES_INTERVAL_SECONDS,
    DOMAIN,
    LOGGER,
    UNAVAILABLE_GRACE_PERIOD_SECONDS,
)
from ..models import TpLinkDecoClient, TpLinkDecoNode, TpLinkDecoSnapshot
from .client_nodes import TpLinkDecoClientNodes
from .last_seen import TpLinkDecoLastSeen
from .speed_average import TpLinkDecoSpeedAverage

if TYPE_CHECKING:
    from datetime import timedelta

    from homeassistant.core import HomeAssistant

    from ..api import TpLinkDecoApiClient
    from ..models import TpLinkDecoConfigEntry


class TpLinkDecoSnapshotCoordinator(DataUpdateCoordinator[TpLinkDecoSnapshot]):
    """
    Poll the clients, the nodes and the performance of the mesh.

    The first refresh skips the performance, so the entry sets up without waiting
    for the three seconds the router takes to sample it. Every later refresh
    includes it, starting with the one the setup leaves in the background. The node
    of each client is skipped and found out on the same ones, now and then.

    A failed poll makes the entities unavailable at once, with no grace period:
    a router that stopped answering is itself the news.
    """

    config_entry: TpLinkDecoConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: TpLinkDecoConfigEntry,
        client: TpLinkDecoApiClient,
        scan_interval: timedelta,
    ) -> None:
        """Initialize the coordinator with the polling interval of the entry."""
        super().__init__(
            hass=hass,
            logger=LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=scan_interval,
            always_update=False,
        )
        self._client = client
        self._is_first_refresh = True
        self._clients = TpLinkDecoLastSeen[TpLinkDecoClient](
            UNAVAILABLE_GRACE_PERIOD_SECONDS
        )
        self._nodes = TpLinkDecoLastSeen[TpLinkDecoNode](
            UNAVAILABLE_GRACE_PERIOD_SECONDS
        )
        self._speeds = TpLinkDecoSpeedAverage()
        self._client_nodes = TpLinkDecoClientNodes(
            client, CLIENT_NODES_INTERVAL_SECONDS
        )

    async def _async_update_data(self) -> TpLinkDecoSnapshot:
        """Read the mesh, with what left it a short while ago."""
        try:
            snapshot = await self._client.async_get_snapshot(
                include_performance=not self._is_first_refresh
            )
        except TpLinkDecoApiClientAuthenticationError as exception:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN,
                translation_key="invalid_auth",
            ) from exception
        except TpLinkDecoApiClientError as exception:
            # An unreachable router is logged as information, anything else as an
            # error.
            failure = (
                UpdateFailedUnreachable
                if isinstance(exception, TpLinkDecoApiClientCommunicationError)
                else UpdateFailed
            )
            raise failure(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(exception)},
            ) from exception
        if not self._is_first_refresh:
            await self._client_nodes.async_refresh(snapshot.nodes)
        self._is_first_refresh = False
        LOGGER.debug(
            "Fetched %d clients and %d nodes, %s performance",
            len(snapshot.clients),
            len(snapshot.nodes),
            "with" if snapshot.performance else "without",
        )
        # A client that joined the mesh did not leave for a moment.
        clients = {
            mac: client
            for mac, client in self._clients.update(snapshot.clients).items()
            if mac in snapshot.clients or mac not in snapshot.nodes
        }
        return TpLinkDecoSnapshot(
            clients=self._speeds.update(self._client_nodes.update(clients)),
            nodes=self._nodes.update(snapshot.nodes),
            performance=snapshot.performance,
        )
