"""Tests on made-up data only: one hand-made series per rule, look-ahead of every known table and
input, leakage into the fits, the pictures, planted effects, locked years."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

torch = pytest.importorskip("torch")
ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from tests_x_rs_short_map import data as sister  # noqa: E402
from tests_x_rs_short_map.settings import CONFIG as SISTER  # noqa: E402

from tests_chart_patterns import (  # noqa: E402
    data,
    explain,
    fake,
    levels,
    library,
    models,
    patterns,
    pictures,
    run_patterns,
    study,
    walk,
)
from tests_chart_patterns import evaluate as pe  # noqa: E402
from tests_chart_patterns import targets as tg  # noqa: E402
from tests_chart_patterns.settings import CONFIG  # noqa: E402

pytestmark = pytest.mark.filterwarnings("ignore::RuntimeWarning")
CPU = torch.device("cpu")
K = data.K


@pytest.fixture(autouse=True)
def no_register(monkeypatch):
    from bench import engine, registry

    def never(*a, **k):
        raise AssertionError("a registry row was written")
    monkeypatch.setattr(engine, "record_run", never)
    monkeypatch.setattr(registry, "record_run", never)
    monkeypatch.setattr(registry, "record_many", never)


# ------------------------------------------------------------------------------ hand-made series
def bars(close, wide=0.004, volume=None, open_=None, high=None, low=None, raw=None) -> data.Bars:
    """One stock: open at the close before unless given, a small shadow on both sides."""
    c = np.asarray(close, dtype=float)
    o = np.r_[c[0], c[:-1]] if open_ is None else np.asarray(open_, dtype=float)
    h = np.maximum(o, c) * (1 + wide) if high is None else np.asarray(high, dtype=float)
    lo = np.minimum(o, c) * (1 - wide) if low is None else np.asarray(low, dtype=float)
    v = np.full(len(c), 1000.0) if volume is None else np.asarray(volume, dtype=float)
    r = c if raw is None else np.asarray(raw, dtype=float)
    days = pd.bdate_range("2017-01-02", periods=len(c))
    return data.Bars(days, *(x[:, None] for x in (o, h, lo, c, v, r)))


def zigzag(*points):
    """Straight lines through (sessions, price)."""
    out = [points[0][1]]
    for n, p in points[1:]:
        out += list(np.linspace(out[-1], p, n + 1)[1:])
    return np.array(out)


def fires(table, t=-1) -> bool:
    return bool(table[t, 0])


def noisy(n, level=50.0, size=0.02, seed=0):
    return level * np.exp(np.random.default_rng(seed).normal(0, size, n))


def test_base():
    calm = 50 + 0.2 * np.sin(np.arange(25))
    c = np.r_[noisy(200), calm, 51.5]
    assert fires(patterns.base(bars(c)))
    assert not fires(patterns.base(bars(np.r_[c[:-1], 50.1])))             # no breakout
    wild = np.r_[50 + 0.2 * np.sin(np.arange(200)), noisy(25, seed=1), 60.0]
    assert not fires(patterns.base(bars(wild)))                            # the range is not tight


def flag_series(give_back=0.2, slope=-1):
    calm = 50 + 0.3 * np.sin(np.arange(90))
    pole = np.linspace(calm[-1], 62, 10)
    drop = 12 * give_back
    body = np.linspace(61.5, 62 - drop, 8) if slope < 0 else np.linspace(62 - drop, 61.5, 8)
    return np.r_[calm, pole, body, 62.6]


def test_flag():
    b = bars(flag_series())
    assert fires(patterns.flag(b))
    a = patterns.anchors(b, "flag", len(b.close) - 1, 0)
    assert a["top"] == 99 and a["foot"] < a["top"] < a["flag low"] < a["signal"]
    assert not fires(patterns.flag(bars(flag_series(give_back=0.8))))       # gives back too much
    assert not fires(patterns.flag(bars(flag_series(slope=1))))             # slopes up
    assert not fires(patterns.flag(bars(np.r_[flag_series()[:90], np.linspace(50, 52, 10),
                                              np.linspace(51.9, 51.5, 8), 51.95])))   # no pole


def cup_series(depth=0.22, vee=False, handle=0.05):
    up = zigzag((0, 70), (80, 75), (50, 100))
    x = np.linspace(-1, 1, 71)[1:]
    path = np.abs(x) if vee else np.abs(x) ** 3
    bowl = 100 * (1 - depth) + 100 * depth * path
    dip = 100 * (1 - handle * np.sin(np.linspace(0.3, np.pi - 0.3, 9)))
    return np.r_[np.full(30, 70.0), up, bowl, dip, 100.2]


def test_cup():
    b = bars(cup_series(), wide=0.001)
    assert fires(patterns.cup(b))
    a = patterns.anchors(b, "cup", len(b.close) - 1, 0)
    assert a["left rim"] < a["bottom"] < a["right rim"] < a["signal"]
    assert a["right rim"] - a["left rim"] == pytest.approx(70, abs=2)
    assert not fires(patterns.cup(bars(cup_series(vee=True), wide=0.001)))     # a V, not a bowl
    assert not fires(patterns.cup(bars(cup_series(depth=0.06), wide=0.001)))   # too shallow
    assert not fires(patterns.cup(bars(cup_series(handle=0.15), wide=0.001)))  # handle too deep


def bottom_series(second=80.0, last=91.5):
    return np.r_[np.full(30, 100.0), zigzag((0, 100), (20, 80), (12, 90), (12, second), (10, 89.5)),
                 last]


def test_double_bottom():
    b = bars(bottom_series())
    assert fires(patterns.by_turning_points(b)["double_bottom"])
    a = patterns.anchors(b, "double_bottom", len(b.close) - 1, 0)
    assert (a["neck"] - a["first low"], a["second low"] - a["first low"]) == \
        (pytest.approx(12, abs=1), pytest.approx(24, abs=1))
    assert not fires(patterns.by_turning_points(bars(bottom_series(second=75)))["double_bottom"])
    assert not fires(patterns.by_turning_points(bars(bottom_series(last=89.8)))["double_bottom"])


def triangle_series(low2=96.0, last=101.5):
    return np.r_[np.full(40, 88.0), zigzag((0, 88), (10, 100), (8, 92), (8, 100), (6, low2),
                                           (5, 99.5)), last]


def test_triangle():
    b = bars(triangle_series(), wide=0.002)
    assert fires(patterns.by_turning_points(b)["triangle"])
    a = patterns.anchors(b, "triangle", len(b.close) - 1, 0)
    assert a["first high"] < a["first low"] < a["second high"] < a["second low"] < a["signal"]
    off = bars(triangle_series(low2=91.0), wide=0.002)       # the lows do not rise
    assert not fires(patterns.by_turning_points(off)["triangle"])


def test_reversal_candles():
    c = np.r_[np.full(40, 100.0), np.linspace(99, 85, 15)]
    o = np.r_[c[0], c[:-1]]
    h, lo = np.maximum(o, c) * 1.004, np.minimum(o, c) * 0.996
    ham = bars(np.r_[c, 85.2], open_=np.r_[o, 85.0], high=np.r_[h, 85.3], low=np.r_[lo, 82.0])
    got = patterns.candles(ham)
    assert fires(got["hammer"]) and not fires(got["engulfing"])
    eng = bars(np.r_[c, 87.0], open_=np.r_[o, 84.8], high=np.r_[h, 87.2], low=np.r_[lo, 84.0])
    got = patterns.candles(eng)
    assert fires(got["engulfing"]) and not fires(got["hammer"])
    flat = np.full(55, 85.0)                                                   # no decline before
    calm = bars(np.r_[flat, 85.2], open_=np.r_[flat, 85.0], high=np.r_[flat * 1.004, 85.3],
                low=np.r_[flat * 0.996, 82.0])
    assert not fires(patterns.candles(calm)["hammer"])


# ---------------------------------------------------------------- the library, one test per pattern
def mirrored(b):
    """The same chart upside down: prices x become 2500 / x."""
    f = 2500.0
    return data.Bars(b.days, f / b.open, f / b.low, f / b.high, f / b.close, b.volume, f / b.raw)


def shape_fires(b, name):
    """The rule fires on the last day, its anchors are in order and its bearish twin (if any) fires
    on the mirrored chart and not on this one."""
    got = library.detect(b)
    if not fires(got[name]):
        return False
    a = library.anchors(b, name, len(b.close) - 1, 0)
    assert a["signal"] == len(b.close) - 1 and max(a.values()) == a["signal"] and min(
        a.values()) >= 0
    twin = {v: k for k, v in library.TWINS.items()}.get(name)
    if twin:
        m = mirrored(b)
        assert fires(library.detect(m)[twin]) and not fires(got[twin]), twin
        assert sorted(library.anchors(m, twin, len(b.close) - 1, 0).values()) == sorted(a.values())
    return True


def test_triple_bottom_and_top():
    def series(third=80.0, last=90.5):
        return bars(np.r_[np.full(30, 100.0), zigzag((0, 100), (8, 80), (7, 89), (7, 80.5), (7, 89),
                                                    (7, third), (6, 88)), last])
    assert shape_fires(series(), "triple_bottom")
    assert not shape_fires(series(third=73.0), "triple_bottom")               # a new low
    assert not shape_fires(series(last=88.5), "triple_bottom")                # neck not broken


def test_head_and_shoulders_and_inverse():
    def series(head=74.0, last=90.5):
        return bars(np.r_[np.full(30, 100.0), zigzag((0, 100), (8, 82), (6, 89), (8, head), (8, 89),
                                                    (6, 82.5), (5, 88)), last])
    assert shape_fires(series(), "inverse_head_shoulders")
    assert not shape_fires(series(head=81.8), "inverse_head_shoulders")       # no head
    assert not shape_fires(series(last=88.5), "inverse_head_shoulders")


@pytest.mark.parametrize(("twin", "series"), [
    ("double_top", lambda: bottom_series()), ("descending_triangle", lambda: triangle_series()),
    ("bear_flag", lambda: flag_series())])
def test_twins_of_the_tested_shapes(twin, series):
    up = bars(series(), wide=0.002)
    down = mirrored(up)
    assert fires(library.detect(down)[twin]) and not fires(library.detect(up)[twin])
    a = library.anchors(down, twin, len(down.close) - 1, 0)
    assert len(a) >= 4 and max(a.values()) == a["signal"]


def test_rounding_bottom():
    bowl = 85 + 15 * np.linspace(-1, 1, 45) ** 2
    assert shape_fires(bars(np.r_[np.full(30, 100.0), bowl, 101.5]), "rounding_bottom")
    line = np.linspace(85, 100, 45)
    assert not shape_fires(bars(np.r_[np.full(30, 85.0), line, 101.5]), "rounding_bottom")
    assert not shape_fires(bars(np.r_[np.full(30, 100.0), bowl, 99.0]), "rounding_bottom")


def test_pennant():
    calm = 50 + 0.3 * np.sin(np.arange(90))
    body = 61.2 + np.array([-1.2, 1.0, -1.0, 0.8, -0.8, 0.6, -0.6, 0.4, -0.3])
    b = bars(np.r_[calm, np.linspace(calm[-1], 62.5, 10), body, 63.5], wide=0.001)
    assert shape_fires(b, "pennant")
    wider = 61.2 + np.array([-0.2, 0.2, -0.4, 0.5, -0.7, 0.8, -1.0, 1.2, -1.2])
    b = bars(np.r_[calm, np.linspace(calm[-1], 62.5, 10), wider, 63.5], wide=0.001)
    assert not shape_fires(b, "pennant")


def between(upper, lower, last, n=40, turn=5):
    """A path that swings between two straight lines (first and last value of each)."""
    u, d = np.linspace(*upper, n), np.linspace(*lower, n)
    k = np.abs((np.arange(n) / turn) % 2 - 1)
    return bars(np.r_[np.full(30, upper[0]), k * u + (1 - k) * d, last], wide=0.001)


def test_shapes_between_two_lines():
    shapes = {"rectangle": between((105, 105), (97, 97), 107),
              "symmetrical_triangle": between((110, 104), (92, 101), 106),
              "falling_wedge": between((110, 91), (96, 87), 94),
              "channel_down": between((110, 90), (104, 84.5), 94)}
    for name, b in shapes.items():
        assert shape_fires(b, name), name
        for other in set(shapes) - {name}:
            assert not fires(library.detect(b)[other]), (name, other)
        b.close[-1] = b.open[-1] * 0.97                      # falls back into the shape
        assert not fires(library.detect(b)[name]), name


def gap_bars(gap=3.0, volume=2500.0, close=54.0):
    c = np.r_[50 + 0.3 * np.sin(np.arange(60)), close]
    o = np.r_[c[0], c[:-2], c[-2] + gap]
    v = np.r_[np.full(60, 1000.0), volume]
    return bars(c, open_=o, volume=v)


def test_gaps():
    assert shape_fires(gap_bars(), "breakaway_gap")
    assert not shape_fires(gap_bars(volume=1000.0), "breakaway_gap")
    assert not shape_fires(gap_bars(gap=0.0), "breakaway_gap")
    run = np.r_[np.full(50, 50.0), np.linspace(50, 65, 15)]
    c, v = np.r_[run, 65.2], np.r_[np.full(65, 1000.0), 3000.0]
    b = bars(c, open_=np.r_[c[0], c[:-2], 68.0], volume=v)
    assert shape_fires(b, "exhaustion_gap")
    b.close[-1], b.high[-1] = 69.0, 69.2                      # the gap holds
    assert not shape_fires(b, "exhaustion_gap")
    g = gap_bars()
    c, o = np.r_[g.close[:, 0], 54.0, 53.5, 49.9], np.r_[g.open[:, 0], 54.0, 54.0, 53.5]
    b = bars(c, open_=o)
    assert shape_fires(b, "gap_filled")
    assert library.anchors(b, "gap_filled", len(c) - 1, 0)["gap day"] == 60
    assert not fires(library.detect(b)["gap_filled"], -2)
    m = mirrored(b)                                          # a gap down that is filled
    assert fires(library.detect(m)["gap_filled"])


def last_bar(o, h, lo, c, before=None):
    """60 quiet sessions (or ``before``), then the given bars."""
    quiet = np.full(60, 50.0) if before is None else before
    first = bars(quiet, wide=0.01)
    o, h, lo, c = (np.atleast_1d(np.asarray(x, dtype=float)) for x in (o, h, lo, c))
    return bars(np.r_[quiet, c], open_=np.r_[first.open[:, 0], o],
                high=np.r_[first.high[:, 0], h], low=np.r_[first.low[:, 0], lo])


def test_small_candles():
    doji = last_bar(50.0, 51.0, 49.0, 50.05)
    assert shape_fires(doji, "doji") and shape_fires(doji, "outside_bar")
    assert not shape_fires(last_bar(50.0, 51.0, 49.0, 50.9), "doji")
    inside = last_bar(50.0, 50.2, 49.8, 50.1)
    assert shape_fires(inside, "inside_bar") and shape_fires(inside, "narrow_seven")
    assert not shape_fires(doji, "inside_bar") and not shape_fires(doji, "narrow_seven")


def test_stars_and_soldiers():
    fall = np.r_[np.full(45, 100.0), np.linspace(99, 88, 15)]
    star = last_bar([88, 83.8, 84.5], [88.2, 84.4, 87.5], [83.8, 83.2, 84.3], [84, 84.0, 87.2],
                    fall)
    assert shape_fires(star, "morning_star")                 # its twin: evening star
    weak = last_bar([88, 83.8, 84.5], [88.2, 84.4, 85.5], [83.8, 83.2, 84.3], [84, 84.0, 85.2],
                    fall)
    assert not shape_fires(weak, "morning_star")
    three = last_bar([88, 89, 90.5], [89.9, 91.4, 92.9], [87.8, 88.8, 90.2], [89.8, 91.3, 92.8],
                     fall)
    assert shape_fires(three, "three_soldiers")
    assert not shape_fires(last_bar([88, 89, 92.5], [89.9, 91.4, 93.9], [87.8, 88.8, 92.2],
                                    [89.8, 91.3, 93.8], fall), "three_soldiers")      # a gap
    assert not fires(library.detect(last_bar(
        [50, 50.8, 51.6], [51.1, 51.9, 52.7], [49.9, 50.7, 51.5], [51, 51.8, 52.6]))[
            "three_soldiers"])                               # no fall before


def test_twins_of_the_two_candles():
    c = np.r_[np.full(40, 100.0), np.linspace(99, 85, 15)]
    o = np.r_[c[0], c[:-1]]
    h, lo = np.maximum(o, c) * 1.004, np.minimum(o, c) * 0.996
    ham = bars(np.r_[c, 85.2], open_=np.r_[o, 85.0], high=np.r_[h, 85.3], low=np.r_[lo, 82.0])
    eng = bars(np.r_[c, 87.0], open_=np.r_[o, 84.8], high=np.r_[h, 87.2], low=np.r_[lo, 84.0])
    for b, name, other in ((ham, "shooting_star", "bearish_engulfing"),
                           (eng, "bearish_engulfing", "shooting_star")):
        got = library.detect(mirrored(b))
        assert fires(got[name]) and not fires(got[other]) and not fires(library.detect(b)[name])


def test_volume_patterns():
    c = np.r_[np.full(45, 100.0), np.linspace(99, 86, 15), 82.0]
    v = np.r_[np.full(60, 1000.0), 5000.0]
    b = bars(c, volume=v, low=np.r_[np.minimum(c, np.r_[c[0], c[:-1]])[:-1] * 0.996, 76.0])
    assert shape_fires(b, "selling_climax")                  # its twin: buying climax
    assert not shape_fires(bars(c, volume=np.full(61, 1000.0), low=b.low[:, 0]), "selling_climax")
    c = np.r_[np.full(60, 50.0), 52.0]
    v = np.r_[np.full(50, 1000.0), np.full(10, 400.0), 2500.0]
    assert shape_fires(bars(c, volume=v), "quiet_surge")
    assert not shape_fires(bars(c, volume=np.r_[np.full(60, 1000.0), 2500.0]), "quiet_surge")


def test_every_library_pattern_is_named_once():
    r, g = CONFIG["rules"], CONFIG["groups"]
    assert len(r["library"]) == len(set(r["library"])) == 30
    inside = [k for own in g.values() for k in own]
    assert len(inside) == len(set(inside))
    assert set(tg.SHAPES) - set(inside) == {"gap_filled", "doji", "inside_bar", "outside_bar",
                                            "narrow_seven"}
    assert set(inside) - set(tg.SHAPES) == {"in_range"}


def test_volume_and_candle_conditions():
    c = np.r_[np.full(60, 50.0), 52.0]
    v = np.r_[np.full(55, 1000.0), np.full(5, 500.0), 2000.0]
    assert fires(patterns.confirmed_by_volume(bars(c, volume=v)))
    assert not fires(patterns.confirmed_by_volume(bars(c, volume=np.r_[v[:-1], 1100.0])))
    assert not fires(patterns.confirmed_by_volume(bars(c, volume=np.r_[np.full(60, 1e3), 2e3])))
    assert fires(patterns.confirmed_by_candle(bars(c)))
    weak = bars(c, high=np.r_[np.full(60, 50.2), 56.0])                        # closes mid-range
    assert not fires(patterns.confirmed_by_candle(weak))


def test_cool_down():
    hit = np.zeros((40, 1), dtype=bool)
    hit[[3, 5, 13, 14, 30]] = True
    assert list(np.flatnonzero(patterns.cooled(hit)[:, 0])) == [3, 14, 30]


def level_series(last, volume=1000.0, **kw):
    c = np.r_[np.full(30, 90.0), zigzag((0, 90), (8, 100), (8, 92), (8, 100), (8, 92), (8, 100),
                                        (8, 94)), last]
    return bars(c, wide=0.01, volume=np.r_[np.full(len(c) - 1, 1000.0), volume], **kw)


def level_table(b):
    return levels.level_signals(b, levels.zones(b, np.isfinite(b.close)))


def test_break_of_resistance():
    b = level_series(103.0, 1500.0)
    z = levels.zones(b, np.isfinite(b.close))
    side, low, high = z.side[-2, 0], z.low[-2, 0], z.high[-2, 0]
    k = np.flatnonzero(side > 0)
    assert len(k) == 1 and np.exp(low[k[0]]) <= 101.01 <= np.exp(high[k[0]]) + 0.02
    assert fires(level_table(b)["break"])
    assert not fires(level_table(level_series(103.0, 900.0))["break"])         # thin volume
    assert not fires(level_table(level_series(100.5, 1500.0))["break"])        # not through


def test_rejection_and_bounce():
    b = level_series(95.0)
    b.high[-1] = 101.0
    got = level_table(b)
    assert fires(got["rejection"]) and not fires(got["break"])
    c = np.r_[np.full(30, 110.0), zigzag((0, 110), (8, 100), (8, 108), (8, 100), (8, 108),
                                         (8, 100), (8, 104)), 102.6]
    b = bars(c, wide=0.01)
    b.open[-1], b.high[-1], b.low[-1] = 102.4, 102.7, 98.8
    assert fires(level_table(b)["bounce"])
    b.low[-1] = 102.2                                                          # never touched it
    assert not fires(level_table(b)["bounce"])


def with_hours(b, price=None, volume=None):
    """Half-hours at the day's close (or at ``price``), equal volume unless given."""
    p = b.close if price is None else price
    b.h_close = np.repeat(p[:, :, None], K, axis=2).astype(np.float32)
    b.h_high, b.h_low, b.h_first = b.h_close * 1.0001, b.h_close * 0.9999, b.h_close[:, :, 0]
    v = b.volume if volume is None else volume
    b.h_volume = np.repeat(v[:, :, None] / K, K, axis=2).astype(np.float32)
    b.covered = np.isfinite(b.close)
    return b


