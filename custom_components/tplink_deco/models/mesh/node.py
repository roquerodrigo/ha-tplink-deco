"""Node of the mesh."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TpLinkDecoNode:
    """One Deco of the mesh."""

    mac: str
    name: str | None
    ip: str
    is_master: bool
    has_internet: bool
    is_connected: bool
    radio_macs: frozenset[str]
    model: str
    hardware_version: str
    software_version: str
