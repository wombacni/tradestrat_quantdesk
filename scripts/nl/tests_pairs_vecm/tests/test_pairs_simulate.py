"""The trading rule on hand-calculated cases, and the ledger against ``bench.events``."""

import numpy as np
import pandas as pd
import pytest
from pairs_toys import BORROW_DAY, BPS, COSTS, nav, pair, panel_of, run, sessions, signal
from tests_pairs_vecm import evaluate, simulate
from tests_pairs_vecm.rule import RULE

N = 30


def flat(n=N, x=100.0, y=50.0):
    return {"SYN0": [x] * n, "SYN1": [y] * n}


def trades_of(z, params=None, n=N, levels=None, last=None, beta=1.0, **cell):
    levels = levels or flat(n)
    panel = panel_of(levels)
    cohort = simulate.Cohort(5, last, (pair(0, 1, z, beta),))
    params = params or {"entry": 1.5, "exit": "zero", "stop": "none", **cell}
    sched = simulate.schedule([cohort], simulate.cell_of(params), panel.prices.to_numpy())
    return [(t.entry, max(leg.exit or -1 for leg in t.legs), t.side, t.reason)
            for t in sched.trades]


# ------------------------------------------------------------------ one trade by hand
def test_one_pair_trade_with_costs_and_borrow():
    levels = flat()
    levels["SYN0"][10:] = [95.0] * (N - 10)          # x falls 5% on the exit day
    levels["SYN1"][10:] = [51.0] * (N - 10)          # y rises 2%
    z = signal(N, d6=2.0, d7=1.0, d8=0.7, d9=-0.1)
    result, ledger = run(panel_of(levels), [simulate.Cohort(5, None, (pair(0, 1, z),))])
    leg = (1 / 6) / 20 / 2                           # capital / 20, half in each leg
    cost_in, borrow = 2 * leg * BPS, leg * BORROW_DAY
    gain = leg * 0.05 + leg * 0.02                   # short x and long y
    cost_out = leg * (0.95 + 1.02) * BPS
    assert nav(result) == pytest.approx(1 - cost_in - 3 * borrow + gain - cost_out, abs=1e-14)
    one = ledger.trades.iloc[0]
    days = result.daily.index
    assert (one["side"], one["reason"]) == ("short_x", "zero")
    assert (one["signal_date"], one["entry_date"], one["exit_date"]) == (days[6], days[7],
                                                                         days[10])
    assert (one["z_entry"], one["z_exit"], one["sessions"]) == (2.0, -0.1, 3)
    assert one["gross_at_entry"] == pytest.approx(2 * leg)
    assert one["ret"] == pytest.approx((gain - cost_in - cost_out - 3 * borrow) / (2 * leg))
    assert result.daily["n_pos"].iloc[7] == 0 and result.daily["n_pos"].iloc[8] == 2
    assert result.held.iloc[8]["SYN0"] < 0 < result.held.iloc[8]["SYN1"]
    assert result.diagnostics["pairs"]["largest_difference_to_the_ledger"] < 1e-12


def test_the_other_side_and_the_split_by_beta():
    z = signal(N, d6=-2.0, d7=-1.0, d8=0.2)
    _, ledger = run(panel_of(flat()), [simulate.Cohort(5, None, (pair(0, 1, z, beta=3.0),))])
    orders = ledger.orders.set_index("symbol")
    nav_before = 1.0
    assert orders.loc["SYN0", "side"] == "long" and orders.loc["SYN1", "side"] == "short"
    assert orders.loc["SYN0", "weight"] == pytest.approx((1 / 6) / 20 * 0.25 / nav_before)
    assert orders.loc["SYN1", "weight"] == pytest.approx((1 / 6) / 20 * 0.75 / nav_before)
    assert ledger.trades.iloc[0]["side"] == "long_x"


