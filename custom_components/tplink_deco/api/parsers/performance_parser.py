"""Parser of the performance of the router."""

from typing import TYPE_CHECKING

from ...models import TpLinkDecoPerformance

if TYPE_CHECKING:
    from tplink_deco_api import Performance


def parse_performance(performance: Performance) -> TpLinkDecoPerformance:
    """Return the performance, which the router gives as fractions, in percent."""
    return TpLinkDecoPerformance(
        cpu_percent=round(performance.cpu_usage * 100, 1),
        memory_percent=round(performance.mem_usage * 100, 1),
    )
