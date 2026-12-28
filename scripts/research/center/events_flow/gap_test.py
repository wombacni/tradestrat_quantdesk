# ruff: noqa: E501, E731, B023
"""Tests of the program of `ef_gap_auction`: cases with answers worked out by hand, a small made-up store for the readers and the look-ahead test, the
stop before the freeze, and the made-up markets of section 8 of the plan. No real price. `python gap_test.py [hand|store|markets]`, or pytest."""

import contextlib
import json
import os
import sys
import tempfile
from pathlib import Path

import gap_account as acc
import gap_common as g
import gap_controls as gc
import gap_fills as fl
import gap_lead as ld
import gap_load as gl
import gap_made as md
import gap_orders as od
import gap_prints as pr
import gap_run as gr
import gap_show as sh
import gap_stats as st
import numpy as np
import pandas as pd

DAY = pd.Timestamp("2018-06-05")
PLAIN = {"date": DAY, "grp": 1, "ndx": False, "days_old": 1, "last": 100., "div": 0., "atr": .02, "turn": 1e9, "event": False, "false_window": False, "early": False, "rule201": False,
         "pre_927": np.nan, "age_927": 3., "pre_920": np.nan, "age_920": 3., "res_known": False, "other_8k": False,
         "open": 100., "o_min": 570, "o_size": 1e4, "usual": 1e4, "own_vol": 1.2e4, "big_vol": 1.2e4, "big_own": True, "close": 100., "exit_late": False, "raw_open": np.nan, "raw_close": np.nan, "p_gap": np.nan,
         "apart_before": 0., "cross": np.nan, "lex": "NYSE", "res_late": False, "lo2": np.nan, "hi2": np.nan, "vwap": np.nan, "second": np.nan, "exit": np.nan,
         "raw_before": np.nan, "no_data": False, "end_left": np.inf, "end_reason": "none"}


def table(*rows) -> pd.DataFrame:
    """Market table from the differences to a plain stock; what is not said follows from the opening and the close."""
    out = []
    for i, r in enumerate(rows):
        q = PLAIN | {"label": f"MU.{i:03d}"} | r
        q["exit"] = q["exit"] if np.isfinite(q["exit"]) else q["close"]
        for k, v in (("lo2", q["open"] * .999), ("hi2", q["open"] * 1.001), ("vwap", q["open"]), ("second", q["open"]), ("raw_open", q["open"]), ("raw_close", q["close"]),
                     ("p_gap", q["open"] / (q["last"] - q["div"]) - 1)):
            q[k] = q[k] if np.isfinite(q[k]) else v
        out.append(q)
    return pd.DataFrame(out)


def crowd(n=25, **kw) -> list[dict]:
    """Like stocks: opened at the last close, no order."""
    return [{"label": f"MU.like{kw.get('grp', 1)}{i:02d}"} | kw for i in range(n)]


def near(a, b, tol=1e-9):
    assert abs(a - b) <= tol, (a, b)


def rung(c, label):
    return sorted(c[c.label == label].rung)


# ================================================================== by hand: orders

def test_limits_by_hand():
    assert od.limits(100, .02, 1).tolist() == [[98.5, 98., 97.5, 97.]] and od.limits(100, .02, -1).tolist() == [[101.5, 102., 102.5, 103.]]
    # 33.33 x (1 - 0.75 x 0.031) = 32.5551, down to 32.55; 33.33 x 1.02325 = 34.1049, up to 34.11
    near(od.limits(33.33, .031, 1)[0, 0], 32.55)
    near(od.limits(33.33, .031, -1)[0, 0], 34.11)


def test_who_gets_an_order():
    # an order from 0.5625 ATR = 1.125% on: 98.87 is 1.13% down, 98.88 is 1.12%
    x = table({"pre_927": 98.87}, {"pre_927": 98.88}, {"pre_927": 101.13}, {"pre_927": 101.12}, {}, {"pre_927": 98., "last": 4.99, "event": False}, {"pre_927": 98., "turn": 4.9e6},
              {"pre_927": 98., "event": True}, {"pre_927": 98., "false_window": True}, {"pre_927": 98., "early": True}, {"pre_927": 98., "days_old": 6}, {"pre_927": 98., "res_known": True},
              {"pre_927": 102., "rule201": True}, {"pre_927": 98., "rule201": True}, {"pre_927": 59.9, "atr": .1}, {"pre_927": 60.0, "atr": .1},
              {"pre_927": 98., "atr": .0099}, {"pre_927": 98., "atr": .01})
    o = od.orders(x)
    assert dict(zip(o.label, o.side, strict=True)) == {"MU.000": 1, "MU.002": -1, "MU.013": 1, "MU.015": 1, "MU.017": 1}                    # 1% of range is enough, 0.99% is not


def test_dividend():
    # 100 less 1 dollar: 98 is 1.0101% under 99, which is 0.505 ATR: no order; without the dividend it is 1 ATR
    o = od.orders(table({"pre_927": 98., "div": 1.}, {"pre_927": 98.}, {"pre_927": 97.5, "div": 1.}))
    assert set(o.label) == {"MU.001", "MU.002"}
    near(o.set_index("label").lim0["MU.002"], np.floor(99 * .985 * 100) / 100)
    # the gap of the opening is measured from the same price
    near(gc.market(table({"div": 1., "open": 99.})).gap.iloc[0], 0)


def test_more_than_ten_and_ties():
    x = table(*[{"label": f"MU.b{i:02d}", "pre_927": 98. - (i == 7)} for i in range(13)], *[{"label": f"MU.s{i}", "pre_927": 103.} for i in range(3)], *crowd())
    o = od.orders(x)
    q = o[o.side == 1].set_index("label")
    assert len(q) == 13 and q.sent.sum() == 10 and q["rank"]["MU.b07"] == 1 and q["rank"]["MU.b00"] == 2                # the farthest, then alphabetical
    assert not q.sent[["MU.b10", "MU.b11", "MU.b12"]].any() and o[o.side == -1].sent.all()
    # the claim counts all thirteen, the account ten
    x.loc[x.label.str.startswith("MU.b"), ["open", "raw_open", "lo2", "hi2", "p_gap", "vwap", "second"]] = [98.2, 98.2, 98., 98.4, -.018, 98.2, 98.2]
    t = gc.test(x)
    assert t["cases"].label.nunique() == 13
    assert acc.run(t["cases"], t["days"], 25000).n_pos.iloc[0] == 10 and acc.run(t["cases"], t["days"], 25000, 20).n_pos.iloc[0] == 13


