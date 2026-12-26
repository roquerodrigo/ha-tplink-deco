from custom_components.tplink_deco.coordinators.last_seen import TpLinkDecoLastSeen


def test_what_returns_starts_a_new_period(freezer):
    seen = TpLinkDecoLastSeen[int](60)
    assert seen.update({"a": 1}) == {"a": 1}
    freezer.tick(50)
    assert seen.update({"a": 2}) == {"a": 2}
    freezer.tick(50)
    assert seen.update({}) == {"a": 2}
    freezer.tick(11)
    assert seen.update({}) == {}
