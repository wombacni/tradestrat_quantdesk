"""Tests of the whole-share account. All data are made up."""

import json

import numpy as np
import pandas as pd
import pytest
from bench import panel as panel_mod
from bench import shares as shares_mod
from bench.engine import Costs, MissingPrice, Ruin, RunInfo
from bench.panel import Panel, synthetic_panel
from bench.shares import run_shares, total_return_prices
from bench.validate import from_result

NAN = np.nan
FREE = Costs(0.0, borrow_bps=0.0, financing_spread=0.0)


def days(n):
    return pd.bdate_range("2020-01-01", periods=n)


def frame(**cols):
    return pd.DataFrame(cols, index=days(len(next(iter(cols.values())))), dtype=float)


def weights_at(p, rows):
    out = pd.DataFrame([rows[i] for i in sorted(rows)], index=p.index[sorted(rows)])
    return out.reindex(columns=p.columns).fillna(0.0)


def run(close_, rows, costs=FREE, *, rf=0.0, cash="zero", lag=0, capital=1000.0, **kwargs):
    weights = rows if isinstance(rows, pd.DataFrame) else weights_at(close_, rows)
    return run_shares(close_, weights, costs, rf=pd.Series(rf, index=close_.index), cash=cash,
                      lag=lag, capital=capital, **kwargs)


def close(actual, expected, tol=1e-12):
    np.testing.assert_allclose(np.asarray(actual, float), np.asarray(expected, float),
                               rtol=0, atol=tol)


def test_whole_shares_by_hand():
    p = frame(SYNA=[30, 33], SYNB=[70, 63])
    rows = {0: {"SYNA": 0.5, "SYNB": 0.5}}
    res = run(p, rows)
    # 500 / 30 = 16 shares (480), 500 / 70 = 7 shares (490), 30 dollars stay in cash
    close(res.shares.iloc[0], [16, 7])
    close(res.nav, [1000, 30 + 16 * 33 + 7 * 63])
    close(res.daily["net"], [0, 999 / 1000 - 1])
    close(res.held.iloc[1], [0.48, 0.49])
    close(res.daily["exposure"], [0, 0.97])
    close(res.daily["turnover"], [0.97, 0])
    assert res.comparison["mean_abs_weight_error"] == pytest.approx(0.02 + 0.01)
    assert res.comparison["targets_rounded_to_zero"] == 0
    assert res.comparison["nonzero_targets"] == 2
    assert res.comparison["cash_drag"] == pytest.approx((0 + 0.03) / 2)  # fractional: 0 then 1
    costly = run(p, rows, Costs(10.0))
    close(costly.nav.iloc[0], 1000 - 0.97)
    close(costly.daily["cost"].iloc[0], 0.97 / 1000)
    close(costly.daily["net"].iloc[0], -0.97 / 1000)
    close(costly.daily["net_2x"].iloc[0], -2 * 0.97 / 1000)
    assert from_result(costly).lag == 0 and costly.diagnostics["settings"]["kind"] == "synthetic"
    json.dumps(costly.diagnostics["settings"])  # goes into meta.json


def test_costs_are_reserved_so_that_cash_stays_positive():
    p = frame(SYNA=[100, 100])
    res = run(p, {0: {"SYNA": 1.0}}, Costs(10.0))
    # 10 shares would leave -1 dollar for the cost; 9 shares and 99.10 in cash
    close(res.shares.iloc[0], [9])
    close(res.nav.iloc[0], 999.1)
    short = run(p, {0: {"SYNA": -1.0}}, Costs(10.0, borrow_bps=0.0))
    close(short.shares.iloc[0], [-9])  # rounded toward zero


def test_target_that_rounds_to_zero():
    p = frame(SYNA=[5000, 5100], SYNB=[10, 10])
    res = run(p, {0: {"SYNA": 0.5, "SYNB": 0.5}})
    close(res.shares.iloc[0], [0, 50])
    assert res.comparison["targets_rounded_to_zero"] == 1
    assert res.comparison["mean_abs_weight_error"] == pytest.approx(0.5)


def test_dividend_is_cash_for_longs_and_paid_by_shorts():
    p = frame(SYNA=[100, 100, 98])
    div = frame(SYNA=[0, 0, 2])
    for side, held in ((1.0, 10), (-1.0, -10)):
        res = run(p, {0: {"SYNA": side}}, dividends=div)
        close(res.shares.iloc[2], [held])
        close(res.nav, [1000, 1000, 1000])  # the price drop and the dividend cancel
        close(res.daily["net"], [0, 0, 0])
        close(res.fractional["net"], [0, 0, 0], tol=1e-15)
    after = run(p, {2: {"SYNA": 1.0}}, dividends=div)  # bought at the ex-date close: none
    close(after.nav, [1000, 1000, 1000])