def test_volume_by_price():
    # 14 sessions at 100, three at 106 earlier on, wide enough days: zone at 100, air, then 106
    c = np.r_[np.full(60, 100.0), np.full(4, 106.0), np.full(16, 100.0), 101.6]
    b = with_hours(bars(c, wide=0.01))
    use = np.isfinite(b.close)
    v = levels.profile(b, use)
    assert v[-2, 0].sum() == pytest.approx(1, abs=1e-5)
    assert v[-2, 0].argmax() in (11, 12)
    got = levels.profile_signals(b, v)
    assert fires(got["leave_zone"]) and fires(got["air_above"])
    b2 = with_hours(bars(np.r_[c[:-1], 100.1], wide=0.01))
    got = levels.profile_signals(b2, levels.profile(b2, use))
    assert not fires(got["leave_zone"]) and not fires(got["air_above"])


def test_round_numbers():
    assert list(levels.round_step(np.array([8.0, 12.0, 30.0, 110.0, 300.0]))) == \
        [0.5, 0.5, 5, 5, 50]
    c = np.r_[np.full(60, 29.5), 30.1]
    v = np.r_[np.full(60, 1000.0), 2000.0]
    got = levels.round_signals(bars(c, volume=v))
    assert fires(got["round_surge"]) and not fires(got["round_quiet"])
    got = levels.round_signals(bars(c))
    assert fires(got["round_quiet"]) and not fires(got["round_surge"])
    split = bars(c, raw=np.r_[np.full(60, 14.75), 30.1])                       # another share basis
    assert not fires(levels.round_signals(split)["round_quiet"])


