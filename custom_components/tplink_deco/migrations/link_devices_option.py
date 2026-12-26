"""Migration of version 1.1, which had an option to link the nodes by MAC address."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from ..models import TpLinkDecoConfigEntry


def remove_link_devices_option(
    hass: HomeAssistant, entry: TpLinkDecoConfigEntry
) -> None:
    """Forget the option, since the nodes are always linked."""
    hass.config_entries.async_update_entry(
        entry,
        data={
            key: value
            for key, value in entry.data.items()
            if key != "link_devices_by_mac"
        },
        minor_version=2,
    )
