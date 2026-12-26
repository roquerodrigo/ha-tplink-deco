"""Payload of the diagnostics dump."""

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from .diagnostics_entry import TpLinkDecoDiagnosticsEntry
    from .diagnostics_mesh import TpLinkDecoDiagnosticsMesh


class TpLinkDecoDiagnosticsPayload(TypedDict):
    """Payload of the diagnostics dump."""

    entry: TpLinkDecoDiagnosticsEntry
    mesh: TpLinkDecoDiagnosticsMesh | None