def test_split_multiplies_shares_and_pays_fractions_in_cash():
    p = frame(SYNA=[100, 100, 50, 55])
    res = run(p, {0: {"SYNA": 1.0}}, splits=frame(SYNA=[0, 0, 2, 0]))
    close(res.shares["SYNA"], [10, 10, 20, 20])
    close(res.nav, [1000, 1000, 1000, 1100])
    reverse = run(frame(SYNA=[100, 300, 330]), {0: {"SYNA": 1.0}},
                  splits=frame(SYNA=[NAN, 1 / 3, NAN]))
    # 10 shares become 3 and a third of a share, paid at 300
    close(reverse.shares["SYNA"], [10, 3, 3])
    close(reverse.nav, [1000, 1000, 3 * 330 + 100])
    close(reverse.fractional["net"], [0, 0, 0.1], tol=1e-14)


def test_total_return_prices_across_a_gap():
    c = np.array([[100.0], [NAN], [NAN], [55.0]])
    div = np.array([[0.0], [1.0], [0.0], [0.5]])   # 1 per old share, then 0.5 per new share
    ratio = np.array([[1.0], [1.0], [2.0], [1.0]])
    out = total_return_prices(c, div, ratio)
    close(out[3, 0] / out[0, 0], (2 * 55 + 1 + 2 * 0.5) / 100)
    assert np.isnan(out[1:3]).all()


def test_account_starts_with_the_capital_at_the_first_reported_day():
    p = frame(SYNA=[10, 15, 18])
    panel = synthetic_panel(p, eval_start=p.index[2])
    res = run(p, {0: {"SYNA": 1.0}}, panel=panel)
    # warm-up: 100 shares worth 1500 at the close of day 1; scaled to 1000: 66 shares, 10 cash
    close(res.shares.iloc[0], [66])
    close(res.nav, [10 + 66 * 18])
    close(res.daily["net"], [0.198])
    close(res.fractional["net"], [0.2])
    close(res.held.iloc[0], [0.99])


def random_market(rng, n_days=120, n_inst=4):
    moves = rng.normal(0.0003, 0.02, (n_days, n_inst))
    cols = [f"SYN{i}" for i in range(n_inst)]
    p = pd.DataFrame(80 * np.exp(np.cumsum(moves, axis=0)), days(n_days), cols)
    div = pd.DataFrame(0.0, p.index, cols)
    split = pd.DataFrame(0.0, p.index, cols)
    div.iloc[30, 0] = 1.5
    div.iloc[70, 1] = 2.0
    split.iloc[50, 1] = 3.0
    split.iloc[80, 2] = 0.5
    p.iloc[50:, 1] /= 3.0
    p.iloc[80:, 2] *= 2.0
    weights = pd.DataFrame(rng.uniform(-0.3, 0.6, (n_days, n_inst)), p.index, cols)
    return p, div, split, weights


def test_large_capital_and_daily_rebalancing_match_the_fractional_run():
    p, div, split, weights = random_market(np.random.default_rng(1))
    costs = Costs(0.0, borrow_bps=200.0, financing_spread=0.02)
    res = run(p, weights, costs, rf=2e-4, cash="tbill", lag=1, capital=1e13, dividends=div,
              splits=split)
    close(res.daily["net"], res.fractional["net"], tol=1e-9)
    close(res.daily["exposure"], res.fractional["exposure"], tol=1e-9)
    close(res.daily["borrow"], res.fractional["borrow"], tol=1e-12)
    close(res.daily["financing"], res.fractional["financing"], tol=1e-12)
    assert res.daily["exposure"].max() > 1
    assert res.comparison["correlation"] == pytest.approx(1.0)
    assert abs(res.comparison["tracking_difference"]) < 1e-6
    assert res.comparison["tracking_error"] < 1e-7
    dear = run(p, weights, Costs(10.0, borrow_bps=200.0, financing_spread=0.02), rf=2e-4,
               cash="tbill", lag=1, capital=1e13, dividends=div, splits=split)
    # With costs the two differ by terms of second order in the cost, and on an ex-date by the
    # cost of the extra trade: the account holds the dividend as cash, the total return reinvests.
    ex_days = np.isin(np.arange(120), [30, 70])
    gap = dear.daily["net"] - dear.fractional["net"]
    close(gap[~ex_days], 0, tol=1e-5)
    assert 1e-6 < gap[ex_days].abs().max() < 10e-4 * 0.1


