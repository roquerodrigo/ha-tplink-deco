"""Models for tplink_deco."""

from .app import TpLinkDecoAppSnapshot
from .config import TpLinkDecoConfigData
from .diagnostics import (
    TpLinkDecoDiagnosticsEntry,
    TpLinkDecoDiagnosticsMesh,
    TpLinkDecoDiagnosticsPayload,
)
from .json_types import JsonObject
from .mesh import (
    TpLinkDecoClient,
    TpLinkDecoNode,
    TpLinkDecoPerformance,
    TpLinkDecoSnapshot,
)
from .runtime_data import TpLinkDecoConfigEntry, TpLinkDecoData

__all__ = [
    "JsonObject",
    "TpLinkDecoAppSnapshot",
    "TpLinkDecoClient",
    "TpLinkDecoConfigData",
    "TpLinkDecoConfigEntry",
    "TpLinkDecoData",
    "TpLinkDecoDiagnosticsEntry",
    "TpLinkDecoDiagnosticsMesh",
    "TpLinkDecoDiagnosticsPayload",
    "TpLinkDecoNode",
    "TpLinkDecoPerformance",
    "TpLinkDecoSnapshot",
]
