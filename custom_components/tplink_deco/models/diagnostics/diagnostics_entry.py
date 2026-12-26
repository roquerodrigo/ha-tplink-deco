"""Entry section of the diagnostics dump."""

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from ..json_types import JsonObject


class TpLinkDecoDiagnosticsEntry(TypedDict):
    """Entry section of the diagnostics dump."""

    data: JsonObject
    options: JsonObject
