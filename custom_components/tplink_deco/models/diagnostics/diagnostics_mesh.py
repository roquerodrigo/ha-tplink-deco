"""Mesh section of the diagnostics dump."""

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from ..json_types import JsonObject


class TpLinkDecoDiagnosticsMesh(TypedDict):
    """Mesh section of the diagnostics dump."""

    clients: list[JsonObject]
    nodes: list[JsonObject]
    performance: JsonObject | None
