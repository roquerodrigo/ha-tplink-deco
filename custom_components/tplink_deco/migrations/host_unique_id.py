"""Migration of version 1.2, whose unique id could be of an earlier address."""

from typing import TYPE_CHECKING

from homeassistant.const import CONF_HOST

from ..const import DOMAIN

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from ..models import TpLinkDecoConfigEntry


def migrate_host_unique_id(hass: HomeAssistant, entry: TpLinkDecoConfigEntry) -> None:
    """
    Take the unique id from the address the entry holds now.

    An entry that still has it from an earlier address of its own gives it up, and
    gets another one when it migrates. When two entries hold the same address, this
    one goes without, so that both keep working.
    """
    host = entry.data[CONF_HOST]
    owner = hass.config_entries.async_entry_for_domain_unique_id(DOMAIN, host)
    if owner is not None and owner.data[CONF_HOST] != host:
        hass.config_entries.async_update_entry(owner, unique_id=None)
        owner = None
    hass.config_entries.async_update_entry(
        entry,
        unique_id=host if owner in (None, entry) else None,
        minor_version=3,
    )