def test_price_at_920():
    x = table({"pre_927": 98., "pre_920": 100.}, {"pre_927": 100., "pre_920": 98.})
    assert list(od.orders(x).label) == ["MU.000"] and list(od.orders(x, "920").label) == ["MU.001"]


def test_filings_919_and_921():
    days = pd.DatetimeIndex(["2018-06-01", "2018-06-04", "2018-06-05"])                     # Friday, Monday, Tuesday
    f = pd.DataFrame([("MU.a", "2018-06-05 09:19", True), ("MU.b", "2018-06-05 09:21", True), ("MU.c", "2018-06-04 16:00", True), ("MU.d", "2018-06-04 15:59", True),
                      ("MU.e", "2018-06-02 11:00", True), ("MU.f", "2018-06-05 09:20", True), ("MU.g", "2018-06-05 08:00", False), ("MU.h", "2018-06-05 16:01", True)], columns=["label", "acc", "res"])
    f["acc"] = pd.to_datetime(f.acc)
    r = gl.flags_of_filings(f, pd.DataFrame({"label": ["MU.k"], "date": [days[2]]}), days)
    got = lambda c: {(a, str(b.date())) for a, b in r[r[c] == True][["label", "date"]].itertuples(index=False)}  # noqa: E712
    assert got("res_known") == {("MU.a", "2018-06-05"), ("MU.c", "2018-06-05"), ("MU.e", "2018-06-04"), ("MU.f", "2018-06-05"), ("MU.k", "2018-06-05")}
    assert got("res_late") == {("MU.b", "2018-06-05"), ("MU.d", "2018-06-04")} and got("other_8k") == {("MU.g", "2018-06-05")}


def test_evening_values():
    """ATR, turnover, Rule 201, dividend over a weekend, split, false window from a small panel."""
    cal = pd.bdate_range("2018-01-01", periods=60)
    n = 40
    c = np.full(n, 50.)
    P = {"close": c, "high": c * 1.01, "low": c * .99, "price": c, "volume": np.full(n, 1e5)}
    P["low"] = P["low"].copy()
    P["low"][30], P["low"][32] = 45., 45.01                                                    # exactly 10% under, and a cent more
    P = {k: pd.DataFrame({"MU.a": v}, index=cal[:n]) for k, v in P.items()}
    ev, dv = np.array([cal[36]], "datetime64[ns]"), pd.Series([.5], index=[cal[35]])
    old = g.BLD["universe"]["false_days"]
    g.BLD["universe"]["false_days"] = {"MU.a": cal[20]}
    try:
        w = gl.evening_of("MU.a", pd.DatetimeIndex(cal[[19, 20, 21, 34, 35]]), P, np.array([], "datetime64[ns]"), pd.Series(dtype=float), cal).false_window
        big = gl.evening_of("MU.a", pd.DatetimeIndex(cal[[25, 26]]), P, np.array([], "datetime64[ns]"), pd.Series([2.5, 2.49], index=cal[[25, 26]]), cal).event
    finally:
        g.BLD["universe"]["false_days"] = old
    assert w.tolist() == [False, True, True, True, False] and big.tolist() == [True, False]                       # that day and 14 after; a dividend of 5% counts as special
    d = pd.DatetimeIndex(cal[[12, 13, 14, 19, 20, 29, 31, 33, 35, 36, 37, 45]])
    r = gl.evening_of("MU.a", d, P, ev, dv, cal).set_index("date")
    assert np.isnan(r.atr[cal[13]]) and np.isnan(r.turn[cal[19]]) and r.turn[cal[20]] == 5e6                      # the first range needs a close before it: 14 ranges after 15 sessions
    assert np.isnan(r.atr[cal[14]]) and abs(r.atr[cal[29]] - .02) < 1e-12
    assert r.rule201[cal[31]] and not r.rule201[cal[33]]
    assert r["div"][cal[35]] == .5 and r["div"].sum() == .5 and r.event[cal[36]] and r.event.sum() == 1
    assert r.days_old[cal[45]] == (cal[45] - cal[39]).days > 5


# ================================================================== by hand: prints

def prints(*rows):
    p = pd.DataFrame(rows, columns=["label", "date", "side", "x", "c", "p", "s", "min"])
    p["date"] = pd.to_datetime(p.date)
    return p


def test_official_print():
    """Points 9 and 10: the largest O of any exchange, only without one the largest Q; who sent it lists the stock that day. The close: 6, else M."""
    d1, d2 = "2018-06-04", "2018-06-05"
    p = prints(("MU.a", d1, "o", "N", "O", 10., 500, 570), ("MU.a", d1, "o", "P", "O", 9., 100, 570), ("MU.a", d1, "o", "P", "Q", 9.5, 9000, 570),   # O before Q, however large the Q
               ("MU.b", d1, "o", "P", "Q", 11., 10, 570), ("MU.b", d1, "o", "T", "Q", 12., 900, 571),                                                # no O: the larger Q, the second Nasdaq letter
               ("MU.c", d1, "o", "Q", "O", 20., 100, 570), ("MU.c", d1, "o", "Q", "O", 21., 900, 575),                                               # two of a kind: the larger
               ("MU.d", d1, "o", "N", "O", 30., 100, 570), ("MU.d", d2, "o", "Q", "O", 31., 100, 570),                                               # moved from one exchange to the other over night
               ("MU.e", d1, "o", "N", "O", 40., 100, 570), ("MU.e", d1, "o", "N", "O", 41., 900, 930.5),                                             # the largest came after 15:30: none
               ("MU.f", d1, "o", "N", "O", 50., 900, 930), ("MU.g", d1, "o", "V", "O", 60., 900, 570), ("MU.h", d1, "o", "N", "X", 70., 900, 570),
               ("MU.a", d1, "c", "N", "6", 10.5, 500, 960), ("MU.a", d1, "c", "P", "M", 10.6, 900, 960), ("MU.c", d1, "c", "P", "M", 22., 100, 960), ("MU.c", d1, "c", "Q", "M", 23., 200, 960))
    li = pd.DataFrame([(a, pd.Timestamp(d)) for a, d in (("MU.a", d1), ("MU.b", d1), ("MU.c", d1), ("MU.d", d1), ("MU.d", d2), ("MU.e", d1), ("MU.f", d1), ("MU.g", d1), ("MU.h", d1))], columns=["label", "date"])
    o = pr.official(p, "o", li)
    assert o.open.fillna(-1).tolist() == [10., 12., 21., 30., 31., -1, 50., 60., -1]
    assert o.lex.tolist() == ["NYSE", "NASDAQ", "NASDAQ", "NYSE", "NASDAQ", "none", "NYSE", "V", "none"]
    assert pr.official(p, "c", li).close.fillna(-1).tolist() == [10.5, -1, 23.] + [-1] * 6