# ----------------------------------------------------------------------------- range and targets
def test_range_and_exit():
    c = np.r_[noisy(80, 50, 0.02), np.full(25, 50.0) + 0.05 * np.arange(25) % 0.3, 50.0, 50.1, 53.0,
              np.full(40, 53.0)]
    b = bars(c, wide=0.01)
    r = tg.in_range(b)
    t = 80 + 25                                              # a session inside the quiet stretch
    assert r.length[t, 0] >= 20 and r.top[t, 0] <= 50.31
    kind, when = tg.exits(b.close, r)
    assert kind[t, 0] == tg.UP and when[t, 0] == 2
    assert tg.after_exit(b.close, when, kind, 5)[t, 0] == pytest.approx(0)
    assert np.isnan(kind[-21:]).all() and np.isfinite(kind[-22, 0])
    flat = bars(np.full(120, 50.0), wide=0.01)
    assert tg.exits(flat.close, tg.in_range(flat))[0][70, 0] == tg.NONE


def test_no_exit_after_the_last_trade():
    """A stock that stops trading inside its band has no answer, whatever its level does later; an
    exit before the last trade stays one."""
    level = np.r_[np.full(80, 50.0), np.full(40, 40.0)][:, None]
    r = tg.Range(np.full(level.shape, 20), np.full(level.shape, 51.0), np.full(level.shape, 49.0))
    kind, when = tg.exits(level, r, np.array([79]))
    assert np.isnan(kind[59:, 0]).all() and (kind[:58, 0] == tg.NONE).all()
    assert (when == 0).all()
    kind, when = tg.exits(level, r, np.array([85]))
    assert kind[70, 0] == tg.DOWN and when[70, 0] == 10 and np.isnan(kind[86, 0])
    assert (tg.exits(level, r, np.array([120]))[0][60:79, 0] == tg.DOWN).all()