# ------------------------------------------------------------------ exits
def test_exit_zero_needs_a_crossing():
    z = signal(N, d6=2.0, d7=0.3, d8=0.0001, d9=0.0, d10=2.0)
    assert trades_of(z) == [(7, 10, 1, "zero"), (11, 12, 1, "zero")]   # one change a day


def test_exit_half_closes_a_spread_that_jumped_past_the_mean():
    z = signal(N, d6=2.0, d7=0.5, d8=-0.8, d9=-0.8)
    assert trades_of(z, exit="half") == [(7, 9, 1, "half")]       # 0.5 is not within, -0.8 is
    literal = trades_of(z, {"entry": 1.5, "exit": "half_literal", "stop": "none"})
    assert literal == [(7, 11, 1, "half")]                        # waits for |z| < 0.5
    long_side = signal(N, d6=-2.0, d7=-0.5, d8=-0.49)
    assert trades_of(long_side, exit="half") == [(7, 9, -1, "half")]


def test_stop_at_four_closes_and_blocks_until_below_entry():
    z = signal(N, d6=2.5, d7=4.0, d8=4.5, d9=3.0, d10=1.6, d11=1.4, d12=2.0, d13=2.0)
    z[14:] = 2.0
    four = trades_of(z, stop="four", last=20)
    assert four == [(7, 9, 1, "stop"), (13, 20, 1, "end")]
    # without a stop the position stays through 4.5
    assert trades_of(z, stop="none", last=20)[0][:2] == (7, 20)


def test_no_entry_at_four_or_above_and_a_flat_pair_is_blocked_too():
    z = signal(N, d6=4.5, d7=4.0, d8=3.0, d9=3.0)
    z[10:] = 3.0
    assert trades_of(z, stop="none", last=20) == [(9, 20, 1, "end")]
    assert trades_of(z, stop="four", last=20) == []                      # the literal reading
    other = simulate.Cell(entry=1.5, exit="zero", stop="four", cap=4.0, stop_level=4.0,
                          stop_blocks_flat=False)                        # the other one
    sched = simulate.schedule([simulate.Cohort(5, 20, (pair(0, 1, z),))], other,
                              panel_of(flat()).prices.to_numpy())
    assert [t.entry for t in sched.trades] == [9]


def test_the_last_day_closes_everything_and_opens_nothing():
    z = np.full(N, 2.0)
    z[:6] = 0.0
    assert trades_of(z, last=20) == [(7, 20, 1, "end")]
    late = signal(N, d19=2.0)
    assert trades_of(late, last=20) == []                  # no fill on the last day
    assert trades_of(signal(N, d18=2.0), last=20) == [(19, 20, 1, "zero")]
    assert trades_of(z, last=None) == [(7, -1, 1, "open")]  # open at the end of the data


def test_the_first_fill_day_uses_the_signal_of_the_day_before():
    assert trades_of(signal(N, d4=2.0, d5=1.0))[0][0] == 5        # cohort starts at row 5
    assert trades_of(signal(N, d3=2.0)) == []


# ------------------------------------------------------------------ missing prices
def test_an_entry_and_an_exit_wait_for_both_legs():
    levels = flat()
    levels["SYN1"][7] = np.nan                                    # no entry on row 7
    levels["SYN0"][12] = np.nan                                   # the exit of row 12 waits
    z = signal(N, d6=2.0, d7=1.8, d8=1.0, d9=1.0, d10=1.0, d11=-0.5)
    # entry wanted on 7 (no close), again on 8 with the signal of 7; exit wanted on 12, done on 13
    assert trades_of(z, levels=levels) == [(8, 13, 1, "zero")]
    # without a close there is no signal that day
    gone = z.copy()
    gone[11], gone[12], gone[13] = np.nan, 1.0, -0.5
    assert trades_of(gone, levels=levels) == [(8, 14, 1, "zero")]