def test_usual_size():
    """Median of the last 20 official prints before the day, at least 10, in shares of the day: a split two for one doubles what stood before it."""
    d = pd.bdate_range("2018-01-01", periods=40)
    o = pd.DataFrame({"label": "MU.a", "date": d, "o_size": [100.] * 9 + [300.] + [200.] * 20 + [1e6] * 10})
    v = pr.usual_size(o, pd.DataFrame({"label": [], "date": pd.to_datetime([]), "factor": []})).usual.tolist()
    assert np.isnan(v[:10]).all() and v[10] == 100 and v[30] == 200 and v[39] == 200                     # the day itself never counts; 39: twenty days of which nine are large
    w = pr.usual_size(o, pd.DataFrame({"label": ["MU.a"], "date": [d[12]], "factor": [2.]})).usual.tolist()
    assert w[11] == 100 and w[12] == 200 and w[30] == 200                                                # 100 old shares are 200 new ones


def test_repairs():
    x = table({"o_size": 2500}, {"o_size": 2499}, {"o_size": 1, "usual": np.nan},                        # (i) a quarter is enough; without ten earlier prints not applied
              {"lo2": 100.11, "hi2": 101.}, {"lo2": 100.09, "hi2": 101.},                                # (ii) more than 10 bp outside
              {"p_gap": .031}, {"p_gap": .029}, {"close": 101.2, "raw_close": 100.}, {"close": 100.9, "raw_close": 100.}, {"apart_before": .02},
              {"no_data": True, "open": np.nan, "o_size": np.nan},
              {"o_size": 1e4, "own_vol": 1.1e4, "big_vol": 1e6, "big_own": False},                       # a hundred times as much a minute later: a description, the case stays in
              {"o_size": 1e4, "own_vol": 1e6, "big_vol": 1e6, "big_own": True})
    assert np.flatnonzero(pr.small(x)).tolist() == [1] and np.flatnonzero(pr.later_volume(x)).tolist() == [11]
    m = gc.market(x)
    assert m.attrs["repairs"] == {"no auction data": 1, "print under a quarter of the usual one": 1, "outside the range of its minute and the one before": 1, "raw step and panel step apart": 1,
                                  "official close and daily close apart": 2}
    assert np.flatnonzero(~m.ok).tolist() == [1, 3, 5, 7, 9, 10]


def test_nothing_after_the_print_chooses():
    """Repairs (i) to (iii) do not move when everything after the print's own minute is another day's."""
    x = md.market(5, days=60)
    z = md.noise(x, 3, [*od.MORNING, "open", "o_size", "usual", "lo2", "hi2", "raw_open", "raw_before", "p_gap", "no_data", "apart_before", "lex", "o_min"])
    a, b = pr.repairs(x.assign(base=od.base_price(x))), pr.repairs(z.assign(base=od.base_price(x)))
    assert [k for k in a if (a[k] != b[k]).any()] == ["official close and daily close apart"]


def test_late_minutes():
    """Volumes and prices around an opening at 9:47."""
    b = pd.DataFrame({"date": DAY, "m": [570, 575, 586, 587, 588, 590], "open": [1., 1, 9.9, 10, 10.2, 10.4], "high": [1., 1, 10, 10.1, 10.3, 10.5], "low": [1., 1, 9.8, 9.9, 10.1, 10.3], "vwap": [1., 1, 9.9, 10.02, 10.2, 10.4],
                      "volume": [5, 8, 1, 900, 30, 20]})
    q = pd.DataFrame({"date": [DAY], "o_min": [587]})
    assert gl.volumes(b, q.assign(o_min=575)).big_own.item() and not gl.volumes(b, q.assign(o_min=570)).big_own.item()     # the largest of 9:30 to 9:44
    v, p = gl.volumes(b, q).iloc[0], gl.later_prices(b, q).iloc[0]
    assert (v.own_vol, v.big_vol, v.big_own) == (900, 8, False) and (p.lo2, p.hi2, p.vwap, p.second) == (9.8, 10.1, 10.02, 10.4)                            # not the 10.3 of the minute after


# ================================================================== by hand: fills, exits, lead

def run_cases(*rows, **kw):
    return gc.test(table(*rows, *crowd(**kw)))


def test_fills():
    lo = {"pre_927": 98.}
    t = run_cases(lo | {"open": 98.5}, lo | {"open": 98.49}, lo | {"open": 96.9}, lo | {"open": 98.2, "o_min": 587}, lo | {"open": 98.2, "o_min": 930}, lo | {"open": 98.2, "o_min": 931}, lo | {"open": np.nan, "o_min": np.nan},
                  {"pre_927": 102., "open": 101.5}, {"pre_927": 102., "open": 101.51}, {"pre_927": 102., "open": 102.6})
    c = t["cases"]
    assert [rung(c, f"MU.{i:03d}") for i in range(10)] == [[], [0], [0, 1, 2, 3], [0], [0], [], [], [], [0], [0, 1, 2]]
    assert (c.px == c.label.map(t["x"].set_index("label").open)).all()                                              # always at the official opening


