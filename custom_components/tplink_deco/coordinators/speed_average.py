"""Average of the speeds of the clients."""

from dataclasses import replace
from typing import TYPE_CHECKING

from ..const import SPEED_EMA_ALPHA

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ..models import TpLinkDecoClient


class TpLinkDecoSpeedAverage:
    """Smooth the speeds, so that a short burst does not dominate the graph."""

    def __init__(self) -> None:
        """Initialize without any speed."""
        self._averages: dict[str, tuple[float, float]] = {}

    def update(
        self, clients: Mapping[str, TpLinkDecoClient]
    ) -> dict[str, TpLinkDecoClient]:
        """Take in the speeds and return the clients with the averages."""
        return {mac: self._smooth(client) for mac, client in clients.items()}

    def _smooth(self, client: TpLinkDecoClient) -> TpLinkDecoClient:
        speeds = (float(client.download_kbps), float(client.upload_kbps))
        previous = self._averages.get(client.mac, speeds)
        download, upload = (
            SPEED_EMA_ALPHA * speed + (1 - SPEED_EMA_ALPHA) * average
            for speed, average in zip(speeds, previous, strict=True)
        )
        self._averages[client.mac] = (download, upload)
        return replace(client, download_kbps=round(download), upload_kbps=round(upload))
