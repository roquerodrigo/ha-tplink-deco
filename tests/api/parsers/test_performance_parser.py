from custom_components.tplink_deco.api.parsers import parse_performance

from ...factories import make_performance


def test_the_fractions_become_percentages():
    performance = parse_performance(make_performance(cpu=0.1234, memory=0.65))
    assert performance.cpu_percent == 12.3
    assert performance.memory_percent == 65.0
