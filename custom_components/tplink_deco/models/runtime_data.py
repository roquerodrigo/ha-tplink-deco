"""Runtime data stored on the config entry."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from ..coordinators import TpLinkDecoSnapshotCoordinator


@dataclass(frozen=True, slots=True)
class TpLinkDecoData:
    """What a loaded entry of TP-Link Deco holds."""

    coordinator: TpLinkDecoSnapshotCoordinator


type TpLinkDecoConfigEntry = ConfigEntry[TpLinkDecoData]