def test_formed_looks_at_the_next_sessions_only():
    hit = np.zeros((40, 1), dtype=bool)
    hit[20] = True
    y = tg.formed(hit, 10)
    assert np.flatnonzero(y[:, 0] == 1).tolist() == list(range(10, 20))
    assert np.isnan(y[-10:]).all() and np.isfinite(y[-11, 0])


# -------------------------------------------------------------------------- look-ahead, leakage
@pytest.fixture(scope="module")
def world():
    return fake.make(5, stocks=60, end="2019-12-31")


def studied(g):
    p = sister.from_panel(g["prices"], g["extra"], g["minutes"])
    return study.prepare(p, g["extra"], g["minutes"], where=CPU)


@pytest.fixture(scope="module")
def prepared(world):
    return studied(world)


def changed_after(g, t):
    """The same world with every price, volume and end after row t different."""
    rng, g = np.random.default_rng(9), copy.deepcopy(g)
    n, m = len(g["prices"]), g["prices"].shape[1] - 1
    f = np.exp(np.cumsum(rng.normal(0, 0.05, (n - t - 1, m)), axis=0))
    g["prices"].iloc[t + 1:, :m] = g["prices"].iloc[t + 1:, :m].to_numpy() * f
    for k in ("open", "high", "low", "raw"):
        g["extra"][k].iloc[t + 1:] = g["extra"][k].iloc[t + 1:].to_numpy() * f
    g["extra"]["dollars"].iloc[t + 1:] *= 3.0
    for k in ("hp", "hh", "hl"):
        g["minutes"][k][t + 1:] *= f[:, :, None].astype(np.float32)
    g["minutes"]["hv"][t + 1:] = g["minutes"]["hv"][t + 1:, :, ::-1] * 2
    e = g["extra"]["ends"]
    late = e["available"] > g["prices"].index[t]
    g["extra"]["ends"] = e[~late]
    return g


