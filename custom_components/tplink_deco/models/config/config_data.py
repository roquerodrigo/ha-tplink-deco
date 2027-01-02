"""Data persisted on the config entry."""

from typing import NotRequired, TypedDict


class TpLinkDecoConfigData(TypedDict):
    """
    Data persisted on the config entry, which is what the form asks for.

    Entries of the first releases have only the address and the credentials.
    """

    host: str
    username: str
    password: str
    scan_interval: NotRequired[int]
    timeout: NotRequired[int]
    link_clients_by_mac: NotRequired[bool]
    app_email: NotRequired[str]
    app_password: NotRequired[str]
