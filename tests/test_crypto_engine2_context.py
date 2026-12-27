"""What surrounds a pattern (impulse, trend, class, gauge, zones), on made-up series only.

First: nothing in a context record may change when later bars are cut off or altered. Then: drawn
impulses, pushes and zones are measured as they were drawn.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

NL = Path(__file__).resolve().parents[1] / "scripts" / "nl"
sys.path.insert(0, str(NL))
from tests_crypto_engine2 import context as cx  # noqa: E402
from tests_crypto_engine2 import detect2 as d2  # noqa: E402
from tests_crypto_engine2 import made_up as mu  # noqa: E402


def tape(s: d2.Series, seed: int = 0) -> cx.Tape:
    """Bought volume that leans with the bar, as in truth, and a last quarter of its own."""
    rng = np.random.default_rng(seed)
    q = s.volume * np.exp(s.close)
    move = np.r_[0.0, np.diff(s.close)] / 0.02
    share = 0.5 + 0.1 * np.tanh(move) + rng.normal(0, 0.03, len(q))
    return cx.Tape(s, q, q * np.clip(share, 0, 1), rng.normal(0, 0.1, len(q)))


def changed(t: cx.Tape, k: int) -> cx.Tape:
    """The same tape up to bar k; after it other prices, volumes and buyers."""
    s, q, b, late = mu.other_future(t.s, k), t.quote.copy(), t.buy.copy(), t.late.copy()
    q[k + 1:] *= 7
    b[k + 1:], late[k + 1:] = 0.0, 1.0
    return cx.Tape(s, q, b, late)


def same(a, b) -> bool:
    return repr(a) == repr(b)


# ------------------------------------------------------------------------------------- look-ahead
@pytest.mark.parametrize("seed", range(3))
def test_no_field_of_the_context_changes_with_the_future(seed):
    t = tape(mu.walk(900, seed, fat=bool(seed % 2)), seed)
    calls = d2.scan(t.s, forming=True)
    assert len(calls) > 8
    some = [c for c in calls if c.t < 840][:: max(1, len(calls) // 12)]
    kinds = set()
    for c in some:
        whole = cx.of_call(t, c)
        kinds.add(c.complete)
        assert whole["gauge"].keys() >= {"pressure", "divergence", "absorption", "last_push"}
        for other in (cx.first(t, c.t + 1), cx.first(t, c.t + 51), changed(t, c.t)):
            assert same(cx.of_call(other, c), whole)
        # the bar that decides says nothing about itself either
        assert same(cx.of_call(changed(t, c.t - 1), c), whole)
    assert kinds == {True, False}


def test_the_look_ahead_test_would_catch_a_field_that_peeks(monkeypatch):
    honest = cx.Tape.pressure
    monkeypatch.setattr(cx.Tape, "pressure", lambda self, a, b: honest(
        self, a, min(b + 3, len(self.s) - 1)))
    t = tape(mu.walk(700, 5), 5)
    calls = [c for c in d2.scan(t.s) if c.t < 640]
    assert calls and any(not same(cx.of_call(changed(t, c.t), c), cx.of_call(t, c))
                         for c in calls)


def test_the_events_of_the_direction_table_know_the_past_only():
    from tests_crypto_engine2 import direction as dr

    t = tape(mu.walk(700, 11), 11)
    keep = [k for k in ("n", "range", "size", "loud", "way", "name", "expects", "strong", "back")]

    def seen(x, until):
        use = np.ones(len(x.s), dtype=bool)
        events, pauses = dr.look(x, use, 1, 3)
        return [[(r["t"], *(r.get(k) for k in keep)) for r in rows if r["t"] <= until]
                for rows in (events, pauses)]
    want = seen(t, 420)
    assert want[0] and want[1]
    assert seen(cx.first(t, 422), 420) == want
    assert seen(cx.first(t, 471), 420) == want
    assert seen(changed(t, 420), 420) == want


# ------------------------------------------------------------------------------------ measurement
def triangle(way: int, pole: float, seed: int = 0) -> d2.Series:
    """A symmetrical triangle after a run of ``pole`` usual ranges upward (1) or downward (-1)."""
    p = [(0, -pole), (15, 10), (24, 0), (33, 8.5), (41, 1.8), (49, 7), (55, 3.4), (62, 8.5)]
    return mu.chart([(k, way * v) for k, v in p], seed)


@pytest.mark.parametrize("way", (1, -1))
def test_the_impulse_before_a_triangle_is_found_with_its_volume(way):
    s = triangle(way, 14)
    volume = s.volume.copy()
    volume[mu.LEAD: mu.LEAD + 16] = 4.0
    s = d2.Series.of(s.open, s.high, s.low, s.close, volume, logs=True)
    q = volume * np.exp(s.close)
    share = np.full(len(q), 0.5)
    share[mu.LEAD: mu.LEAD + 16] += 0.2 * way
    t = cx.Tape(s, q, q * share)
    call = next(c for c in d2.scan(s) if c.name == "symmetrical_triangle")
    r = cx.of_call(t, call)
    i = r["impulse"]
    assert i["way"] == way and 20 < i["size"] < 28 and i["volume"] > 2.5 and i["push"] > 0.3
    assert r["strong"] and r["class"] == "continuation" and r["expects"] == way
    assert r["agrees"] is (call.side == way)
    assert r["volume"] < 0.5                                   # the triangle is quieter
    assert r["gauge"].get("last_push") is None                 # not known for this tape


def test_a_leg_ends_where_more_than_half_was_given_back():
    #        rise of 9, back by 8, then the leg itself of 10 with a dip of 3
    s = mu.chart([(0, 0), (10, 9), (18, 1), (26, 7), (30, 4), (40, 11), (50, 9)])
    e = mu.LEAD + 38 + int(np.argmax(s.high[mu.LEAD + 38: mu.LEAD + 43]))
    q = cx.leg(s, e, 1, len(s) - 1)
    assert abs(q["start"] - (mu.LEAD + 18)) <= 2 and 9 < q["size"] < 13
    assert 0 < q["retraced"] < 0.45
    down = d2.Series.of(-s.open, -s.low, -s.high, -s.close, s.volume, logs=True)
    p = cx.leg(down, e, -1, len(s) - 1)
    assert (p["start"], p["size"], p["retraced"]) == (q["start"], q["size"], q["retraced"])


def test_the_class_and_the_side_follow_the_textbooks():
    book = cx.textbook
    assert book("symmetrical_triangle", -1, True) == ("continuation", -1)
    assert book("symmetrical_triangle", -1, False) == ("undecided", 0)
    assert book("rectangle", 1, True) == ("continuation", 1)
    assert book("bear_flag", -1, True) == ("continuation", -1)
    assert book("ascending_triangle", 1, True) == ("continuation", 1)
    assert book("ascending_triangle", -1, True) == ("reversal", 1)
    assert book("rising_wedge", 1, True) == ("reversal", -1)
    assert book("rising_wedge", -1, True) == ("continuation", -1)
    assert book("channel_up", -1, True) == ("continuation", -1)      # a large bear flag
    assert book("channel_up", 1, True) == ("trend", 1)
    assert book("head_shoulders", 1, True) == ("reversal", -1)
    assert book("double_bottom", -1, False) == ("reversal", 1)
    assert book("cup", 1, True) == ("continuation", 1)
    for name in d2.KINDS:
        for way in (1, -1):
            for strong in (True, False):
                kind, side = book(name, way, strong)
                assert kind in ("continuation", "reversal", "trend", "undecided")
                assert side in (-1, 0, 1)


def test_the_trend_is_read_from_the_mean_and_the_large_swings():
    s = mu.chart([(0, 0), (20, 14), (30, 8), (50, 24), (60, 17), (85, 38)])
    assert cx.trend(s, len(s) - 1)["trend"] == 1
    down = d2.Series.of(-s.open, -s.low, -s.high, -s.close, s.volume, logs=True)
    assert cx.trend(down, len(s) - 1)["trend"] == -1
    assert cx.trend(s, 50)["trend"] == 0                       # too young


def test_the_gauge_points_to_those_who_push():
    s = mu.walk(700, 21)
    q = s.volume * np.exp(s.close)
    got = {}
    for name, lean in (("bought", 0.1), ("sold", -0.1)):
        share = 0.5 + 0.02 * np.sin(np.arange(700))
        share[660:] += lean
        got[name] = cx.gauge(cx.Tape(s, q, q * share, 2 * share - 1), 660, 699)
    assert got["bought"]["pressure"] == 100 and got["sold"]["pressure"] == -100
    assert got["bought"]["last_push"] > 90 and got["sold"]["last_push"] < -90
    assert got["bought"]["gauge"] > got["sold"]["gauge"] + 50
    assert cx.gauge(cx.Tape(s, q, q / 2), 100, 139)["gauge"] is None      # too little past


def test_absorption_is_selling_at_the_edge_that_does_not_move_the_price():
    rng = np.random.default_rng(3)
    n = 400
    flow = rng.normal(0, 0.1, n)
    r = 0.05 * flow + rng.normal(0, 0.001, n)
    flow[380:] = -0.15                                         # heavy selling ...
    r[380:] = rng.normal(0, 0.001, 20)                         # ... and the price stands
    c = np.cumsum(r)
    o = np.r_[0.0, c[:-1]]
    s = d2.Series.of(o, np.maximum(o, c) + 0.004, np.minimum(o, c) - 0.004, c, np.ones(n),
                     logs=True)
    q = np.ones(n)
    t = cx.Tape(s, q, q * (1 + flow) / 2)
    assert cx.gauge(t, 380, 399)["absorption"] > 80 > -80 > cx.gauge(t, 380, 399)["pressure"]


def test_a_level_that_turned_the_price_often_is_a_strong_zone():
    p = [(0, 0)]
    for k in range(6):
        p += [(8 + 16 * k, 10 if k < 5 else 10.1), (16 + 16 * k, 2 + 1.3 * (k % 3))]
    s = mu.chart(p, noise=0.05)
    z = cx.zones(s, len(s) - 1)
    top = max(s.high[mu.LEAD + 4: mu.LEAD + 90])
    best = z[0]
    assert abs(best["mid"] - top) < 1.2 * mu.U and best["turns"] >= 4 and best["strength"] > 95
    assert all(abs(a["mid"] - b["mid"]) > 1.4 * s.unit[-1] for a in z for b in z if a is not b)
    assert [q["strength"] for q in z] == sorted((q["strength"] for q in z), reverse=True)
