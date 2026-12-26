"""Models of the diagnostics dump."""

from .diagnostics_entry import TpLinkDecoDiagnosticsEntry
from .diagnostics_mesh import TpLinkDecoDiagnosticsMesh
from .diagnostics_payload import TpLinkDecoDiagnosticsPayload

__all__ = [
    "TpLinkDecoDiagnosticsEntry",
    "TpLinkDecoDiagnosticsMesh",
    "TpLinkDecoDiagnosticsPayload",
]
