"""Tests of ath_trend on made-up prices (no real data, nothing reaches the registry)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, events, prereg  # noqa: E402

from tests_ath_trend import report, rule, run_locked, run_replication  # noqa: E402

PRE = prereg.load("ath_trend")          # read from the real tree, before the registry moves


@pytest.fixture(autouse=True)
def _own_registry(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))


def tiny(close, high=None, low=None, member=None) -> rule.Market:
    close = np.asarray(close, dtype=float)
    if close.ndim == 1:
        close = close[:, None]
    high = close * 1.01 if high is None else np.asarray(high, float).reshape(close.shape)
    low = close * 0.99 if low is None else np.asarray(low, float).reshape(close.shape)
    days = pd.bdate_range("2020-01-01", periods=len(close), name="date")
    names = [f"SYN{k}" for k in range(close.shape[1])]
    member = np.ones(close.shape, bool) if member is None else member
    return rule.Market(days, names, close, high, low, close.copy(), None, member,
                       np.zeros(close.shape[1], bool))


def small(market, **kw):
    return rule.prepare(market, min_closes=kw.pop("min_closes", 3), min_raw=None,
                        window=kw.pop("window", 3), atr_min=kw.pop("atr_min", 2), **kw)


def test_true_range_uses_the_previous_close_and_atr_is_a_plain_mean():
    close = [10.0, 12.0, 11.0, 11.5, 11.0]
    high = [10.5, 12.5, 11.2, 11.6, 11.4]
    low = [9.5, 11.5, 10.8, 11.0, 10.9]
    prep = small(tiny(close, high, low))
    # true ranges: day 1 max(12.5, 10) - min(11.5, 10) = 2.5; day 2 12 - 10.8 = 1.2;
    # day 3 11.6 - 11 = 0.6; day 4 11.5 - 10.9 = 0.6
    assert np.isnan(prep.atr_rel[1, 0])                       # one range only: fewer than two
    assert prep.atr_rel[2, 0] == pytest.approx((2.5 + 1.2) / 2 / 11.0)
    assert prep.atr_rel[3, 0] == pytest.approx((2.5 + 1.2 + 0.6) / 3 / 11.5)
    assert prep.atr_rel[4, 0] == pytest.approx((1.2 + 0.6 + 0.6) / 3 / 11.0)


def test_signal_needs_history_a_new_high_and_membership():
    close = np.array([10, 11, 10.5, 12, 11.8, 12.0, 12.5, 12.4], float)
    member = np.ones((8, 1), bool)
    member[6] = False
    prep = small(tiny(close, member=member), min_closes=4)
    got = prep.signal[:, 0].tolist()
    # rows 0-2: fewer than 4 closes; row 3 new high; row 5 equals the high (>=); row 6 no member
    assert got == [False, False, False, True, False, True, False, False]


def test_stop_never_falls_and_the_exit_is_the_first_close_below_it():
    close = np.array([10, 10.2, 10.4, 10.6, 10.8, 11.0, 10.9, 10.7, 10.0, 9.0, 12.0], float)
    prep = small(tiny(close))
    s = 5                                                       # 11.0 is a new high
    assert prep.signal[s, 0]
    stop = rule.stop_path(prep, 0, s, 3)
    assert (np.diff(stop) >= 0).all()
    first = 11.0 * (1 - prep.atr_rel[s, 0]) ** 3
    assert stop[0] == pytest.approx(first)
    hit, level = rule.stop_exit(prep, 0, s, 3)
    assert level == pytest.approx(first)
    below = np.flatnonzero(close[s + 1:] < stop[1:]) + s + 1
    assert hit == below[0] and close[hit] < stop[hit - s] and hit > s
    wide, _ = rule.stop_exit(prep, 0, s, 12)
    assert wide is None or wide >= hit


def test_the_future_does_not_change_past_decisions():
    panel = report.made_up_panel(n_stocks=20, sessions=1500, trend=0.0008)
    market = rule.us_market(panel)
    cut = 1400
    base = rule.prepare(market)
    changed = rule.us_market(panel)
    for table in (changed.close, changed.high, changed.low, changed.open):
        table[cut + 1:] *= 3.0
    other = rule.prepare(changed)
    assert np.array_equal(base.signal[: cut + 1], other.signal[: cut + 1])
    np.testing.assert_allclose(base.atr_rel[: cut + 1], other.atr_rel[: cut + 1])
    a, b = rule.state_frame(base, 10)[: cut + 1], rule.state_frame(other, 10)[: cut + 1]
    np.testing.assert_allclose(a, b)
    assert base.signal.any() and (a == -1).any()


def book(panel, m=10.0, **kw):
    market = rule.us_market(panel)
    prep = rule.prepare(market)
    start, end = engine.eval_window(panel.prices.index, panel.eval_start, panel.eval_end)
    table = dict.fromkeys([n for n in market.names if n != "SYNSPY"], -0.30)
    made = rule.walk(prep, m, rf=panel.rf.to_numpy(float), bps=5.0, start=start, end=end,
                     delisting=table, **kw)
    return market, prep, made, table


def test_slots_bind_no_name_is_bought_twice_and_entries_follow_signals_by_one_day():
    panel = report.made_up_panel(trend=0.0008)
    market, prep, made, _ = book(panel, slots=5)
    orders = made.orders
    assert len(orders) > 10 and made.lapsed > 0
    assert made.daily["n_pos"].max() <= 5
    days = market.days
    for o in orders.itertuples():
        s, e = days.get_loc(o.signal_date), days.get_loc(o.entry_date)
        assert e == s + 1 and prep.signal[s, market.names.index(o.symbol)]
    for _, own in orders.groupby("symbol"):
        own = own.sort_values("entry_date")
        ends = own["exit_date"].iloc[:-1].to_numpy()
        assert not pd.isna(ends).any()
        assert (own["entry_date"].iloc[1:].to_numpy() > ends).all()   # never on the sale day
    # the highest 12-1 return among the day's signals goes first
    full = orders.groupby("entry_date").filter(lambda g: len(g) > 1)
    for day, group in full.groupby("entry_date"):
        t = days.get_loc(day) - 1
        mom = [prep.mom[t, market.names.index(x)] for x in group.sort_values("priority")["symbol"]]
        assert all(a >= b for a, b in zip(mom, mom[1:], strict=False))


def test_the_engine_reproduces_the_walk_and_a_series_that_ends_costs_30_percent():
    panel = report.made_up_panel(trend=0.0008)
    market, prep, made, table = book(panel)
    cols = panel.prices.columns
    ohlc = {"close": panel.prices} | {k: panel.extra[k].reindex(columns=cols)
                                      for k in ("open", "high", "low")}
    got = events.run_events(panel, made.orders, engine.Costs(bps=5.0), cash="tbill", ohlc=ohlc,
                            max_positions=rule.SLOTS, max_gross=1.0, missing="hold",
                            delisting=table, info=None)
    np.testing.assert_allclose(got.daily["net"], made.daily["net"], atol=1e-12)
    assert not len(got.rejected)
    assert (made.daily["exposure"] <= 1 + 1e-9).all()
    # a rising stock whose series ends while it is held
    close = np.concatenate([np.linspace(10.0, 20.0, 40), np.full(20, np.nan)])
    prep = small(tiny(close))
    made = rule.walk(prep, 10.0, rf=np.zeros(60), bps=0.0, start=0, end=59, slots=2,
                     delisting={"SYN0": -0.30})
    assert list(made.trades["exit_reason"]) == ["delisted"]
    entry = close[made.orders["entry_date"].map(prep.market.days.get_loc).iloc[0]]
    assert made.trades["ret"].iloc[0] == pytest.approx(20.0 * 0.7 / entry - 1.0)


def test_placebo_is_reproducible_and_fills_no_more_than_the_rule_offers():
    panel = report.made_up_panel(trend=0.0008)
    market, prep, made, _ = book(panel)
    quota = made.candidates.to_numpy()
    one = book(panel, mode="placebo", seed=3, quota=quota)[2]
    two = book(panel, mode="placebo", seed=3, quota=quota)[2]
    other = book(panel, mode="placebo", seed=4, quota=quota)[2]
    assert one.orders.equals(two.orders) and not one.orders.equals(other.orders)
    per_day = one.orders.groupby("entry_date").size()
    assert (per_day <= made.candidates.reindex(per_day.index)).all()
    assert len(one.orders) and one.orders["entry_date"].isin(
        made.candidates.index[made.candidates > 0]).all()


def test_own_weights_loop_agrees_with_the_bench_engine_on_monthly_resets():
    panel = report.made_up_panel(n_stocks=12, sessions=1500, eval_after=1300)
    market = rule.us_market(panel)
    prep = rule.prepare(market)
    index = panel.prices.index
    rows = rule.month_end_rows(index, index.append(pd.bdate_range(index[-1], periods=30)[1:]))
    targets = rule.equal_targets(prep, rows)
    start, end = engine.eval_window(index, panel.eval_start, panel.eval_end)
    own = rule.simulate_targets(market, targets, rf=panel.rf.to_numpy(float), bps=5.0,
                                start=start, end=end, delisting=-0.30)
    table = dict.fromkeys([n for n in market.names if n != "SYNSPY"], -0.30)
    ref = engine.run_weights(panel, rule.frame_of(targets, market), engine.Costs(bps=5.0),
                             cash="tbill", info=None, lag=1, missing="hold", delisting=table)
    np.testing.assert_allclose(own["net"], ref.daily["net"], atol=1e-10)


def test_a_stop_sells_one_name_and_leaves_the_others_alone():
    close = np.column_stack([np.linspace(10, 20, 30), np.linspace(10, 12, 30)])
    market = tiny(close)
    frame = rule.simulate_targets(market, {2: {0: 0.5, 1: 0.5}}, rf=np.zeros(30), bps=10.0,
                                  start=0, end=29, sells={10: [1]})
    assert frame["turnover"].iloc[3] == pytest.approx(1.0)
    sold = frame["turnover"].iloc[11]
    assert 0.3 < sold < 0.5 and frame["turnover"].drop(frame.index[[3, 11]]).sum() == 0
    assert frame["n_pos"].iloc[12] == 1


def test_month_end_rows_leave_out_an_unfinished_last_month():
    days = pd.bdate_range("2021-01-01", "2021-03-10")
    rows = rule.month_end_rows(days, pd.bdate_range("2021-01-01", "2021-04-15"))
    assert [str(days[r].date()) for r in rows] == ["2021-01-29", "2021-02-26"]
    rows = rule.month_end_rows(days, days)
    assert [str(days[r].date()) for r in rows] == ["2021-01-29", "2021-02-26"]


def test_whole_path_on_made_up_data():
    pre = PRE
    run_locked.smoke_test(pre)
    run_replication.smoke_test(pre)