READERS = [*run_patterns.MAIN, run_patterns.ENGINE]


def test_nothing_known_at_t_uses_a_later_price(world, prepared):
    s, t = prepared, 700
    o = studied(changed_after(world, t))
    upto = slice(0, t + 1)
    for g in s.groups:
        assert (s.groups[g][upto] == o.groups[g][upto]).all(), g
    assert (s.panel.eligible[upto] == o.panel.eligible[upto]).all()
    for k in s.hits:                                         # detectors, their labels depend on it
        assert (s.hits[k][upto] == o.hits[k][upto]).all(), k
        assert (s.events[k][upto] == o.events[k][upto]).all(), k
    pairs = {"by_volume": (s.by_volume, o.by_volume), "by_candle": (s.by_candle, o.by_candle),
             "zones low": (s.zones.low, o.zones.low), "zones high": (s.zones.high, o.zones.high),
             "zones side": (s.zones.side, o.zones.side), "profile": (s.volume_at, o.volume_at),
             "span": (s.span, o.span), "volatility": (s.vol, o.vol),
             "numbers": (s.world.x, o.world.x), "E0 numbers": (s.world.more, o.world.more),
             "half": (s.world.half, o.world.half), "range": (s.range.length, o.range.length),
             "top": (s.range.top, o.range.top), "bottom": (s.range.bottom, o.range.bottom)}
    for k, (a, b) in pairs.items():
        np.testing.assert_array_equal(a[upto], b[upto], err_msg=k)
    i = np.flatnonzero(s.world.use[t] & s.world.half[t])[:20]
    tt, ii = torch.full((len(i),), t), torch.as_tensor(i)
    for r in READERS:
        for a, b in zip(r.inputs(s.world.tape, tt, ii), r.inputs(o.world.tape, tt, ii),
                        strict=True):
            assert torch.equal(a, b), r.name
        late = torch.full((len(i),), t + 1)                  # the check itself can fail
        if r.kind != "curved":
            assert not all(torch.equal(a, b) for a, b in zip(
                r.inputs(s.world.tape, late, ii), r.inputs(o.world.tape, late, ii), strict=True))


def one_stock(b, i):
    """All tables of a ``Bars`` for one stock."""
    own = {k: (v[:, i: i + 1].copy() if isinstance(v, np.ndarray) else v)
           for k, v in vars(b).items()}
    return data.Bars(**own)


def all_signals(b):
    use = np.isfinite(b.close)
    return study.detect(b, levels.zones(b, use), levels.profile(b, use)) | {
        "by_volume": patterns.confirmed_by_volume(b), "by_candle": patterns.confirmed_by_candle(b)}


def other_future(b, t, rng):
    """Every field after row t replaced by an unrelated path."""
    b = copy.deepcopy(b)
    n = len(b.close) - t - 1
    c = b.close[t, 0] * np.exp(np.cumsum(rng.normal(0, 0.04, n)))[:, None]
    wide = np.exp(np.abs(rng.normal(0, 0.03, (4, n, 1))))
    b.open[t + 1:], b.close[t + 1:], b.raw[t + 1:] = c * wide[2] / wide[3], c, c * 1.7
    b.high[t + 1:] = np.maximum(b.open[t + 1:], c) * wide[0]
    b.low[t + 1:] = np.minimum(b.open[t + 1:], c) / wide[1]
    b.volume[t + 1:] = b.volume[t + 1:] * rng.uniform(0.1, 9, (n, 1))
    for k in ("h_close", "h_high", "h_low"):
        getattr(b, k)[t + 1:] = c[:, :, None] * rng.uniform(0.9, 1.1, (n, 1, K))
    b.h_volume[t + 1:] = rng.uniform(0, 1e6, (n, 1, K))
    b.covered[t + 1:] = rng.random((n, 1)) < 0.5
    return b


def test_no_signal_moves_when_the_future_changes():
    """Property test: the future is replaced right after signal days of every detector and after
    random days; nothing up to that day may change, the signal of the day itself included."""
    g = fake.make(77, stocks=300, end="2019-12-31")
    e = g["extra"]                                           # volume that calms and bursts, as real
    burst = np.exp(np.random.default_rng(4).normal(0, 1.2, e["dollars"].shape))
    e["dollars"] = e["dollars"] * pd.DataFrame(burst).rolling(12, min_periods=1).median().to_numpy()
    e["dollars"].iloc[::17] *= 6.0
    p = sister.from_panel(g["prices"], g["extra"], g["minutes"])
    b, rng = data.bars_of(p, g["extra"], g["minutes"]), np.random.default_rng(3)
    full, early = all_signals(b), 0
    assert set(full) == {*study.SHAPES_AND_LEVELS, "by_volume", "by_candle"}
    n = len(b.close)
    for name, hit in full.items():
        t, i = np.nonzero(hit[: n - 30])
        assert len(t) >= 1, name                             # each detector is really exercised
        k = rng.choice(len(t), min(3, len(t)), replace=False)
        cuts = [*zip(t[k], i[k], strict=True), (int(rng.integers(300, n - 30)), int(i[0]))]
        for a, j in cuts:
            new = all_signals(other_future(one_stock(b, j), a, rng))
            for other, x in new.items():
                assert (x[: a + 1, 0] == full[other][: a + 1, j]).all(), (name, other, a, j)
                early += (x[a + 1, 0] != full[other][a + 1, j])
    assert early > 0                                         # one day later the change is seen


