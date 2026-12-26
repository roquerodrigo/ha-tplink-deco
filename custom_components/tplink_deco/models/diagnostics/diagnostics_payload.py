"""Payload of the diagnostics dump."""

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from .diagnostics_entry import TpLinkDecoDiagnosticsEntry


class TpLinkDecoDiagnosticsPayload(TypedDict):
    """Payload of the diagnostics dump."""

    entry: TpLinkDecoDiagnosticsEntry