def test_identities_and_cash_never_negative_at_gross_one():
    rng = np.random.default_rng(2)
    p, div, split, weights = random_market(rng)
    long_only = weights.clip(lower=0)
    long_only = long_only.div(long_only.sum(axis=1).clip(lower=1.0), axis=0)
    for target in (long_only, long_only * (np.arange(4) % 2 * 2 - 1)):
        res = run(p, target, Costs(25.0), lag=1, capital=5000.0, splits=split)
        cash = res.nav - (res.shares * p).sum(axis=1)
        assert cash.min() > -1e-6
        assert (res.shares == res.shares.round()).all().all()
    res = run(p, weights, Costs(10.0), rf=1e-4, cash="tbill", lag=1, capital=20_000.0,
              dividends=div, splits=split)
    d = res.daily
    close(d["net"], (1 + d["pre"]) * (1 - d["cost"]) - 1)
    close(res.contributions.sum() + d["cash_income"].sum() - d["financing"].sum(), d["net"].sum())
    close(d["pre"], d["gross"] - d["financing"] - d["borrow"])
    close(res.nav / res.nav.shift().fillna(20_000.0) - 1, d["net"])


def test_missing_price_and_delisting(monkeypatch):
    monkeypatch.setattr("bench.engine.END_GAP_DAYS", 0)
    p = frame(SYNA=[100, 100, NAN, 110, NAN], SYNB=[10] * 5)
    rows = {0: {"SYNA": 0.5, "SYNB": 0.5}, 2: {"SYNA": 0.0, "SYNB": 1.0}}
    with pytest.raises(MissingPrice, match="SYNA"):
        run(p, rows, delisting={"SYNA": -0.5})
    with pytest.raises(MissingPrice, match="no delisting return"):
        run(p, rows, missing="hold")
    res = run(p, rows, missing="hold", delisting={"SYNA": -0.5})
    close(res.shares["SYNA"], [5, 5, 5, 5, 0])
    close(res.shares["SYNB"], [50, 50, 100, 100, 100])  # SYNB bought although SYNA is stuck
    close(res.nav, [1000, 1000, 1000, 1050, 1050 - 0.5 * 550])
    assert res.diagnostics["n_skipped_orders"] == 1
    assert res.diagnostics["n_missing_prices"] == 1
    assert res.diagnostics["n_delistings"] == 1
    close(res.fractional["net"].iloc[3], res.daily["net"].iloc[3])


def test_split_during_a_gap_keeps_the_value():
    p = frame(SYNA=[100, NAN, 50])
    res = run(p, {0: {"SYNA": 1.0}}, missing="hold", splits=frame(SYNA=[0, 2, 0]))
    close(res.shares["SYNA"], [10, 20, 20])
    close(res.nav, [1000, 1000, 1000])


def test_ruin():
    with pytest.raises(Ruin, match="2020-01-02"):
        run(frame(SYNA=[100, 250]), {0: {"SYNA": -1.0}})


def test_bad_input():
    p = frame(SYNA=[100, 101])
    rows = {0: {"SYNA": 1.0}}
    for bad, message in (({"capital": 0.0}, "capital"),
                         ({"dividends": frame(SYNA=[-1, 0])}, "dividends"),
                         ({"splits": frame(SYNA=[-2, 0])}, "splits"),
                         ({"dividends": frame(SYNB=[1, 0])}, "unknown")):
        with pytest.raises(ValueError, match=message):
            run(p, rows, **bad)
    with pytest.raises(ValueError, match="rf"):
        run_shares(p, weights_at(p, rows), FREE, rf=pd.Series(0.0, index=p.index[:1]),
                   cash="zero")
    with pytest.raises(ValueError, match="probe"):
        run(p, rows, panel=synthetic_panel(p).with_prices(p))


def test_real_data_needs_a_panel_and_is_registered(monkeypatch):
    rows_written = []
    monkeypatch.setattr(shares_mod, "register_run",
                        lambda *a: rows_written.append(a))
    p = frame(AAA=[100, 101, 102])
    w = weights_at(p, {0: {"AAA": 1.0}})
    with pytest.raises(ValueError, match="pass panel"):
        run(p, w)
    panel = Panel(prices=p, rf=pd.Series(0.0, index=p.index), dataset="toy", kind="dev",
                  candidate="cand", eval_start=p.index[0], eval_end=p.index[-1],
                  token=panel_mod._TOKEN)
    info = RunInfo("t", "cand", "h", "dev", {})
    with pytest.raises(ValueError, match="needs info"):
        run(p, w, panel=panel)
    with pytest.raises(ValueError, match="panel's dates"):
        run(p.iloc[:2], w, panel=panel, info=info)
    res = run(p, w, panel=panel, info=info)
    (got_info, dataset, window, excess, ppy, note), = rows_written
    assert (got_info, dataset, ppy) == (info, "toy", 252)
    assert len(window) == 3 and "whole shares" in note
    close(excess, res.daily["excess"])
