"""Constants for the TP-Link Deco integration."""

from __future__ import annotations

from logging import Logger, getLogger
from typing import Final

LOGGER: Logger = getLogger(__package__)

DOMAIN = "tplink_deco"
ATTRIBUTION = "Data provided by TP-Link Deco"
MANUFACTURER = "TP-Link"
STATIC_URL_PREFIX = "/tplink_deco"


DEFAULT_SCAN_INTERVAL_SECONDS = 20
MIN_SCAN_INTERVAL_SECONDS = 10
MAX_SCAN_INTERVAL_SECONDS = 600

DEFAULT_TIMEOUT_SECONDS = 30
MIN_TIMEOUT_SECONDS = 5
MAX_TIMEOUT_SECONDS = 120

UNAVAILABLE_GRACE_PERIOD_SECONDS = 600

CONF_LINK_CLIENTS_BY_MAC = "link_clients_by_mac"
DEFAULT_LINK_CLIENTS_BY_MAC = False
CONF_APP_EMAIL: Final = "app_email"
CONF_APP_PASSWORD: Final = "app_password"  # noqa: S105 -- config key name, not a secret
DEFAULT_APP_SCAN_INTERVAL_SECONDS = 300

SPEED_EMA_ALPHA = 0.4
