"""The checklist on drawn shapes: a textbook pattern passes, each spoilt one fails for its reason, a
bearish pattern is its twin upside down, and nothing after bar t is read.

    pytest -q scripts/nl/tests_crypto_engine2/audit/test_checklist.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

NL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NL), str(NL / "data"), str(NL.parents[1])]
from tests_crypto_engine2.audit import checklist as cl  # noqa: E402

U = 0.02                                                      # usual bar range of the drawn coin


def chart(points: list[tuple[int, float]]) -> cl.Chart:
    """Closes on straight lines through (bar, height in usual ranges); every bar U high."""
    k, v = zip(*points, strict=True)
    c = np.interp(np.arange(k[-1] + 1), k, v) * U
    o = np.r_[c[0], c[:-1]]
    pad = np.maximum(U - np.abs(c - o), 0.1 * U) / 2
    return cl.Chart(o, np.maximum(o, c) + pad, np.minimum(o, c) - pad, c, np.ones(len(c)),
                    np.full(len(c), U), len(c) - 1)


def missed(items) -> set:
    return {x.key for x in items if x.needed and not x.met}


W = [(0, 14), (30, 0), (40, 7), (50, 0), (61, 8.5)]
HEAD = [(0, 16), (30, 2), (38, 8), (48, -4), (58, 8), (66, 2), (75, 9.5)]


def test_zigzag_takes_turns_and_ignores_small_swings():
    c = chart([(0, 0), (10, 5), (14, 4), (20, 9), (30, 0), (40, 6)])
    z = cl.zigzag(c.high, c.low, 3 * U)
    assert [s for _, s in z] == [-1, 1, -1, 1]
    assert np.abs(np.array([k for k, _ in z]) - [0, 20, 30, 40]).max() <= 1


def test_double_bottom():
    assert cl.verdict(cl.double(chart(W), 30, 40, 50)) == "valid"
    uneven = chart([(0, 14), (30, 0), (40, 7), (50, 3.5), (61, 8.5)])
    assert "two lows on one level" in missed(cl.double(uneven, 30, 40, 50))
    rising = chart([(0, -14), (30, 0), (40, 7), (50, 0), (61, 8.5)])
    assert "prior trend" in missed(cl.double(rising, 30, 40, 50))
    small = chart([(k, v / 4) for k, v in W])
    assert "height against noise" in missed(cl.double(small, 30, 40, 50))


def test_head_and_shoulders():
    good = cl.shoulders(chart(HEAD), 30, 38, 48, 58, 66)
    assert cl.verdict(good) == "valid", missed(good)
    flat = chart([(0, 16), (30, 2), (38, 8), (48, 1.5), (58, 8), (66, 2), (75, 9.5)])
    assert "head stands out" in missed(cl.shoulders(flat, 30, 38, 48, 58, 66))
    lone = chart([(0, 16), (30, 2), (38, 8), (48, -4), (58, 8), (66, 6.6), (75, 9.5)])
    assert {"both shoulders are swings", "shoulders alike"} & missed(cl.shoulders(lone, 30, 38, 48,
                                                                                 58, 66))
    before_break = chart([*HEAD[:-1], (72, 6)])
    assert "close beyond the neckline" in missed(cl.shoulders(before_break, 30, 38, 48, 58, 66))


def test_channel_needs_swings_between_its_lines():
    down = [(0, 5), (20, 20), (26, 13), (32, 17), (38, 10), (44, 14), (50, 7), (56, 11), (62, 4),
            (70, 10)]
    c = chart(down)
    a, n, slope = 20, c.t - 20, -0.25 * U
    top, low = c.high[20], c.low[26] - 6 * slope
    good = cl.band(c, "channel", n, top, slope, low, slope)
    assert cl.verdict(good) == "valid", missed(good)
    run = chart([(0, 5), (20, 20), (62, -1), (70, 8)])
    got = missed(cl.band(run, "channel", n, run.high[a], slope, run.high[a] - 7 * U, slope))
    assert "price swings from side to side" in got


def test_a_twin_is_the_same_upside_down():
    c = chart(HEAD)
    up = cl.Chart(-c.open, -c.low, -c.high, -c.close, c.volume, c.span, c.t)
    a, b = (cl.shoulders(x, 30, 38, 48, 58, 66) for x in (c, up.turned()))
    assert [x.margin for x in a] == [x.margin for x in b]


class Table:
    """What ``cut`` asks of a panel."""

    def __init__(self, n: int, later: float):
        rng = np.random.default_rng(1)
        c = np.cumsum(rng.normal(0, 0.01, (n, 1)), axis=0)
        c[400:] += later
        self.logs = (c, c + 0.01, c - 0.01, c)
        self.x = {"quote": np.ones((n, 1)), "close": np.exp(c), "span": np.full((n, 1), 0.02)}

    def get(self, k):
        return self.x[k]


@pytest.mark.parametrize("t", [300, 399])
def test_nothing_after_the_bar_is_read(t):
    one, two = (cl.cut(Table(500, later), t, 0)[0] for later in (0.0, 3.0))
    assert one.t == len(one.close) - 1
    for k in ("open", "high", "low", "close", "volume", "span"):
        assert np.array_equal(getattr(one, k), getattr(two, k))


def test_verdict_and_score():
    met, near, bad = cl.least("a", 2, 1), cl.least("b", 0.8, 1), cl.most("c", 9, 1)
    assert [cl.verdict(x) for x in ([met], [met, near], [met, bad])] == ["valid", "borderline",
                                                                        "not"]
    assert cl.score([met]) == 1 and 0 < cl.score([met, bad]) < 1
    assert cl.verdict([met, cl.most("usual", 9, 1, False)]) == "valid"
