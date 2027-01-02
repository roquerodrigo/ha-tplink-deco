"""Client of the mesh."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TpLinkDecoClient:
    """Device that is or was connected to the mesh."""

    mac: str
    name: str | None
    ip: str
    is_online: bool
    download_kbps: int
    upload_kbps: int
    connection_type: str | None
    interface: str | None
    node_mac: str | None = None
