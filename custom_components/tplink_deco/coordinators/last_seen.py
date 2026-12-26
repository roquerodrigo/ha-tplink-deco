"""Memory of what the router listed a short while ago."""

import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping


class TpLinkDecoLastSeen[Item]:
    """
    Keep the items the router stops listing for a grace period.

    A phone that puts its Wi-Fi to sleep leaves the list for a moment. Within the
    period it stays with the last state that was seen.
    """

    def __init__(self, grace_period: float) -> None:
        """Initialize with the grace period, in seconds, and nothing seen."""
        self._grace_period = grace_period
        self._seen: dict[str, tuple[Item, float]] = {}

    def update(self, listed: Mapping[str, Item]) -> dict[str, Item]:
        """Take in what is listed now and return it with what left recently."""
        now = time.monotonic()
        self._seen = {
            key: (item, seen_at)
            for key, (item, seen_at) in self._seen.items()
            if now - seen_at <= self._grace_period
        } | {key: (item, now) for key, item in listed.items()}
        return {key: item for key, (item, _) in self._seen.items()}