@pytest.mark.parametrize("side", [1, -1])
def test_five_sessions_without_a_price(side):
    levels = flat()
    levels["SYN0"][10:] = [np.nan] * (N - 10)                     # x stops trading
    levels["SYN1"][14:] = [52.0] * (N - 14)
    z = signal(N, d6=2.0 * side)
    z[7:10] = 1.0 * side
    z[10:] = np.nan
    days = sessions(N)
    # the series ends: the case the bench cannot book
    ledger = simulate.book(panel_of(levels), [simulate.Cohort(5, None, (pair(0, 1, z),))],
                           simulate.cell_of({"entry": 1.5, "exit": "zero", "stop": "none"}),
                           COSTS)
    one = ledger.trades.iloc[0]
    assert (one["reason"], one["exit_date"]) == ("no_price", days[14])
    leg = (1 / 6) / 20 / 2
    short_x = side > 0
    haircut = 0.0 if short_x else -0.30
    last = 100.0 * (1 + haircut)
    move_x = (-1 if short_x else 1) * (last / 100 - 1)
    move_y = (1 if short_x else -1) * (52.0 / 50 - 1)
    borrowed = 7 * leg * BORROW_DAY if short_x else (6 * leg + leg) * BORROW_DAY
    costs = (2 * leg + leg * last / 100 + leg * 1.04) * BPS
    expected = leg * (move_x + move_y) - costs - borrowed
    assert float(np.prod(1 + ledger.daily["net"])) - 1 == pytest.approx(expected, abs=1e-7)
    returns, listed = simulate.ended_series(panel_of(levels).prices, ledger)
    assert returns == {"SYN0": 0.0 if short_x else -0.30} and listed[0]["positions"] == 1
    result = simulate.through_bench(panel_of(levels), ledger, COSTS, cash="tbill", info=None)
    assert result.diagnostics["pairs"]["bench_cannot_book"] == listed


@pytest.mark.parametrize("side", [1, -1])
def test_five_sessions_without_a_price_that_come_back_are_booked_alike(side):
    levels = flat()
    levels["SYN0"][10:17] = [np.nan] * 7
    levels["SYN1"][14:] = [52.0] * (N - 14)
    z = signal(N, d6=2.0 * side)
    z[7:10] = 1.0 * side
    z[10:17] = np.nan
    result, ledger = run(panel_of(levels), [simulate.Cohort(5, None, (pair(0, 1, z),))])
    assert ledger.haircuts == [(14, 0, 100.0 if side > 0 else 70.0)]
    assert ledger.trades.iloc[0]["exit_date"] == result.daily.index[14]
    assert result.diagnostics["pairs"]["largest_difference_to_the_ledger"] < 1e-12
    assert result.diagnostics["pairs"]["bench_cannot_book"] == []


def test_four_sessions_without_a_price_change_nothing():
    levels = flat()
    levels["SYN0"][10:14] = [np.nan] * 4
    z = signal(N, d6=2.0, d7=1.0, d8=1.0, d9=1.0, d14=-1.0)
    z[10:14] = np.nan
    assert trades_of(z, levels=levels) == [(7, 15, 1, "zero")]


# ------------------------------------------------------------------ cohorts and cash
def two_cohorts(rf=0.0002):
    levels = {f"SYN{k}": [100.0] * 60 for k in range(4)}
    levels["SYN0"][15:] = [80.0] * 45                    # a large gain for the first cohort
    first = simulate.Cohort(5, None, (pair(0, 1, signal(60, d6=2.0, d15=-1.0)),
                                      pair(2, 3, signal(60, d30=2.0, d31=2.0, d40=-1.0))))
    second = simulate.Cohort(20, None, (pair(2, 3, signal(60, d25=2.0, d26=1.0, d45=-1.0)),))
    return panel_of(levels, rf=rf), [first, second]