def test_return_and_lead():
    # like stocks: ATR 2%, up 1% = 0.5 ATR. Purchase, ATR 4%: opened 95, closed 97.85 = +3%; like: 0.5 x 4% = 2%; lead 100 bp; cost 7. Short sale up 3%: -300 + 200 = -100
    t = run_cases({"pre_927": 96., "atr": .04, "open": 95., "close": 97.85}, {"pre_927": 104., "atr": .04, "open": 105., "close": 108.15}, close=101.)
    c = t["cases"].drop_duplicates("label").set_index("label")
    near(c["lead"]["MU.000"], 100, 1e-6)
    near(c.net["MU.000"], 93, 1e-6)
    near(c["lead"]["MU.001"], -100, 1e-6)
    assert rung(t["cases"], "MU.000") == [0, 1]                                                                    # limits 97, 96, 95, 94: a print at 95 is no fill of the third
    v = st.days_of(t["cases"], "lead", 1)
    near(v[0][0], 0, 1e-6)


def test_yardstick_rules():
    # 19 near stocks (+1%) and 6 with a wide gap (+4%), none with an order: fewer than 20, so all 25 count; results never do; another list neither
    far = [{"label": f"MU.far{i}", "open": 102., "close": 106.08} for i in range(6)]
    x = table({"pre_927": 96., "open": 97., "close": 97.}, *crowd(19, close=101.), *far, {"label": "MU.res", "res_known": True, "close": 200., "raw_close": 200.}, *crowd(30, grp=2, close=150.))
    t = gc.test(x)
    near(t["yard"]["ru"][ld.key([0], [1])[0]], (19 * .5 + 6 * 2) / 25, 1e-9)
    # over 40% away before the opening, yet opened at the last close: no order and no like stock; one without a pre-market trade is one
    odd = [{"label": f"MU.odd{i}", "pre_927": 150., "close": 120., "raw_close": 120.} for i in range(5)]
    x = table({"pre_927": 96., "open": 97., "close": 97.}, *crowd(20, close=101.), *odd)
    near(gc.test(x)["yard"]["ru"][ld.key([0], [1])[0]], .5, 1e-9)
    x = table({"pre_927": 96., "open": 97., "close": 97.}, *crowd(20, close=101.), *far)
    near(gc.test(x)["yard"]["ru"][ld.key([0], [1])[0]], .5, 1e-9)


def test_exit_without_closing_auction():
    d2 = DAY + pd.Timedelta(days=1)
    x = table({"open": 98.}, {"open": 98.}, {"open": 98.}, {"open": 98.})
    x.loc[[0, 1, 2], ["close", "exit"]] = np.nan
    opens = pd.DataFrame({"label": ["MU.000", "MU.001"], "date": d2, "open": [97., np.nan]})
    closes = pd.DataFrame({"label": ["MU.000", "MU.001"], "date": d2, "close": [90., 48.]})
    level = pd.DataFrame({"label": ["MU.001", "MU.001", "MU.002"], "date": [DAY, d2, DAY], "f": [1., 2., 1.]})        # MU.001 split two for one over night
    pay = pd.DataFrame({"label": ["MU.002"], "last": [DAY], "price": [96.], "paid": [-.5]})
    r = pr.exits(x, opens, closes, level, pay)
    assert r.exit.tolist() == [97., 96., 48., 100.] and r.exit_late.tolist() == [True, True, True, False]


def test_no_auction_data_is_out_and_counted():
    t = run_cases({"pre_927": 98., "open": 98.4}, {"pre_927": 97., "open": np.nan, "no_data": True}, {"pre_927": 97., "open": np.nan})
    n = sh.counts(t).set_index("figure")["long"]
    assert t["x"].attrs["repairs"]["no auction data"] == 1 and t["cases"].label.unique().tolist() == ["MU.000"]
    assert n["orders on days without auction data, in all"] == 1 and n["share of orders filled"] == .5                    # no auction held: an order that stayed open; no data: no order


def test_last_sessions_of_a_company():
    cal = pd.bdate_range("2018-01-01", periods=100)
    x = pd.DataFrame({"label": ["MU.a", "MU.a", "MU.a", "MU.b"], "date": [cal[29], cal[30], cal[90], cal[90]]})
    r = gl.ends_of(x, pd.DataFrame({"label": ["MU.a"], "last": [cal[90]], "reason": ["cash_merger"]}), cal)
    assert r.end_left.tolist() == [61, 60, 0, np.inf] and r.end_reason.tolist() == ["cash_merger"] * 3 + ["none"]
    t = run_cases({"pre_927": 98., "open": 98.4, "end_left": 60, "end_reason": "distress"}, {"pre_927": 98., "open": 98.4, "end_left": 61, "end_reason": "distress"})
    s = sh.section7(t)
    s = s[s.group.str.startswith("last 60")].set_index("cut").cases
    assert s["distress"] == 1 and s["all other cases"] == 1


def test_account_rests_on_early_closes():
    a, b = table({"pre_927": 98., "open": 97.9, "close": 99.9}, *crowd()), table({"early": True, "pre_927": 98., "open": 97.9}, *crowd(early=True)).assign(date=DAY + pd.Timedelta(days=1))
    p = gc.judge(gc.test(pd.concat([a, b], ignore_index=True)))["path"]
    assert len(p) == 2 and p.net.iloc[0] > 0 and p.net.iloc[1] == 0 and p.account.iloc[1] == p.account.iloc[0]


def test_costs():
    assert g.cost_bp(2500, 2.5e8) == 7
    near(g.cost_bp(2500, 5e6), 1 + 50 * np.sqrt(.05))


def test_pessimistic_price():
    lo = {"pre_927": 98.}
    t = run_cases(lo | {"open": 97.4, "vwap": 98.2}, lo | {"open": 97.4, "vwap": 98.6}, lo | {"open": 98.2, "vwap": 97.0})
    p = gc.pessimistic(t)
    assert rung(p, "MU.000") == [0] and set(p.px[p.label == "MU.000"]) == {98.2} and rung(p, "MU.001") == [] and set(p.px[p.label == "MU.002"]) == {98.2}


