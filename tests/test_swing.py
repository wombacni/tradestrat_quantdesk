"""Momentum swing simulator: constructed fills, exits, sizing, priority, look-ahead.

Fast, no network, no local store. Flat warm-up bars (range 2, so ATR = 2) precede every scenario;
the scenario's first bar is the day after the order is decided (signal day ``SIG``).
"""

import numpy as np
import pandas as pd
import pytest

from quantdesk import swing

WARM = 20
SIG = WARM - 1
FLAT = (100.0, 101.0, 99.0, 100.0)


def bar(c):
    """A bar of range 2 around close ``c``: open = close, so ATR stays 2 for slow moves."""
    return (c, c + 1.0, c - 1.0, c)


def make_bars(series: dict[str, list[tuple]], vol=1e6) -> swing.Bars:
    """``series``: ticker -> scenario bars (open, high, low, close) after the flat warm-up."""
    n = WARM + len(next(iter(series.values())))
    idx = pd.bdate_range("2020-01-01", periods=n)
    fr = {}
    for i, f in enumerate(("open", "high", "low", "close")):
        fr[f] = pd.DataFrame({t: [FLAT[i]] * WARM + [b[i] for b in v]
                              for t, v in series.items()}, index=idx)
    fr["close_raw"] = fr["close"].copy()
    fr["volume"] = pd.DataFrame(vol, index=idx, columns=list(series))
    return swing.Bars.from_frames(fr)


def params(**over):
    return swing.load_params({"cost_mult": 0.0, "stop_atr": 2.5, "min_risk_atr": 1.0,
                              "trail": "chandelier", "fail_days": 5, "partial": False,
                              "cooldown": 0, "max_positions": 8, "pos_cap": 1.0,
                              "max_gross": 1.0, "risk_pct": 0.01, **over})


def order(j=0, trig=102.0, stop_ref=95.0, prio=0.5):
    return {"j": j, "kind": "S1", "trig": trig, "stop_ref": stop_ref, "prio": prio, "key": None}


def sim(series, orders, **over):
    b = make_bars(series)
    return b, swing.simulate(b, params(**over), {SIG: orders})


def only_trade(res):
    rows = res["trades"] + res["open"]
    assert len(rows) == 1
    return rows[0]


def r_mult(q):
    return q["pnl"] / q["risk_eq"]


# ----------------------------------------------------------------------------- fills
def test_gap_above_trigger_fills_at_the_open():
    _, res = sim({"A": [(105, 106, 104, 105)] + [bar(105)] * 3}, [order()])
    q = only_trade(res)
    assert q["px"] == pytest.approx(105.0)                    # max(open, trigger)
    assert q["stop"] == pytest.approx(100.0)                  # max(95, 105 - 2.5 ATR)


def test_buy_stop_fills_at_the_trigger_when_the_bar_trades_through():
    _, res = sim({"A": [(101, 104, 101, 103)] + [bar(103)] * 3}, [order()])
    assert only_trade(res)["px"] == pytest.approx(102.0)


def test_no_trigger_no_fill():
    _, res = sim({"A": [(100, 101.5, 99, 100)] * 4}, [order()])
    assert res["trades"] == [] and res["open"] == []
    assert res["stats"]["no_fill"] == 1


def test_trigger_and_stop_in_one_bar_counts_as_stopped():
    # trigger 102 hit, low 97 below the stop 99: stopped at 99, one full R lost (cost 0)
    _, res = sim({"A": [(101, 103, 97, 102)] + [bar(102)] * 2}, [order(stop_ref=99.0)])
    q = only_trade(res)
    assert q["reason"] == "stop" and q["exit"] == WARM
    assert q["px"] == pytest.approx(102.0) and q["risk"] == pytest.approx(3.0)
    assert r_mult(q) == pytest.approx(-1.0)
    assert res["stats"]["stopped_entry_day"] == 1


def test_stop_gap_exit_fills_at_the_open_not_the_stop():
    # fill at 102, stop 98; the next day opens at 90: loss of 3R, not 1R
    _, res = sim({"A": [(102, 104, 101.5, 103), (90, 91, 89, 90), bar(90)]},
                 [order(stop_ref=98.0)])
    q = only_trade(res)
    assert q["reason"] == "stop" and q["exit"] == WARM + 1
    assert r_mult(q) == pytest.approx((90 - 102) / 4)


# ----------------------------------------------------------------------------- exits
def test_failure_exit_when_not_up_half_r_after_n_days():
    series = {"A": [(102, 103, 101.5, 102.5), (102.5, 103, 101.5, 102.5),
                    (102.5, 103, 101.5, 102.5), (102.4, 103, 101.5, 102.4), bar(102)]}
    _, res = sim(series, [order()], fail_days=2, fail_r=0.5)
    q = only_trade(res)
    # entry day 0, held == 2 at the close of day 2 with 102.5 < 102 + 0.5 * risk: exit next open
    assert q["reason"] == "failure" and q["exit"] == WARM + 3
    assert q["exit_px"] == pytest.approx(102.4)             # the next open