def test_ranks_do_not_know_the_order_of_the_columns():
    x = np.array([[0.0, 0.0, 0.0, 1.0, -1.0, 0.0]])
    r = tg.ranked(x, np.ones(x.shape, dtype=bool))[0]
    assert len({float(v) for v in r[[0, 1, 2, 5]]}) == 1 and r[4] < r[0] < r[3]
    assert float(r.mean()) == pytest.approx(0, abs=1e-6)


def test_pictures_do_not_depend_on_the_height_of_the_level(world, prepared):
    g = copy.deepcopy(world)
    n = g["prices"].shape[1] - 1
    g["prices"].iloc[:, :n] *= 8.0
    for k in ("open", "high", "low"):
        g["extra"][k] *= 8.0
    o, s = studied(g), prepared
    i = np.flatnonzero(s.world.use[700] & s.world.half[700])[:10]
    tt, ii = torch.full((len(i),), 700), torch.as_tensor(i)
    for r in READERS:
        for a, b in zip(r.inputs(s.world.tape, tt, ii), r.inputs(o.world.tape, tt, ii),
                        strict=True):
            assert float((a - b).abs().mean()) < 1e-3, r.name


def test_no_answer_from_the_test_period_reaches_a_fit(prepared):
    w = prepared.world
    for months in (12, 3):
        for a, b in walk.periods(w.days, months):
            fit, check = walk.split(w.y, walk.seen_by("engine", w), prepared.first, a)
            assert w.half[fit.t, fit.i].all() and w.half[check.t, check.i].all()
            assert fit.t.max() < check.t.min() <= check.t.max() < a < b
            for rows, stop in ((fit, check.t.min()), (check, a)):
                last = rows.t[:, None] + tg.REACH[None, :]
                assert (last[np.isfinite(rows.y)] < stop).all()
            for h, c in zip(CONFIG["horizons"], range(3), strict=True):
                gap = a - check.t[np.isfinite(check.y[:, c])].max()
                assert gap >= h + CONFIG["fit"]["gap_extra"]
    assert tg.REACH.max() >= CONFIG["exit"]["cap"] + 10


def test_reach_is_the_true_reach(world, prepared):
    """Changing every price after row t leaves an answer of day d alone exactly while
    d + reach <= t."""
    t = 760
    o = studied(changed_after(world, t))
    for c, name in enumerate(tg.COLUMNS):
        upto = t - tg.REACH[c]
        a, b = (x.world.y[: upto + 1, :, c] for x in (prepared, o))
        np.testing.assert_array_equal(a, b, err_msg=name)


def test_a_fit_is_unchanged_by_later_prices(world, prepared):
    """End to end: the first test year's networks are the same whatever happens after its start."""
    w = prepared.world
    a = walk.periods(w.days, 12)[0][0]
    o = studied(changed_after(world, a - 1)).world
    small = {**CONFIG["calibration"]["readers"], "most_epochs": 1, "rates": [0.001]}
    for r in (run_patterns.MAIN[2], run_patterns.ENGINE):
        x, y = (walk.fit_nets(r, v, prepared.first, a, [1], None, small)[0][1] for v in (w, o))
        for p, q in zip(x.state_dict().values(), y.state_dict().values(), strict=True):
            assert torch.equal(p, q)


def test_a_stopped_run_does_not_repeat_a_finished_fit(prepared, tmp_path, monkeypatch):
    small = {**CONFIG["calibration"]["readers"], "most_epochs": 1, "rates": [0.001, 0.002]}
    r, w, real, done = models.Reader("curved", "curved"), prepared.world, models.train, []

    def learned(shelf, stop=99):
        def train(*a, **k):
            if len(done) == stop:
                raise KeyboardInterrupt
            done.append(a[4:6])
            return real(*a, **k)
        monkeypatch.setattr(models, "train", train)
        return walk.learn(r, w, 12, [1, 2, 3], shelf, small=small, say=lambda *_: None)

    whole = learned(walk.Shelf(None))
    fits = len(done)
    assert fits == 4 * len(whole.nets)                       # two rates, two further seeds
    done.clear()
    with pytest.raises(KeyboardInterrupt):
        learned(walk.Shelf(tmp_path), stop=3)
    again = learned(walk.Shelf(tmp_path))
    assert len(done) == fits                                 # 3 before the stop, the rest after
    np.testing.assert_array_equal(whole.z, again.z)
    assert again.log == whole.log
    assert len(list(tmp_path.iterdir())) == len(whole.nets)  # the single fits are tidied away
    learned(walk.Shelf(tmp_path))
    assert len(done) == fits


def test_the_code_key_covers_what_the_inputs_are_made_of(monkeypatch):
    key = walk.code_key()
    assert "study.py" in walk.FIT_FILES and "run_patterns.py" in walk.CHECK_FILES
    assert walk.code_key(data="another state") != key
    monkeypatch.setitem(SISTER, "floor", {**SISTER["floor"], "price": 6.0})
    assert walk.code_key() != key


def test_run_needs_a_noise_check_and_a_frozen_plan(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "cache_dir", lambda: tmp_path)
    with pytest.raises(SystemExit, match="calibrate"):
        run_patterns.main(["--stage", "run"])
    note = {"passed": True, "code": walk.code_key(walk.CHECK_FILES)}
    run_patterns.write(tmp_path / "calibration.json", note)
    with pytest.raises(SystemExit, match="minute_version"):
        run_patterns.main(["--stage", "run"])
    from bench import guard, prereg

    with pytest.raises(prereg.PreregError):
        guard.dev_panel(run_patterns.ID, data.fetch)


def test_locked_years_are_refused():
    for end in (None, "2022-01-03", "2026-12-11"):
        with pytest.raises(data.LockedDates):
            data.fetch(None, end)
        with pytest.raises(data.LockedDates):
            data.half_hours(end)
        with pytest.raises(data.LockedDates):
            data.build_half_hours([], pd.bdate_range("2020-01-01", periods=2), end)
    with pytest.raises(data.LockedDates):
        data.fetch_large(None, "2017-01-03")
    assert CONFIG["dev_end"] == SISTER["dev_end"]
    assert CONFIG["data_versions"] == SISTER["data_versions"]


