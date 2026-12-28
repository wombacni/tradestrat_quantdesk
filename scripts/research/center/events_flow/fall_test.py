# ruff: noqa: E501
"""Order and fill of `ef_results_fall_short` on hand-made bars, and the whole path on made-up prices without and with an effect.

Run: QUANTDESK_STORE=... python -m pytest -q scripts/research/center/events_flow/fall_test.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fall_common as f


def bars(rows, tail=True):
    """rows: minute -> (open, high, low, close). With `tail` the stock also trades at 15:55 and 16:00."""
    rows = dict(rows)
    if tail:
        rows |= {385: (95, 95, 95, 95), 390: (95, 95, 95, 95)}
    x = pd.DataFrame([(m, *map(float, v)) for m, v in sorted(rows.items())], columns=["m", "open", "high", "low", "close"])
    return x


FLAT = {m: (99, 99, 99, 99) for m in range(32, 42)}
TEN = {30: (100, 100, 100, 100)}                      # the bar of 10:00 closes at 100: limit 100.01


def test_limit_and_simple_fill():
    r = f.play(bars(TEN | FLAT | {35: (99, 101, 99, 99)}), 90)
    assert round(r["limit"], 6) == 100.01 and r["k"] == 35 and np.isclose(r["ret"], 1 - 90 / 100.01)
    assert np.isclose(r["top"], 101 / 100.01 - 1)


def test_touch_is_no_fill():
    assert not f.play(bars(TEN | FLAT | {35: (99, 100.01, 99, 99)}), 90)["filled"]


def test_one_cent_through_but_under_2bp_is_no_fill():
    assert not f.play(bars(TEN | FLAT | {35: (99, 100.02, 99, 99)}), 90)["filled"]          # 2 bp of 100.01 = 2.0002 cents
    assert not f.play(bars(TEN | FLAT | {35: (99, 100.03, 99, 99)}), 90)["filled"]
    assert f.play(bars(TEN | FLAT | {35: (99, 100.04, 99, 99)}), 90)["filled"]
    low = {30: (20, 20, 20, 20), 33: (20, 20.02, 20, 20)}                                    # one cent is over 2 bp here
    assert f.play(bars(low), 19)["filled"]


def test_limit_between_two_cents_is_tested_at_the_higher_cent():
    b = {30: (20, 20.005, 20, 20.005)}                                                        # limit 20.015, order at 20.02
    assert not f.play(bars(b | {33: (20, 20.026, 20, 20)}), 19)["filled"]
    r = f.play(bars(b | {33: (20, 20.03, 20, 20)}), 19)
    assert r["filled"] and np.isclose(r["limit"], 20.015)


def test_open_above_the_limit_fills_at_the_limit():
    r = f.play(bars(TEN | FLAT | {32: (103, 104, 102, 103)}), 95)
    assert r["k"] == 32 and r["over"] and np.isclose(r["ret"], 1 - 95 / 100.01)


def test_no_trade_at_ten():
    b = {25: (110, 110, 110, 110), 27: (101, 101, 101, 101), 29: (102, 102, 102, 102)}
    r = f.play(bars(b | FLAT | {36: (103, 103, 103, 103)}), 95)
    assert round(r["limit"], 6) == 102.01 and r["k"] == 36


def test_no_trade_from_956_on_is_no_order():
    r = f.play(bars({25: (110, 110, 110, 110)} | {33: (200, 200, 200, 200)}), 95)
    assert np.isnan(r["limit"]) and not r["filled"]


def test_live_minutes():
    assert f.play(bars(TEN | FLAT | {41: (99, 101, 99, 99)}), 95)["k"] == 41                  # last live bar 10:11
    assert not f.play(bars(TEN | FLAT | {31: (99, 105, 99, 99)}), 95)["filled"]               # 10:01
    assert not f.play(bars(TEN | FLAT | {42: (99, 105, 99, 99)}), 95)["filled"]               # 10:12
    assert not f.play(bars({30: (100, 105, 100, 100)} | FLAT), 95)["filled"]                  # 10:00 itself


def test_first_of_several_fills():
    assert f.play(bars(TEN | FLAT | {34: (99, 101, 99, 99), 38: (99, 109, 99, 99)}), 95)["k"] == 34


def test_traded_not_split_adjusted():
    """One cent on 12.00 is 8 bp; on the same price after a later 20 for 1 split it would be 167 bp: the raw bar decides."""
    raw = bars({30: (12, 12, 12, 12), 33: (12, 12.03, 12, 12)}, tail=False)
    adj = raw.assign(**{c: raw[c] / 20 for c in ("open", "high", "low", "close")})
    assert f.play(raw, 11)["filled"] and not f.play(adj, .55)["filled"]


def test_minutes_reads_traded_prices():
    """A split after the cut must not touch the bars: the reader gives the file's prices, whatever the event list says."""
    from quantdesk import minute_store as ms
    if not ms.available(source="alpaca"):
        return
    d = pd.Timestamp("2020-08-28")                                                           # the day before AAPL split 4 for 1
    b = f.minutes("AAPL", [d])
    raw = ms.read_bars("AAPL", d, d, adjusted=False, source="alpaca")
    adj = ms.read_bars("AAPL", d, d, source="alpaca")
    x = b[(b.m >= 0) & (b.m < 390)].close.to_numpy()
    assert np.allclose(x, raw.close) and np.allclose(adj.close * 4, raw.close) and b.date.max() <= f.END


