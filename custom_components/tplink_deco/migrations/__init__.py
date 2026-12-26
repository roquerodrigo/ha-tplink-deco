"""Migrations of what earlier versions stored on the config entry."""

from .host_unique_id import migrate_host_unique_id
from .link_devices_option import remove_link_devices_option

__all__ = ["migrate_host_unique_id", "remove_link_devices_option"]
