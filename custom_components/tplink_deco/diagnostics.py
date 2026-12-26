"""Diagnostics support for tplink_deco."""

from typing import TYPE_CHECKING

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import TpLinkDecoConfigEntry, TpLinkDecoDiagnosticsPayload

TO_REDACT: frozenset[str] = frozenset({CONF_PASSWORD})


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: TpLinkDecoConfigEntry,
) -> TpLinkDecoDiagnosticsPayload:
    """Return the entry without its password."""
    return {
        "entry": {
            "data": async_redact_data(entry.data, TO_REDACT),
            "options": async_redact_data(entry.options, TO_REDACT),
        },
    }