def test_account_by_hand():
    # place 2,500, quarter 625: limits 98.5, 98 give 6 shares each at 97.9; +2 dollars a share = 24; cost 7 bp of 1,174.80 = 0.82236
    t = run_cases({"pre_927": 98., "open": 97.9, "close": 99.9})
    a = acc.run(t["cases"], t["days"], 25000).iloc[0]
    near(a.net, (24 - .82236) / 25000, 1e-12)
    near(a.net_2x, (24 - 1.64472) / 25000, 1e-12)
    near(a.long, 1174.8 / 25000, 1e-12)
    assert acc.whole_shares([250, 250], [98.5, 300.]).tolist() == [2, 0]
    h = acc.run(t["cases"], t["days"], 25000, hedge=np.array([.01])).iloc[0]                                      # SPY sold for 1,174.80, up 1%, 7 bp
    near(h.net, (24 - .82236 - 11.748 - .82236) / 25000, 1e-12)


# ================================================================== by hand: statistics, conditions, verdict

def test_newey_west():
    v = np.array([1., 3., 2., 5., 4., 6., 2., 1.])
    e, n = v - v.mean(), 8
    want = sum(e * e) + 2 * sum((1 - j / 6) * sum(e[i] * e[i - j] for i in range(j, n)) for j in range(1, 6))
    near(st.newey_west(v), np.sqrt(want) / n, 1e-12)


def test_verdict_order():
    ok, bad = {"met": {"1": True}, "all": True}, {"met": {"1": True, "3": False}, "all": False}
    assert st.verdict(5, ["x"], ok).startswith("FALSE PRICE") and st.verdict(-1, [], ok) == "AGAINST" and st.verdict(0, [], ok) == "AGAINST"
    assert st.verdict(5, [], bad) == "STOP (missed: 3)" and st.verdict(5, [], ok) == "WORTH A READ"


def test_conditions_by_hand():
    """Four days; both legs count as one; the cut of days on which the list gaps takes only the orders in that direction."""
    days = pd.DatetimeIndex(["2018-01-02", "2019-01-02", "2020-01-02", "2021-01-04"])
    c = pd.DataFrame({"di": [0, 0, 1, 2, 3], "side": [1, -1, 1, 1, -1], "net": [10., 20, 0, 40, -2], "lead": [17., 27, 7, 47, 5], "lex": ["NYSE", "NASDAQ", "NYSE", "NYSE", "NASDAQ"], "whole": [True, False, False, False, False]})
    old, g.CFG["test"]["best_days_out"] = g.CFG["test"]["best_days_out"], 1
    try:
        f = st.conditions(c, days, .01)["figures"]
    finally:
        g.CFG["test"]["best_days_out"] = old
    near(f["net lead, both legs"], (15 + 0 + 40 - 2) / 4)
    near(f["without 2020"], (15 + 0 - 2) / 3)
    near(f["without the ten best days"], (15 + 0 - 2) / 3)
    near(f["without days on which the list gaps"], (20 + 0 + 40 - 2) / 4)
    near(f["NYSE before cost"], (17 + 7 + 47) / 3)
    near(f["Nasdaq before cost"], (27 + 5) / 2)


def test_list_gap():
    x = gc.market(table({"pre_927": 98., "open": 98.4}, *crowd(5, open=98.9), *crowd(5, grp=2)))
    v = ld.list_gap(x)
    near(v[ld.key([0], [1])[0]], -.55, 1e-9)
    near(v[ld.key([0], [2])[0]], 0, 1e-9)
    t = gc.test(table({"pre_927": 98., "open": 98.4, "close": 99.}, *crowd(25, open=98.9, close=98.9)))
    assert t["cases"].whole.all()                                                                                  # a purchase on a day the list falls


# ================================================================== the freeze

REAL = pd.Series(["AAPL"])


def stops(f, *a, **k):
    with contextlib.suppress(g.NotFrozen):
        f(*a, **k)
        raise AssertionError(f"{f.__name__} did not stop")


def test_stops_without_freeze():
    from bench import prereg

    old = prereg.require_frozen

    def none(_):
        raise prereg.PreregError("not frozen")

    prereg.require_frozen = none
    try:
        x = table({"pre_927": 98., "label": "AAPL"}, *crowd())                              # one real name among made-up ones is enough
        o = od.orders(x)
        for f, a in ((g.require_freeze, ()), (g.guard, (REAL,)), (gc.market, (x,)), (gc.test, (x,)), (fl.cases, (o, x)), (ld.prepare, (x,)), (gl.raw_daily, (["AAPL"],)),
                     (gl.panel_steps, (["AAPL"],)), (gl.market_table, (x,)), (gl.spy, ()), (gl.around, (x, True)), (gr.main, (["run"],))):
            stops(f, *a)
        # a record alone is not enough: settings and code must be those of the frozen commit (here the first commit of the repository)
        import subprocess
        first = subprocess.run(["git", "rev-list", "--max-parents=0", "HEAD"], cwd=g.ROOT, capture_output=True, text=True, check=True).stdout.split()[0]
        prereg.require_frozen = lambda _: (None, {"commit": first})
        stops(g.require_freeze)
        # and with a record and unchanged committed files it lets through
        files, g.frozen_files = g.frozen_files, lambda: [g.HERE / "fall_common.py"]
        try:
            prereg.require_frozen = lambda _: (None, {"commit": "HEAD"})
            assert g.guard(REAL) == "real"
        finally:
            g.frozen_files = files
            g.PASSED.clear()
    finally:
        prereg.require_frozen = old
    assert g.guard(pd.Series(["MU.1"])) == "made"
    try:
        g.before_end(pd.Series([pd.Timestamp("2022-01-03")]))
    except AssertionError:
        return
    raise AssertionError("a row of 2022 passed")


# ================================================================== a small made-up store: readers, whole path, look-ahead

N_LAB, SESS = 30, 70