def test_capital_is_a_sixth_at_the_start_and_then_the_cohorts_own():
    panel, cohorts = two_cohorts()
    result, ledger = run(panel, cohorts)
    wealth = np.cumprod(1 + result.daily["net"].to_numpy())
    orders = ledger.orders
    days = result.daily.index

    def money(entry_row, symbol):
        one = orders[(orders["entry_date"] == days[entry_row]) & (orders["symbol"] == symbol)]
        return float(one["weight"].iloc[0]) * wealth[entry_row - 1] * 2   # both legs

    rf = 0.0002
    # second cohort: a sixth of the account at the close before its first day, then T-bills
    idle = wealth[19] / 6 * (1 + rf) ** 6
    assert money(26, "SYN2") == pytest.approx(idle / 20, rel=1e-12)
    # first cohort: its own capital, which holds the gain of its first trade
    one = ledger.trades[ledger.trades["entry_date"] == days[7]].iloc[0]
    gross = one["gross_at_entry"]
    own = money(31, "SYN2") * 20
    assert own > 1 / 6 * (1 + rf) ** 26                  # more than idle cash alone
    assert own == pytest.approx(1 / 6 * (1 + rf) ** 26 + gross * one["ret"], rel=2e-3)


def test_the_t_bill_is_the_benchs_and_the_parts_add_up():
    panel, cohorts = two_cohorts()
    result, ledger = run(panel, cohorts)
    daily = result.daily
    np.testing.assert_allclose(daily["cash_income"], (1 - daily["long"]) * daily["rf"],
                               rtol=0, atol=1e-15)
    np.testing.assert_allclose(daily["net"],
                               ledger.by_day + daily["cash_income"] - daily["financing"],
                               rtol=0, atol=1e-14)
    assert ledger.trades["contribution"].sum() == pytest.approx(ledger.by_day.sum(), abs=1e-14)
    assert result.contributions.sum() == pytest.approx(ledger.by_day.sum(), abs=1e-14)
    assert ledger.diagnostics["days_a_cohort_is_long_beyond_its_capital"] == 0


def test_longs_beyond_a_cohorts_capital_are_counted_and_still_add_up():
    levels = {f"SYN{k}": [100.0] * 40 for k in range(2)}
    levels["SYN1"][10:] = [100.0 * 200] * 30             # a long leg 200-fold, the short as well
    levels["SYN0"][10:] = [100.0 * 200] * 30
    panel = panel_of(levels, rf=0.0002)
    z = signal(40, d6=2.0)
    z[7:] = 1.0
    result, ledger = run(panel, [simulate.Cohort(5, None, (pair(0, 1, z),))])
    assert ledger.diagnostics["days_a_cohort_is_long_beyond_its_capital"] > 0
    np.testing.assert_allclose(result.daily["cash_income"],
                               np.maximum(0, 1 - result.daily["long"]) * 0.0002, atol=1e-15)


# ------------------------------------------------------------------ against the bench
def noisy(seed: int, names: int = 12, n: int = 400):
    """Random prices with holes, random signals, several cohorts."""
    rng = np.random.default_rng(seed)
    values = 50 * np.exp(np.cumsum(rng.normal(0, 0.02, (n, names)), axis=0))
    holes = rng.random((n, names)) < 0.01
    for j in range(0, names, 3):                       # a long hole in every third name
        at = int(rng.integers(100, 300))
        holes[at : at + 9, j] = True
    values[holes] = np.nan
    values[0] = 50.0
    panel = panel_of({f"SYN{j}": values[:, j] for j in range(names)}, rf=0.0001)
    cohorts = []
    for first in range(20, n - 20, 21):
        pairs = []
        for _ in range(8):
            x, y = sorted(rng.choice(names, 2, replace=False).tolist())
            z = np.zeros(n)
            for t in range(1, n):
                z[t] = 0.9 * z[t - 1] + rng.normal(0, 1.2)
            z[np.isnan(values[:, x]) | np.isnan(values[:, y])] = np.nan
            pairs.append(pair(x, y, z, beta=float(rng.uniform(0.2, 5))))
        cohorts.append(simulate.Cohort(first, first + 125 if first + 125 < n else None,
                                       tuple(pairs)))
    return panel, cohorts


