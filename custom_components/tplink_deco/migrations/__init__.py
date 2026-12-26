"""Migrations of what earlier versions stored on the config entry."""

from .link_devices_option import remove_link_devices_option

__all__ = ["remove_link_devices_option"]