def test_working_trade_is_not_failed():
    series = {"A": [(102, 108, 101.5, 107)] + [bar(107)] * 6}
    _, res = sim(series, [order()], fail_days=2, fail_r=0.5)
    assert not [t for t in res["trades"] if t["reason"] == "failure"]


def test_chandelier_trails_three_atr_below_the_highest_close():
    up = [bar(102.5 + k) for k in range(9)]                    # closes 102.5 .. 110.5
    down = [(105.0, 105.5, 104.0, 104.5)]                      # trades through the stop
    series = {"A": [(102.5, 103.5, 101.5, 102.5), *up[1:], *down, bar(104)]}
    b, res = sim(series, [order()])
    q = only_trade(res)
    stop = 110.5 - 3 * swing.indicators(b)["atr"][WARM + 8, 0]     # highest close less 3 ATR
    assert q["reason"] == "trail" and 104.0 < stop < 105.0
    assert q["exit_px"] == pytest.approx(stop)
    assert r_mult(q) == pytest.approx((stop - 102.5) / 5.0)


def test_ema20_trail_exits_at_the_next_open_after_a_close_below_the_average():
    up = [bar(102.5 + k) for k in range(9)]
    series = {"A": [(102.5, 103.5, 101.5, 102.5), *up[1:], (110.5, 111, 100, 101.0),
                    (101.5, 102, 101, 101.5), bar(101)]}
    _, res = sim(series, [order(stop_ref=90.0)], trail="ema20", stop_atr=20.0,
                 fail_r=0.1)
    q = only_trade(res)
    assert q["reason"] == "trail" and q["exit_px"] == pytest.approx(101.5)


def _partial_series(tail):
    rally = [bar(102.5 + k) for k in range(1, 10)]             # high 112.5 on the last bar
    return {"A": [(102.5, 103.5, 101.5, 102.5), *rally, *tail]}


def test_partial_at_2r_then_break_even_stop_gaps_through():
    # fill 102.5, risk 5, target 112.5: half sold there; stop to 102.5; next day opens at 100
    _, res = sim(_partial_series([(100.0, 101.0, 99.0, 100.0), bar(100)]), [order()],
                 partial=True, trail="ema20")
    q = only_trade(res)
    assert q["partial"] and q["reason"] == "breakeven"
    assert r_mult(q) == pytest.approx((0.5 * 10 + 0.5 * (100 - 102.5)) / 5)


def test_partial_then_break_even_stop_fills_at_entry_price():
    _, res = sim(_partial_series([(108.0, 109.0, 101.0, 105.0), bar(105)]), [order()],
                 partial=True, trail="ema20")
    q = only_trade(res)
    assert q["partial"] and q["reason"] == "breakeven"
    assert r_mult(q) == pytest.approx((0.5 * 10) / 5)          # the rest scratched at 102.5


def test_time_backstop_closes_a_stale_trade():
    series = {"A": [(102, 103, 101.5, 103)] + [bar(103)] * 12}
    _, res = sim(series, [order()], max_hold=5, fail_days=99, chandelier_atr=50.0)
    q = only_trade(res)
    assert q["reason"] == "time" and q["exit"] - q["entry"] == 6


# --------------------------------------------------------------------- sizing and caps
def test_risk_sizing_one_percent_of_equity_per_trade():
    _, res = sim({"A": [(102.5, 103.5, 101.5, 102.5)] + [bar(102.5)] * 2}, [order()])
    q = only_trade(res)                                        # risk 5 on a 102.5 price
    assert q["notional0"] == pytest.approx(0.01 / (5 / 102.5))
    assert q["risk_eq"] == pytest.approx(0.01)


def test_position_cap_limits_a_tight_stop():
    _, res = sim({"A": [(102, 103, 101.5, 102.5)] * 3}, [order(stop_ref=101.0)], pos_cap=0.10)
    assert only_trade(res)["notional0"] == pytest.approx(0.10)


def test_max_positions_and_slot_priority_by_momentum_rank():
    one = (102, 103, 101.5, 102.5)
    series = {"A": [one] * 3, "B": [one] * 3, "C": [one] * 3}
    orders = [order(0, prio=0.5), order(1, prio=0.9), order(2, prio=0.7)]
    b, res = sim(series, orders, max_positions=2)
    held = sorted(b.cols[q["j"]] for q in res["open"])
    assert held == ["B", "C"]                                   # highest ranks get the slots
    assert res["stats"]["no_capacity"] == 1


