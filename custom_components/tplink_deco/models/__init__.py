"""Models for tplink_deco."""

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
