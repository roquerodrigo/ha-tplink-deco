"""Performance of the main node."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TpLinkDecoPerformance:
    """Load of the main node."""

    cpu_percent: float
    memory_percent: float