def test_gross_exposure_cap():
    one = (102, 103, 101.5, 102.5)
    series = {"A": [one] * 3, "B": [one] * 3}
    _, res = sim(series, [order(0, prio=0.9), order(1, prio=0.8)], max_gross=0.20,
                 pos_cap=0.15, risk_pct=0.05)
    sizes = sorted(q["notional0"] for q in res["open"])
    assert sizes == pytest.approx([0.05, 0.15])
    assert sum(sizes) <= 0.20 + 1e-9


def test_costs_reduce_equity_and_double_cost_doubles_them():
    series = {"A": [(102, 104, 101.5, 103)] * 4}
    _, r0 = sim(series, [order()])
    _, r1 = sim(series, [order()], cost_mult=1.0)
    _, r2 = sim(series, [order()], cost_mult=2.0)
    c1 = r0["ret"].sum() - r1["ret"].sum()
    c2 = r0["ret"].sum() - r2["ret"].sum()
    assert c1 > 0 and c2 == pytest.approx(2 * c1, rel=0.02)


def test_cooldown_blocks_an_immediate_reentry():
    series = {"A": [(101, 103, 97, 102), (101, 103, 101.5, 102.5), bar(102)]}
    b = make_bars(series)
    both = {SIG: [order(stop_ref=99.0)], SIG + 1: [order(stop_ref=99.0)]}
    res = swing.simulate(b, params(cooldown=5), both)
    assert len(res["trades"]) + len(res["open"]) == 1
    res = swing.simulate(b, params(cooldown=0), both)
    assert len(res["trades"]) + len(res["open"]) == 2


