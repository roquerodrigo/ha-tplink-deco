"""Runtime data stored on the config entry."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from ..coordinators import TpLinkDecoAppCoordinator, TpLinkDecoSnapshotCoordinator


@dataclass(frozen=True, slots=True)
class TpLinkDecoData:
    """
    What a loaded entry of TP-Link Deco holds.

    Without a TP-Link ID there is no app coordinator.
    """

    coordinator: TpLinkDecoSnapshotCoordinator
    app_coordinator: TpLinkDecoAppCoordinator | None = None


type TpLinkDecoConfigEntry = ConfigEntry[TpLinkDecoData]