# --------------------------------------------------------------------------------- the pictures
def test_picture_by_hand():
    spec = {"days": 3, "price_rows": 11, "gap": 1, "volume_rows": 4}

    def row(*x):
        return torch.tensor([x], dtype=torch.float32)
    nan = float("nan")
    x = pictures.draw(row(2, 4, nan), row(6, 10, nan), row(0, 4, nan), row(5, 8, nan),
                      row(5, 5, 5), row(2, 4, nan), spec)[0, 0].numpy()
    assert x.shape == (16, 9)
    assert x[:11, 1].tolist() == [0] * 4 + [1] * 7           # high 6 to low 0 of the scale 0..10
    assert np.flatnonzero(x[:11, 0]).tolist() == [5, 8]       # average at 5, open tick at 2
    assert np.flatnonzero(x[:11, 5]).tolist() == [2, 5]       # close tick at 8, average at 5
    assert np.flatnonzero(x[:11, 7]).tolist() == [5]          # no bar: only the average
    assert x[12:, [1, 4, 7]].sum(0).tolist() == [2, 4, 0]     # volume bars


def test_networks_have_the_stated_shape(prepared):
    w = prepared.world
    t, i = (torch.as_tensor(v[:4]) for v in np.nonzero(w.use & w.half))
    for r in READERS:
        out = r.net()(*r.inputs(w.tape, t + 0, i))
        assert out.shape == (4, r.outputs) and torch.isfinite(out).all()


# --------------------------------------------------------------------------------- statistics
def test_rule_count_and_planted_base():
    g = fake.make(3, stocks=150, pattern=0.03)
    p = sister.from_panel(g["prices"], g["extra"], g["minutes"])
    s = study.prepare(p, g["extra"], g["minutes"], learn=False)
    t = pe.rule_table(s, runs=1000, draws=1000)
    assert len(t) == 73 and t["test"].is_unique
    assert t["family"].value_counts().to_dict() == {"R1": 21, "R2": 15, "R3": 15, "V": 12, "R4": 6,
                                                    "G": 4}
    assert t.loc[t["sided"] < 0, "test"].tolist() == ["V_rejection_H5", "V_rejection_H10",
                                                      "G_bearish_H10"]
    assert t.set_index("test").loc["R1_base_H5", "passes"]


def test_a_rule_with_too_few_events_in_the_second_reading(prepared, monkeypatch):
    """100 events against the random stock, 99 with a past-month fifth: counted, p = 1."""
    real = pe.tested

    def short(s, rule, reading, *a):
        return {"events": 99, "months": 24, "few": True} if reading == "e2" else real(
            s, rule, reading, *a)
    monkeypatch.setattr(pe, "tested", short)
    t = pe.rule_table(prepared, runs=20, draws=20)
    assert len(t) == 73 and (t["p"] == 1).all() and t["few"].all() and not t["passes"].any()


def test_family_of_eighteen():
    t = pe.family({}, {}, None, None)
    assert len(t) == 18 and not t["in_set"].any() and t["mechanical"].sum() == 5
    assert t["part"].value_counts().to_dict() == {
        "L1": 2, "L2": 2, "L3": 2, "L2 levels": 1, "L3 levels": 1, "E geometry": 1, "E": 2,
        "F continuation": 2, "F reversal": 2, "F range": 2, "F bearish": 1}


def test_without_even_coverage_the_half_hour_models_cannot_pass(prepared):
    sure = {"p": 0.0001, "mean": 1.0}
    three = {k: sure for k in ("top_after_costs", "minus_L0")}
    exit_ = {"better_than_E0": sure, "H5": {"top_after_costs": sure,
                                            "top_minus_all_range_stocks": sure}}
    args = ({k: three for k in ("L1", "L2", "L3")}, {"L2": sure, "L3": sure}, exit_, None)
    assert set(pe.family(*args).query("in_set")["part"]) == {
        "L1", "L2", "L3", "L2 levels", "L3 levels", "E", "E geometry"}
    t = pe.family(*args, excluded=True)
    assert set(t.query("in_set")["part"]) == {"L1", "L2", "L2 levels"} and len(t) == 18
    assert (t.query("not in_set")["note"] == "survivorship not excluded").all()
    s = copy.copy(prepared)
    s.world = copy.copy(prepared.world)
    s.world.half = prepared.world.use.copy()
    even = study.coverage_by_life(s)
    assert not even["excluded"] and even["largest_gap"] == 0
    s.world.half[:, s.panel.end_row < len(s.panel.days)] = False
    assert study.coverage_by_life(s)["excluded"]


def test_half_hour_models_are_compared_where_there_are_half_hours(prepared):
    s, use = prepared, prepared.world.use & prepared.world.half
    f, e = s.readings["f", 5], s.readings["e1c", 5]
    assert np.isnan(e[~use & (np.arange(len(use)) >= s.first)[:, None]]).all()
    t = 700
    i = np.flatnonzero(use[t] & np.isfinite(f[t]) & (s.panel.third[t] == 2))
    assert e[t, i[0]] == pytest.approx(f[t, i[0]] - f[t, i[1:]].mean())
    z = np.random.default_rng(0).normal(size=(*use.shape, len(models.OUTPUTS)))
    a, b = (pe.read_exit(s, s.world, x, z, 50, np.random.default_rng(0)) for x in (
        z, np.where(use[:, :, None], z, 9.0)))              # what is said elsewhere does not count
    assert a["better_than_E0"] == b["better_than_E0"] and a["H5"] == b["H5"]


def test_calm_stocks_are_no_finding_on_random_prices():
    """The trap of the raw rank correlation: with equal means the volatile stock has the lower
    median. The confirmatory difference to L0 must not see it, the neutral reading hardly."""
    raw, neutral, gap = [], [], []
    for seed in range(4):
        g = fake.make(800 + seed, stocks=400, minutes=False)
        p = sister.from_panel(g["prices"], g["extra"])
        s = study.prepare(p, g["extra"], None, learn=False)
        rng = np.random.default_rng(seed)
        calm, noise = -s.vol, rng.normal(size=s.vol.shape)
        got = pe.read_forecast(s, calm + 0.001 * noise, noise, 5, 300, rng, full=False)
        raw.append(got["raw_correlation"]["t"])
        neutral.append(got["correlation"]["t"])
        gap.append(got["minus_L0"]["t"])
    assert np.mean(raw) > 2 and abs(np.mean(neutral)) < 1.2 and abs(np.mean(gap)) < 1.2


def test_foreseeing_a_pattern_does_not_ease_the_price_tests():
    sure = {"p": 0.0001, "mean": 1.0}
    groups = {g: {"better_than_E0": sure} for g in CONFIG["groups"]}
    weak = {"L1": {"minus_L0": {"p": 0.015, "mean": 0.01}}}
    t = pe.family(weak, {}, {"better_than_E0": sure}, {"groups": groups}).set_index("test")
    assert t["in_set"].sum() == 5 and not t.loc["L1_minus_L0", "in_set"]