@pytest.mark.parametrize("params", [
    {"entry": 1.5, "exit": "zero", "stop": "none"},
    {"entry": 2.0, "exit": "half", "stop": "four"}])
def test_ledger_and_bench_agree_on_noisy_data(params):
    panel, cohorts = noisy(3)
    result, ledger = run(panel, cohorts, params, intent=True)
    assert ledger.diagnostics["n_trades"] > 200 and ledger.diagnostics["n_forced_no_price"] > 0
    for column in result.daily.columns:
        np.testing.assert_allclose(result.daily[column], ledger.daily[column], rtol=0,
                                   atol=1e-12, err_msg=column)
    np.testing.assert_allclose(result.held, ledger.held, rtol=0, atol=1e-12)
    np.testing.assert_allclose(result.contributions, ledger.contributions, rtol=0, atol=1e-12)
    np.testing.assert_allclose(result.at_cost(2.0), ledger.daily["net_2x"], rtol=0, atol=1e-12)
    np.testing.assert_allclose(result.daily["net"],
                               ledger.by_day + result.daily["cash_income"]
                               - result.daily["financing"], rtol=0, atol=1e-13)
    assert result.diagnostics["pairs"]["bench_cannot_book"] == []


def test_the_intent_of_a_day_is_the_book_after_the_next_close():
    panel, cohorts = noisy(4)
    panel = panel_of({c: panel.prices[c].ffill() for c in panel.prices}, rf=0.0001)
    cohorts = [simulate.Cohort(c.first, c.last, tuple(
        pair(p.x, p.y, np.nan_to_num(p.z), p.weights[1] / p.weights[0]) for p in c.pairs))
        for c in cohorts]
    _, ledger = run(panel, cohorts, intent=True)
    for t in range(40, 390, 7):
        wanted = ledger.intent.iloc[list(ledger.intent.index).index(panel.prices.index[t])]
        got = ledger.held.iloc[t + 2]                # held at the start of t+2 = after t+1
        assert set(wanted[wanted.abs() > 1e-12].index) == set(got[got.abs() > 1e-12].index)
        np.testing.assert_allclose(wanted, got, rtol=0, atol=2e-3)


def test_positions_stay_open_at_the_end_of_the_data():
    z = np.full(N, 2.0)
    result, ledger = run(panel_of(flat()), [simulate.Cohort(5, None, (pair(0, 1, z),))])
    assert ledger.trades["reason"].tolist() == ["open"]
    assert result.daily["n_pos"].iloc[-1] == 2 and pd.isna(ledger.trades["exit_date"].iloc[0])


def test_a_cell_without_a_trade():
    result, ledger = run(panel_of(flat(), rf=0.0001),
                         [simulate.Cohort(5, None, (pair(0, 1, np.zeros(N)),))])
    assert not len(ledger.trades) and list(ledger.trades.columns) == simulate.TRADE_COLUMNS
    np.testing.assert_allclose(result.daily["net"], 0.0001, rtol=0, atol=1e-15)


def test_missing_price_cases_are_listed_once_with_the_number_of_cells():
    levels = flat()
    levels["SYN1"][7] = np.nan
    levels["SYN0"][12] = np.nan
    z = signal(N, d6=2.0, d7=1.8, d8=1.0, d9=1.0, d10=1.0, d11=-0.5)
    panel = panel_of(levels)
    cells = [{"entry": 1.5, "exit": "zero", "stop": "none"},
             {"entry": 1.5, "exit": "zero", "stop": "four"}]
    cases = evaluate.price_cases([simulate.Cohort(5, None, (pair(0, 1, z),))], cells,
                                 panel.prices.to_numpy(), RULE, panel.prices.index)
    days = panel.prices.index
    assert cases == [
        {"kind": "entry not made", "date": str(days[7].date()), "x": "SYN0", "y": "SYN1",
         "cells": 2},
        {"kind": "exit waited", "date": str(days[12].date()), "x": "SYN0", "y": "SYN1",
         "cells": 2}]
