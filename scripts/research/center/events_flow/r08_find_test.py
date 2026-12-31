# ruff: noqa: E501
"""Made-up bars for the finder of events_flow-r08. Run: python -m pytest scripts/research/center/events_flow/r08_find_test.py -q"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r08_find as f

D = pd.Timestamp("2021-05-05")


def day(gap=(), drop=None, size=-.05, skip=()):
    """390 calm minutes at 100; in minute `drop` the price goes by `size`; no trade in the minutes `gap` and `skip`."""
    m = np.array([x for x in range(570, 960) if x not in set(gap) | set(skip)])
    p = np.where(m >= (drop or 9999), 100 * (1 + size), 100.0)
    lo, hi = p.copy(), p.copy()
    if drop:
        k = np.flatnonzero(m == drop)
        lo[k], hi[k] = min(100, 100 * (1 + size)), max(100, 100 * (1 + size))
    return dict(m=m, op=p, hi=hi, lo=lo, cl=p, vo=np.full(len(m), 1000), vw=p)


def found(d, date=D):
    return [h for h in f.holes(date, **d) if f.is_pause(h)]


def test_fall_and_pause():
    h = found(day(range(621, 625), 620))
    assert len(h) == 1 and h[0]["side"] == -1 and h[0]["empty"] == 4 and h[0]["a"] == 620 and h[0]["b"] == 625 and abs(h[0]["dn"] + .05) < 1e-9


def test_rise():
    assert found(day(range(621, 625), 620, .05))[0]["side"] == 1


def test_three_empty_minutes_are_no_pause():
    assert not found(day(range(621, 624), 620))


def test_no_move_no_pause():
    assert not found(day(range(621, 625)))


def test_small_move():
    assert not found(day(range(621, 625), 620, -.03)) and found(day(range(621, 625), 620, -.036))


def test_long_hole_is_news():
    assert not found(day(range(621, 660), 620))


def test_thin_share():
    assert not found(day(range(621, 625), 620, skip=range(571, 960, 3)))


def test_doubled_band():
    d = day(range(576, 580), 575, -.05)
    assert found(d) and not found(d, pd.Timestamp("2019-05-06"))
    assert found(day(range(576, 580), 575, -.08), pd.Timestamp("2019-05-06"))


def test_market_wide_halt():
    assert not found(day(range(777, 791), 776, -.07), pd.Timestamp("2020-03-18"))


def test_two_pauses_in_a_row():
    d = day(list(range(621, 625)) + list(range(626, 630)), 620)
    k = np.flatnonzero(d["m"] == 625)[0]
    for c in ("op", "cl", "hi", "vw"):
        d[c] = d[c].copy()
    d["lo"][k] = 95 * .95
    h = found(d)
    assert len(h) == 2 and h[1]["nth"] == 2


def test_close():
    assert not found(day(range(946, 951), 945, -.10))


def test_future_does_not_matter():
    a, b = day(range(621, 625), 620), day(range(621, 625), 620)
    b["lo"] = np.where(b["m"] > 625, 50.0, b["lo"])
    assert found(a)[0]["dn"] == found(b)[0]["dn"] and found(a)[0]["re_open"] == found(b)[0]["re_open"]
