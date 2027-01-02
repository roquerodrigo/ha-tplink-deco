"""Constants for tplink_deco."""

from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

DOMAIN = "tplink_deco"
ATTRIBUTION = "Data provided by TP-Link Deco"
MANUFACTURER = "TP-Link"
STATIC_URL_PREFIX = "/tplink_deco"

DEFAULT_HOST = "192.168.0.1"
DEFAULT_USERNAME = "admin"

DEFAULT_SCAN_INTERVAL_SECONDS = 20
MIN_SCAN_INTERVAL_SECONDS = 10
MAX_SCAN_INTERVAL_SECONDS = 600

DEFAULT_TIMEOUT_SECONDS = 30
MIN_TIMEOUT_SECONDS = 5
MAX_TIMEOUT_SECONDS = 120

CONF_LINK_CLIENTS_BY_MAC = "link_clients_by_mac"
DEFAULT_LINK_CLIENTS_BY_MAC = False

CONF_APP_EMAIL = "app_email"
CONF_APP_PASSWORD = "app_password"  # noqa: S105 -- the name of the field
APP_SCAN_INTERVAL_SECONDS = 300

# How long a client or node the router stopped listing keeps its last state.
UNAVAILABLE_GRACE_PERIOD_SECONDS = 600
SPEED_EMA_ALPHA = 0.4

CONNECTION_TYPES: tuple[str, ...] = ("band2_4", "band5", "band6", "wired")
INTERFACES: tuple[str, ...] = ("iot", "mlo", "main")
