"""Diagnostics support for tplink_deco."""

from dataclasses import asdict
from typing import TYPE_CHECKING

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME

from .const import CONF_APP_EMAIL, CONF_APP_PASSWORD

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .models import (
        TpLinkDecoConfigEntry,
        TpLinkDecoDiagnosticsMesh,
        TpLinkDecoDiagnosticsPayload,
        TpLinkDecoSnapshot,
    )

TO_REDACT: frozenset[str] = frozenset(
    {
        CONF_APP_EMAIL,
        CONF_APP_PASSWORD,
        CONF_HOST,
        CONF_PASSWORD,
        CONF_USERNAME,
        "ip",
        "mac",
        "name",
        "radio_macs",
    }
)


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,  # noqa: ARG001 -- part of the signature Home Assistant calls
    entry: TpLinkDecoConfigEntry,
) -> TpLinkDecoDiagnosticsPayload:
    """
    Return diagnostics without the entry title, which is the address.

    They are also asked for when the setup failed, and the runtime data only
    exists on a loaded entry.
    """
    is_loaded = entry.state is ConfigEntryState.LOADED
    return {
        "entry": {
            "version": entry.version,
            "minor_version": entry.minor_version,
            "data": async_redact_data(entry.data, TO_REDACT),
            "options": async_redact_data(entry.options, TO_REDACT),
        },
        "mesh": _describe_mesh(entry.runtime_data.coordinator.data)
        if is_loaded
        else None,
    }


def _describe_mesh(snapshot: TpLinkDecoSnapshot) -> TpLinkDecoDiagnosticsMesh:
    """Return the mesh as lists, since the keys of the snapshot are MAC addresses."""
    return {
        "clients": [
            async_redact_data(asdict(client), TO_REDACT)
            for client in snapshot.clients.values()
        ],
        "nodes": [
            async_redact_data(asdict(node), TO_REDACT)
            for node in snapshot.nodes.values()
        ],
        "performance": asdict(snapshot.performance) if snapshot.performance else None,
    }