def test_a_reader_is_judged_on_two_tests_and_never_on_its_own_correlation():
    sure = {"p": 0.0001, "mean": 1.0}
    t = pe.family({"L1": {"correlation": sure, "minus_L0": sure},
                   "L2": {"top_after_costs": sure, "minus_L0": sure}}, {}, None, None)
    assert not t["test"].str.endswith("_correlation").any() and (~t["mechanical"]).sum() == 13
    assert set(t.loc[t["part_passes"], "part"]) == {"L2"}


def test_series_test_on_noise_and_signal():
    rng, month = np.random.default_rng(0), np.repeat(np.arange(36), 4)
    p = [pe.series_test(rng.normal(0, 1, 144), month, 5, 300, rng)["p"] for _ in range(200)]
    assert np.mean(np.array(p) < 0.05) < 0.09
    assert pe.series_test(rng.normal(0.5, 1, 144), month, 5, 300, rng)["p"] < 0.01


def test_scores():
    y = np.array([1, 0, 1, 0, 0.0])
    assert pe.average_precision(np.array([0.9, 0.1, 0.8, 0.3, 0.2]), y) == 1
    assert pe.average_precision(np.array([0.1, 0.9, 0.2, 0.8, 0.7]), y) == pytest.approx(
        (1 / 4 + 2 / 5) / 2)
    perfect = pe.weekly_correlation(np.arange(50.0)[None], np.arange(50.0)[None] ** 3,
                                    np.array([0]))
    assert perfect[0] == pytest.approx(1)


def test_a_learner_finds_the_planted_shape_and_the_numbers_do_less():
    g = fake.make(21, stocks=150, shape=0.02)
    s = studied(g)
    small = {**CONFIG["calibration"]["readers"], "most_epochs": 3, "rates": [0.002]}
    r = models.Reader("daily", "daily")
    f = walk.learn(r, s.world, 12, [1], walk.Shelf(None), small=small, say=lambda *_: None)
    rng = np.random.default_rng(0)
    got = pe.read_forecast(s, f.z[:, :, 0], walk.linear(s.world, 12).z[:, :, 0], 5, 300, rng,
                           full=False)
    assert got["correlation"]["p"] < 0.05 and got["minus_L0"]["mean"] > 0


def test_books_of_a_rule_and_a_model(prepared, tmp_path, monkeypatch):
    """The path that only a passing test takes: planted by hand, no register row."""
    from tests_chart_patterns import books

    s = prepared
    table = pd.DataFrame({"test": ["R1_base_H5", "V_rejection_H5", "R4_candle_adds_H5"],
                          "passes": True})
    rows = walk.test_rows(s.panel.days)
    top = pe.top_mask(s.ret21, rows, s.world.use, 0.1)
    out = books.run(s, table, {"L2": (top, 5)}, 100, None, False, tmp_path)
    assert [x["what"] for x in out] == ["R1_base_H5", "L2"]
    assert out[1]["return"] < out[1]["return_before_costs"]
    assert out[1]["return_double_costs"] < out[1]["return"]

    def again(*a, **k):
        raise AssertionError("a finished book was run a second time")
    monkeypatch.setattr(books, "one_book", again)
    kept = books.run(s, table, {"L2": (top, 5)}, 100, None, False, tmp_path)
    assert kept == run_patterns.plain(out)


def test_register_rows_are_written_once(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from bench import prereg, registry

    rows = []
    monkeypatch.setattr(prereg, "load", lambda _: SimpleNamespace(
        dev_start="2017-01-03", dev_end="2021-12-31", dataset="made up"))
    monkeypatch.setattr(registry, "read", lambda: pd.DataFrame(
        [(run_patterns.ID, registry.params_json(r[0].params)) for r in rows],
        columns=["candidate", "params"]))
    monkeypatch.setattr(registry, "record_many", rows.extend)
    one = {"test": ["a", "b"], "p": 1.0, "mean": 0.0, "e1": 0.0, "passes": False,
           "part_passes": False, "family": "R1", "part": "L1"}
    pd.DataFrame(one).to_csv(tmp_path / "rules.csv")
    pd.DataFrame(one | {"test": ["c", "d"]}).to_csv(tmp_path / "learned.csv")
    assert run_patterns.register(tmp_path, "x") == 4 and len(rows) == 4
    del rows[3]                                              # stopped before the last row
    assert run_patterns.register(tmp_path, "x") == 4 and len(rows) == 4


# -------------------------------------------------------------------------------- explanation
def test_a_record_holds_nothing_later(world, prepared):
    t = 700
    o = studied(changed_after(world, t))
    i = int(np.flatnonzero(prepared.world.use[t] & prepared.world.half[t])[0])
    a, b = (explain.record(s, s.world, t, i, ["sample"]) for s in (prepared, o))
    assert a == b
    assert max(a["daily"]["dates"]) == a["day"] and len(a["daily"]["close"]) == 120
    net = run_patterns.ENGINE.net(CONFIG["calibration"]["readers"])
    x, y = (explain.importance(run_patterns.ENGINE, net, s.world.tape, t, i)
            for s in (prepared, o))
    assert x == y and np.shape(x["half_hours"]) == (10, K) and len(x["daily"]) == 60
    after = explain.later(prepared, prepared.world, t, i)
    assert min(after["dates"]) > a["day"] and len(after["close"]) == 21
    assert len(after["open"]) == len(after["volume"]) == 21 and "in_range" in after["completed"]
    small = explain.thumb(prepared, t, i)
    assert small == explain.thumb(o, t, i) and small["close"][-1] == 1000
    assert {len(v) for v in small.values()} == {120}


def test_when_a_range_forms_and_ends(prepared):
    s, seen = prepared, set()
    t0 = np.flatnonzero(s.panel.days.year == 2018)
    for t in t0[::7]:
        for i in np.flatnonzero(s.world.use[t])[:8]:
            after, inside = explain.later(s, s.world, t, i), s.range.length[t, i] > 0
            if inside:
                assert after["completed"]["in_range"] is None
                assert after["range_ends"] == after["exit"]["day"]
            else:
                assert after["range_ends"] is None
                k = np.flatnonzero(s.range.length[t + 1: t + 22, i] > 0)
                want = str(s.panel.days[t + 1 + k[0]].date()) if len(k) else None
                assert after["completed"]["in_range"] == want
            seen.add(bool(inside))
    assert seen == {True, False}