def test_halt_over_the_close():
    b = bars(TEN | FLAT | {35: (99, 101, 99, 99), 379: (90, 90, 90, 90)}, tail=False)         # last trade 15:49
    after = pd.concat([b, bars({410: (120, 121, 119, 120)}, tail=False)])
    nxt = bars({5: (130, 131, 129, 130)}, tail=False)
    r = f.play(after, 90, nxt)
    assert r["late"] and r["exit"] == 120
    r = f.play(b, 90, nxt)
    assert r["late"] and r["exit"] == 130 and np.isclose(r["ret"], 1 - 130 / 100.01)
    assert not f.play(pd.concat([b, bars({380: (90, 90, 90, 90)}, tail=False)]), 88)["late"]


def test_more_than_five_signals_a_day():
    d = pd.Timestamp("2020-01-02")
    c = pd.DataFrame({"date": d, "t": list("ABCDEFG"), "prevc": 100.0, "P_1000": [89, 70, 88, 60, 87, 86, 85.0]})
    assert set(c.t[f.choose(c)]) == {"B", "D", "G", "F", "E"}


def made_up(drift, n=6000, seed=1):
    """Random walks without a trend, six steps and 15 bp a minute, from 10:00 to 16:00; `drift` in bp over the way from 10:02 to the close.
    Returns bp a signal (not filled = 0), and the part of it that arises after the bar of the fill."""
    rng = np.random.default_rng(seed)
    sig = 15e-4 / np.sqrt(6)
    out, after = [], []
    for _ in range(n):
        s = rng.normal(-sig**2 / 2, sig, 361 * 6)
        s[12:] += drift / 1e4 / len(s[12:])
        p = (50 * np.exp(np.cumsum(s))).reshape(-1, 6)
        o = np.r_[50, p[:-1, -1]]
        b = pd.DataFrame({"m": np.arange(30, 391), "open": o, "high": np.maximum(o, p.max(1)), "low": np.minimum(o, p.min(1)), "close": p[:, -1]})
        r = f.play(b, p[-1, -1])
        out.append(r["ret"] if r["filled"] else 0)
        after.append((p[int(r["k"]) - 30, -1] - p[-1, -1]) / r["limit"] if r["filled"] else 0)
    return np.array(out) * 1e4, np.array(after) * 1e4


def test_made_up_prices_without_and_with_an_effect():
    """Without an effect nothing may be earned. A little is lost: the limit stands under a price that has run on in the minute 10:01 and in the
    bar of the fill (first run of this test expected zero and failed at -22 with an error of 7). After that bar the mean must be zero."""
    x, a = made_up(0)
    se = x.std() / np.sqrt(len(x))
    assert -20 < x.mean() < 2 * se and abs(a.mean()) < 3 * a.std() / np.sqrt(len(a))
    y, _ = made_up(-100)
    assert y.mean() > 10 * se and 50 < y.mean() < 100                                         # a planted fall of 100 bp is found
    z, _ = made_up(100)
    assert z.mean() < -10 * se
    print("made up: none", x.mean().round(1), "after the bar", a.mean().round(1), "error", se.round(1), "| fall of 100", y.mean().round(1), "| rise of 100", z.mean().round(1))