# --------------------------------------------------------------- features and setups
def random_bars(n_days=420, n_stocks=24, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2018-01-01", periods=n_days)
    drift = rng.normal(0.0004, 0.0006, n_stocks)
    ret = rng.normal(0, 0.015, (n_days, n_stocks)) + drift
    gap = rng.random((n_days, n_stocks)) < 0.01
    ret = np.where(gap, ret + 0.05, ret)
    close = 50 * np.cumprod(1 + ret, axis=0)
    o = np.vstack([close[:1], close[:-1]]) * (1 + np.where(gap, 0.04, 0.0)
                                               + rng.normal(0, 0.002, (n_days, n_stocks)))
    h = np.maximum(o, close) * (1 + rng.random((n_days, n_stocks)) * 0.01)
    lo = np.minimum(o, close) * (1 - rng.random((n_days, n_stocks)) * 0.01)
    v = rng.uniform(1e6, 2e6, (n_days, n_stocks)) * np.where(gap, 3, 1)
    cols = [f"S{i}" for i in range(n_stocks)]
    fr = {k: pd.DataFrame(x, index=idx, columns=cols)
          for k, x in (("open", o), ("high", h), ("low", lo), ("close", close), ("volume", v))}
    fr["close_raw"] = fr["close"].copy()
    bench = 100 * np.cumprod(1 + rng.normal(0.0003, 0.009, n_days))
    return fr, bench


LOOSE = {"min_dollar_volume": 0, "min_price": 0, "min_history": 100, "top_pct": 0.5,
         "setups": ["S1", "S2", "S3", "S4"], "s4_leader": False, "rs_filter": False,
         "trend_filter": False, "s2_run_atr": 0.5, "s2_depth_min": 0.0}


def pipeline(fr, bench, **over):
    b = swing.Bars.from_frames(fr)
    members = np.ones(b.C.shape, dtype=bool)
    p = swing.load_params({**LOOSE, **over})
    F = swing.features(b, members, bench, p)
    orders = swing.build_orders(b, F, bench, p)
    return b, F, orders, swing.simulate(b, p, orders)


def test_nothing_after_t_changes_anything_at_or_before_t():
    fr, bench = random_bars()
    t0 = 300
    b1, F1, o1, s1 = pipeline(fr, bench)
    assert sum(len(v) for k, v in o1.items() if k <= t0) > 50 and s1["trades"]
    rng = np.random.default_rng(5)
    fr2 = {k: v.copy() for k, v in fr.items()}
    for k in ("open", "high", "low", "close", "close_raw"):
        fr2[k].iloc[t0 + 1:] *= rng.uniform(0.5, 2.0, fr2[k].iloc[t0 + 1:].shape)
    fr2["volume"].iloc[t0 + 1:] *= 7
    bench2 = bench.copy()
    bench2[t0 + 1:] *= rng.uniform(0.5, 2.0, len(bench) - t0 - 1)
    b2, F2, o2, s2 = pipeline(fr2, bench2)
    for k in ("elig", "leader", "rank", "score"):
        np.testing.assert_array_equal(F1[k][:t0 + 1], F2[k][:t0 + 1])
    for t in range(t0 + 1):
        assert o1.get(t, []) == o2.get(t, [])
    np.testing.assert_allclose(s1["ret"][:t0 + 1], s2["ret"][:t0 + 1], atol=1e-12)
    np.testing.assert_allclose(s1["gross"][:t0 + 1], s2["gross"][:t0 + 1], atol=1e-12)
    assert [x for x in s1["trades"] if x["exit"] <= t0] == [x for x in s2["trades"]
                                                           if x["exit"] <= t0]


def test_leader_mask_uses_rank_trend_and_relative_strength():
    fr, bench = random_bars(n_stocks=30)
    b = swing.Bars.from_frames(fr)
    members = np.ones(b.C.shape, dtype=bool)
    base = swing.features(b, members, bench, swing.load_params(
        {**LOOSE, "top_pct": 0.2, "trend_filter": False, "rs_filter": False}))
    trend = swing.features(b, members, bench, swing.load_params(
        {**LOOSE, "top_pct": 0.2, "trend_filter": True, "rs_filter": True}))
    assert trend["leader"].sum() < base["leader"].sum()
    assert not (trend["leader"] & ~base["leader"]).any()
    share = base["leader"][300].sum() / base["elig"][300].sum()
    assert 0.15 <= share <= 0.3


def test_membership_and_data_guards_keep_stocks_out():
    fr, bench = random_bars()
    b = swing.Bars.from_frames(fr)
    members = np.ones(b.C.shape, dtype=bool)
    members[:, 0] = False
    F = swing.features(b, members, bench, swing.load_params(LOOSE))
    assert not F["elig"][:, 0].any() and not F["leader"][:, 0].any()
    b2 = swing.Bars.from_frames(fr, lock=pd.DataFrame(False, index=fr["close"].index,
                                                      columns=fr["close"].columns))
    lock = b2.lock.copy()
    lock[:, 1] = True
    b2.lock = lock
    F2 = swing.features(b2, np.ones(b2.C.shape, dtype=bool), bench, swing.load_params(LOOSE))
    assert not F2["elig"][:, 1].any()


def test_members_mask_intervals_end_exclusive():
    idx = pd.bdate_range("2020-01-01", periods=10)
    m = pd.DataFrame({"ticker": ["A", "A", "B"],
                      "start": pd.to_datetime(["2020-01-02", "2020-01-08", "2019-01-01"]),
                      "end": [pd.Timestamp("2020-01-06"), pd.NaT, pd.NaT]})
    mask = swing.members_mask(m, idx, ["A", "B"])
    assert mask[:, 1].all()
    assert list(mask[:, 0]) == [False, True, True, False, False, True, True, True, True, True]


def test_clean_bars_locks_an_unconfirmed_jump():
    idx = pd.bdate_range("2020-01-01", periods=120)
    c = pd.Series(100.0, index=idx)
    c.iloc[60:] = 300.0                                         # tripled on normal volume
    fr = {"open": c, "high": c * 1.01, "low": c * 0.99, "close": c,
          "volume": pd.Series(1e6, index=idx)}
    cl, lock = swing.clean_bars({k: v.to_frame("X") for k, v in fr.items()}, guard_days=20)
    assert lock["X"].iloc[60:80].all() and not lock["X"].iloc[:60].any()
    assert not lock["X"].iloc[85:].any()


def test_market_filter_follows_the_benchmark_average():
    bench = np.r_[np.linspace(100, 150, 120), np.linspace(150, 90, 120)]
    ok = swing.market_ok(bench, {"market_filter": "50"})
    assert ok[100] and not ok[-1] and not ok[10]
    assert swing.market_ok(bench, {"market_filter": "none"}).all()


def test_momentum_hold_goes_to_cash_when_nothing_qualifies():
    fr, bench = random_bars()
    b = swing.Bars.from_frames(fr)
    F = swing.features(b, np.zeros(b.C.shape, dtype=bool), bench, swing.load_params(LOOSE))
    out = swing.momentum_hold(b, F, 5)
    assert (out["exposure"] == 0).all() and (out["ret"] == 0).all()


def test_equal_weight_uses_previous_day_membership():
    fr, _ = random_bars(n_days=30, n_stocks=3)
    b = swing.Bars.from_frames(fr)
    members = np.zeros(b.C.shape, dtype=bool)
    members[10:, :2] = True
    ew = swing.equal_weight(b, members)
    assert ew.iloc[:11].abs().sum() == 0                        # nobody was a member yet
    r = b.C[11] / b.C[10] - 1
    assert ew.iloc[11] == pytest.approx(r[:2].mean())