def build_store(root: Path, cut=None, seed: int = 5, touch_early: bool = False) -> None:
    """Files in the layout of the real store. With `cut` (9:27 of a day) everything known only afterwards is noise."""
    r, z = np.random.default_rng(seed), np.random.default_rng(99)
    days = pd.bdate_range("2017-01-03", periods=SESS)
    labs = [f"MU.{i:03d}" for i in range(N_LAB)]
    after = lambda t: cut is not None and t >= cut
    w = lambda d, p: ((root / p).parent.mkdir(parents=True, exist_ok=True), d.to_parquet(root / p, index=False))
    w(pd.DataFrame({"date": days, "open": days + pd.Timedelta("9:30:00"), "close": days + pd.Timedelta("16:00:00"), "early_close": False, "minutes": 390}), "ext/alpaca_minutes/sessions.parquet")
    w(pd.DataFrame([(d, a, 1 if i < 26 else 2, i % 3 == 0) for d in days for i, a in enumerate(labs)], columns=["date", "label", "grp", "ndx"]), "members_made.parquet")
    P = {k: pd.DataFrame(index=days.rename("date"), columns=labs, dtype=float) for k in ("open", "high", "low", "close", "price", "volume")}
    auc, acts, fil, cal = [], [], [], []
    for i, a in enumerate(labs):
        last, bars, raw = 60. + i, [], []
        for d in days:
            gap = .001 * r.normal() if i >= 8 else .012 * r.choice([-1, 1]) * (1 + r.random())
            o = round(last * (1 + gap), 2)
            pre = round(last * (1 + gap * (1 + .1 * r.normal())), 2)
            c = round(o * (1 + .008 * r.normal()), 2)
            hi, lo = round(max(o, c) * 1.004, 2), round(min(o, c) * .996, 2)
            late = 3 if i % 5 == 1 else 0
            if cut is not None and d >= cut.normalize():                                                # noise from the day of the cut on
                o, c, hi, lo = (round(v, 2) for v in z.uniform(20, 200, 4))
                if d > cut.normalize():
                    pre = round(z.uniform(20, 200), 2)
            if touch_early and cut is not None and d == cut.normalize():
                pre = round(last * .9, 2)
            size = int(r.integers(5000, 9000))                                                          # drawn in any case, so that both stores share their past
            size = int(z.integers(1, 9000)) if after(d + pd.Timedelta("9:30:00")) else size
            m0 = 570 + late
            rows = [(300, last, 10), (560, pre, 50), (564, pre, 40), (566, pre, 20)] if i != 3 else [(300, last, 10), (555, pre, 10)]
            post = [(567, z.uniform(20, 200) if after(d + pd.Timedelta("9:27:00")) else pre * 1.02, 10), (569, pre * 1.01, 10), (m0, o, size + 1500), (m0 + 1, o * 1.001, 900), (m0 + 2, o * 1.002, 800), (m0 + 6, o * 1.003, 700), (959, c, 900), (960, c, 20000)]
            if after(d + pd.Timedelta("9:27:00")):
                post = [(m, z.uniform(20, 200), int(z.integers(1, 9999))) for m, _, _ in post]
            for m, p, v in rows + post:
                bars.append((d + pd.Timedelta(minutes=m), p, p * 1.0005, p * .9995, p, v, 1, p))
            raw.append((d, o, hi, lo, c, 3_000_000))
            for k, v in (("open", o), ("high", hi), ("low", lo), ("close", c), ("price", c), ("volume", 3e6)):
                P[k].loc[d, a] = v
            x = "Q" if i % 3 == 0 else "N"
            ts = lambda m: (d + pd.Timedelta(minutes=m, seconds=1)).tz_localize("America/New_York").tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%S.%fZ")
            i6 = "6" if i % 7 else "M"                                                            # some names with M alone
            rows3 = [(a, a, d.date().isoformat(), "o", ts(m0), x, o, size, "O" if i % 7 else "Q", ""), (a, a, d.date().isoformat(), "o", ts(570), "P", o * 1.01, 100, "O" if i % 7 else "Q", ""), (a, a, d.date().isoformat(), "c", ts(960), x, c, 20000, i6, ""), (a, a, d.date().isoformat(), "c", ts(960), "P", c * 1.02, 100, i6, "")]
            if i == 4:
                rows3 = rows3[:2]                                                                         # no closing print: the raw daily close counts
            auc += rows3 if not (i == 5 and d == days[40]) else []                                       # one day without any answer of the service
            last = c
            if r.random() < .05:
                t = d + pd.Timedelta(minutes=int(r.integers(400, 1200)))
                fil.append((f"{a}{d.date()}", str(1000 + i), "2.02" if r.random() < .6 else "8.01", False, (t if not after(t) else t + pd.Timedelta(hours=9)).tz_localize("America/New_York").tz_convert("UTC"), d.date()))
            if r.random() < .02:
                e = d if not (cut is not None and d > cut.normalize()) else d + pd.Timedelta(days=1)
                cal.append((str(1000 + i) if i % 2 else "0", a if i % 2 == 0 else "ZZ", "8-K", (e + pd.Timedelta(hours=11)).tz_localize("UTC"), e.date(), "pre_market"))
        bars = pd.DataFrame(bars, columns=["ts", "open", "high", "low", "close", "volume", "trades", "vwap"]).sort_values("ts")
        w(bars, f"ext/alpaca_minutes/bars/{gl.ticker_to_file(a)}/2017.parquet")
        w(pd.DataFrame(raw, columns=["ts", "open", "high", "low", "close", "volume"]), f"ext/alpaca_daily/bars/raw/{gl.ticker_to_file(a)}.parquet")
        acts.append(("cash_dividends", a, "", days[30 + i % 9].date().isoformat(), .40, "False"))
    acts.append(("forward_splits", labs[2], "", days[41].date().isoformat(), np.nan, ""))
    if cut is not None:
        acts = [(*q[:3], q[3] if pd.Timestamp(q[3]) <= cut else "2017-12-01", *q[4:]) for q in acts]
    for k, v in P.items():
        (root / "ext/us_panel").mkdir(parents=True, exist_ok=True)
        v.to_parquet(root / f"ext/us_panel/{k}.parquet")
    w(pd.DataFrame(auc, columns=["label", "symbol", "date", "side", "t", "x", "p", "s", "c", "extra"]), "ext/alpaca_auctions/raw/u.parquet")
    w(pd.DataFrame(acts, columns=["type", "symbol", "source_symbol", "ex_date", "rate", "special"]).assign(new_rate=lambda v: np.where(v.type == "forward_splits", 2., np.nan), old_rate=1.), "ext/alpaca_daily/corporate_actions.parquet")
    w(pd.DataFrame({"ticker": ["X"], "date": [days[0]], "kind": ["split"], "factor": [2.]}), "ext/alpaca_minutes/events.parquet")
    w(pd.DataFrame(fil, columns=["accession_no", "cik", "item_code", "is_amendment", "accepted_at", "filing_date"]), "ext/sec_fundamentals/raw/ZipLime__sec-8k-events/data/items/a.parquet")
    w(pd.DataFrame(cal, columns=["cik", "ticker", "form", "announced_at", "first_tradeable_session", "session"]), "ext/sec_fundamentals/raw/ZipLime__earnings-calendar/data/a.parquet")
    w(pd.DataFrame({"label": labs, "cik": [1000 + i for i in range(N_LAB)]}), "ext/us_smid_universe/clean/membership.parquet")
    w(pd.DataFrame({"label": ["MU.000"], "last": [days[-1]], "price": [1.], "reason": ["cash_merger"], "paid": [0.]}), "ext/us_panel/ends.parquet")
    q = pd.DataFrame(auc, columns=["label", "symbol", "date", "side", "t", "x", "p", "s", "c", "extra"])
    q = q[(q.side == "o") & (q.x == "Q")]                                                                 # the second source: equal but for one print, 1% off
    w(pd.DataFrame({"date": pd.to_datetime(q.date) + pd.DateOffset(years=2), "ticker": q.label, "open_cross": q.p * np.where(np.arange(len(q)) == 0, 1.01, 1), "open_size": 1., "close_cross": 1., "close_size": 1.,
                    "official": True, "split_factor": 1., "segment": 0}), "ext/databento/crosses.parquet")
    (root / "nl_results/center/ef_r01").mkdir(parents=True, exist_ok=True)
    pd.Series({a: "NASDAQ" if i % 3 == 0 else "NYSE" for i, a in enumerate(labs)}).to_csv(root / "nl_results/center/ef_r01/exchange.csv")


