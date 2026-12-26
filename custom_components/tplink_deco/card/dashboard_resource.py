"""Dashboard resource of Lovelace."""

from typing import TypedDict


class TpLinkDecoDashboardResource(TypedDict):
    """Dashboard resource, as the resource collection of Lovelace stores it."""

    id: str
    url: str