@contextlib.contextmanager
def made_store(**kw):
    old = os.environ.get("QUANTDESK_STORE")
    with tempfile.TemporaryDirectory() as t:
        os.environ["QUANTDESK_STORE"] = t
        try:
            build_store(Path(t), **kw)
            yield Path(t)
        finally:
            os.environ.pop("QUANTDESK_STORE") if old is None else os.environ.__setitem__("QUANTDESK_STORE", old)


SHOW = ["label", "side", "rank", "sent", "base", "atr", "turn", "far", "lim0", "lim1", "lim2", "lim3"]


def test_store_whole_path():
    """Readers, join and test on the made-up store: every fill price is the planted official opening, checked by a second, slow computation."""
    with made_store() as root:
        m = gl.morning()
        x = gl.market_table(m)
        t = gc.test(x)
        c = t["cases"]
        print("     cases", len(c), "repairs", t["x"].attrs["repairs"], "exchange", c.lex.value_counts().to_dict(), "minute", sorted(set(c.o_min)))
        assert len(c) > 100 and (c.lex.isin(["NYSE", "NASDAQ"])).all() and set(c.o_min) == {570, 573}
        a = pd.read_parquet(root / "ext/alpaca_auctions/raw/u.parquet")
        q = a[(a.side == "o") & (a.x != "P")].assign(date=lambda v: pd.to_datetime(v.date)).set_index(["label", "date"]).p
        assert x.no_data.sum() == 1 and (x[x.label == "MU.004"].close_from == "raw daily close").all() and x[x.label != "MU.004"].close_from.str.startswith("code").mean() > .99
        assert x.end_left.min() == 0 and set(x.end_reason) == {"none", "cash_merger"}
        assert (c.px.to_numpy() == q.reindex(pd.MultiIndex.from_frame(c[["label", "date"]])).to_numpy()).all()
        price = pd.read_parquet(root / "ext/us_panel/price.parquet")
        days = list(price.index)
        assert m["div"].gt(0).sum() == N_LAB and m.event.sum() == 1
        for r in c.iloc[:: max(len(c) // 60, 1)].itertuples():
            y = days[days.index(r.date) - 1]
            base = price[r.label][y] - m.set_index(["label", "date"])["div"][(r.label, r.date)]
            lim = base * (1 - r.side * g.RUNGS[r.rung] * r.atr) * 100
            lim = (np.floor(lim + 1e-6) if r.side > 0 else np.ceil(lim - 1e-6)) / 100
            near(lim, r.limit)
            assert r.side * (lim - r.px) >= .01 - 1e-6
            near(r.ret, r.side * (price[r.label][r.date] / r.px - 1))
        j = gr.full(x, root / "s", root / "r")
        assert json.loads((root / "r/result.json").read_text())["verdict"] == j["verdict"] and len(pd.read_csv(root / "s/daily.csv")) == x.date.nunique()


def test_checks_before_the_freeze():
    """The three checks read opening prints, sizes and the cross, of the closing prints only sender, size and code, and never a closing or a later price, but for the unsigned distance of the closes of the day before."""
    old_from, old_read, old_bars, seen, read = g.BLD["cross_from"], pd.read_parquet, gl._bars, [], []

    def bars_of(label, year, lo, hi, cols):
        read.append((label, year, lo, hi, cols))
        return old_bars(label, year, lo, hi, cols)

    def spy(path, *a, **k):
        q = old_read(path, *a, **k)
        seen.append((str(path), list(q.columns), "side" in q and set(q.side)))
        return q

    with made_store() as root:
        c = old_read(root / "ext/databento/crosses.parquet")
        c["date"] = c.date - pd.DateOffset(years=2)                                                      # the made-up sessions lie in 2017
        c.to_parquet(root / "ext/databento/crosses.parquet", index=False)
        g.BLD["cross_from"], pd.read_parquet, gl._bars = "2017-01-01", spy, bars_of
        try:
            m = gl.morning()
            seen.clear()
            r = gr.checks(m, root / "nl_results/center" / g.ID)
        finally:
            g.BLD["cross_from"], pd.read_parquet, gl._bars = old_from, old_read, old_bars
        assert r["Nasdaq-100 days without a gap"] > 200 and r["of them more than half a bp from the cross"] <= 1 and r["print under a quarter of the usual one, order days"]["NYSE"] == 0
        bars = [b for b in read if b[4] != ["volume"]]
        assert bars and all(lo >= hi - 1 for _, _, lo, hi, _ in bars) and max(hi for _, _, _, hi, c in read if c == ["volume"]) == 584         # prices: the print's minute and the one before; sizes: to 9:44
        assert not any("high" in c or "low" in c for _, c, _ in seen)
        lost = pd.read_csv(root / "nl_results/center" / g.ID / "check_repairs.csv").set_index("step")["order days"]
        assert lost["left"] == lost.sum() / 2 or lost["left"] == r["order days"] - lost.drop("left").sum()
        assert len(gr.hand_list(root / "nl_results/center" / g.ID)) == 0


def test_look_ahead():
    """Everything after 9:27 of a day replaced by noise: its orders are the same to the last digit. And a price before 9:27 does change them."""
    pick = pd.bdate_range("2017-01-03", periods=SESS)[[25, 33, 41, 48, 60]]
    with made_store():
        o = od.orders(gl.morning())
        full = {d: o[o.date == d][SHOW].sort_values("label", ignore_index=True) for d in pick}
    assert sum(map(len, full.values())) > 12
    changed = 0
    for d in pick:
        cut = d + pd.Timedelta("9:27:00")
        for touch in (False, True):
            with made_store(cut=cut, touch_early=touch):
                o = od.orders(gl.morning())                                                            # the readers may see the noise: they must not use it
                a = o[o.date == d][SHOW].sort_values("label", ignore_index=True)
                if touch:
                    changed += not a.equals(full[d])
                else:
                    pd.testing.assert_frame_equal(a, full[d])
    assert changed == len(pick)


# ================================================================== the made-up markets of section 8

def paired(seeds, base: dict, change: dict) -> tuple[list, list, list]:
    """Verdicts, repaired lead and lead without repairs less the lead of the same market with true prices."""
    v, d, e = [], [], []
    for s in seeds:
        t = gc.test(md.market(s, **base, **change))
        n = len(t["days"])
        true = st.mean(gc.test(md.market(s, **base))["cases"], "lead", n)
        v.append(gc.judge(t))
        d.append(st.mean(t["cases"], "lead", n) - true)
        e.append(st.mean(t["every"], "lead", n) - true)
    return v, d, e


def test_market_orders_ignore_noise():
    x = md.market(3, days=250)
    a, b = od.orders(x), od.orders(md.noise(x, 1, od.MORNING))
    pd.testing.assert_frame_equal(a, b)


def test_markets():
    seeds = range(1, 9)
    m = lambda **k: [gc.judge(gc.test(md.market(s, **k))) for s in seeds]
    gross = lambda q: np.array([j["legs"]["both legs"]["before cost"]["mean"] for j in q])
    none, ten = m(), m(edge=10.)
    assert abs(gross(none).mean()) < 3 * 3.7 / np.sqrt(8) and not any(j["verdict"] == "WORTH A READ" for j in none)
    assert np.allclose(gross(ten) - gross(none), 10, atol=.7)                                                        # the planted gain comes back whole
    v, d, e = paired(seeds, {}, {"false_nyse": .05})                                                                 # small early print in a busy minute
    assert np.mean(e) > 2 and abs(np.mean(d)) < 1.
    v, d, e = paired(seeds, {}, {"false_nasdaq": .20})
    assert np.mean(e) > 1 and sum(j["verdict"].startswith("FALSE PRICE (Nasdaq") for j in v) >= 7
    fall = m(fall_after_gaps=.8)
    assert np.abs(gross(fall) - gross(none)).mean() < 1.5                                                            # the fall of the whole market is no lead


def test_false_nyse_prints():
    """Prints of a small size on 5% of NYSE days are found, and the repaired lead is that of the same market with true prices. Those of a usual size
    are not: the plan says so."""
    x = gc.market(md.market(1, false_nyse=.05))
    assert pr.small(x[x.was_false]).all() and pr.small(x[~x.was_false]).mean() < .002
    v, d, e = paired(range(1, 9), {}, {"false_nyse": .05})
    assert np.mean(e) > 2 and abs(np.mean(d)) < 1.
    x = gc.market(md.market(1, false_nyse=.05, usual_size=True))
    assert pr.small(x[x.was_false]).mean() < .002


def test_later_volume_does_not_flatter():
    """Large later minutes go with bad outcomes: dropping those days would lift the lead, the program keeps them and the lead stays."""
    for s in range(1, 5):
        a, b = gc.judge(gc.test(md.market(s))), gc.judge(gc.test(md.market(s, later_bad=.3)))
        near(a["legs"]["both legs"]["net"]["mean"], b["legs"]["both legs"]["net"]["mean"])
        assert a["verdict"] == b["verdict"] and b["lead without days on which more is traded later"] > b["legs"]["both legs"]["before cost"]["mean"] + 5


def test_section7_table():
    t = gc.test(md.market(2, days=300))
    s = sh.section7(t)
    a, b = s[s.group == "main"].iloc[0], s[(s.group == "filled or not") & (s.cut == "filled")].iloc[0]
    near(a["net"], b["net"], 1e-9)
    near(a["before cost"], a["to the second minute"] + a["from there to the close"], 1e-6)
    ny = s[s.group == "limit, ATR"]
    assert ny.cases.sum() == a.cases and s[s.group == "list"].cases.sum() == a.cases


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else ""
    tests = {k: f for k, f in list(globals().items()) if k.startswith("test_")}
    big = {"test_market_orders_ignore_noise", "test_markets", "test_false_nyse_prints", "test_later_volume_does_not_flatter", "test_section7_table"}
    files = {"test_store_whole_path", "test_checks_before_the_freeze", "test_look_ahead"}
    chosen = {"hand": set(tests) - big - files, "store": files, "markets": big}.get(part, set(tests))
    bad = 0
    for k, f in tests.items():
        if k in chosen:
            try:
                f()
                print("ok  ", k, flush=True)
            except Exception as exc:                                                                                 # noqa: BLE001
                bad += 1
                import traceback
                traceback.print_exc()
                print("FAIL", k, type(exc).__name__, exc, flush=True)
    print(len(chosen) - bad, "of", len(chosen), "passed")
    sys.exit(bool(bad))
