"""Hand-calculated toy cases and a look-ahead test of the blind ``pairs_vecm`` re-implementation.

Synthetic data only. Run from the repository root:
    pytest -q scripts/nl/reimpl_pairs_vecm/test_reimpl.py
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

_spec = importlib.util.spec_from_file_location("reimpl_pairs_vecm",
                                               Path(__file__).resolve().parent / "reimpl.py")
R = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = R
_spec.loader.exec_module(R)

SD = 0.1
V = 1.0 / 6 / 20                         # value of the first pair: NAV 1, one sixth, 1/20
NONE = {"entry": 2.0, "exit": "zero", "stop": "none"}
FOUR = {"entry": 2.0, "exit": "zero", "stop": "four"}
HALF = {"entry": 2.0, "exit": "half", "stop": "none"}


def pair(x="AAA", y="BBB", beta=1.0, mu=0.0, sd=SD):
    return {"x": x, "y": y, "beta": beta, "mu": mu, "sd": sd}


def panel(z, beta=1.0, rf=0.0, extra=None):
    """AAA/BBB with BBB at 100 and AAA such that the spread's z is ``z``; NaN = no price."""
    z = np.asarray(z, float)
    cols = {"AAA": 100.0**beta * np.exp(SD * z), "BBB": np.full(len(z), 100.0)}
    cols.update(extra or {})
    names = sorted(cols)
    close = np.column_stack([cols[t] for t in names])
    dates = pd.bdate_range("2010-01-04", periods=len(z))
    return R.Panel(dates, names, close, close.copy(), np.full(close.shape, 1e8),
                   np.full(len(z), rf))


def run(p, cell=NONE, pairs=None, last=None):
    return R.simulate(p, [R.Cohort(1, last, pairs or [pair()])], cell)


def test_entry_direction_size_and_cost():
    p = panel([0.0, 1.9, 2.5, 2.5, 2.5])
    daily, trades, _ = run(p)
    (tr,) = trades
    assert (tr.entry, tr.signal, tr.side) == (3, 2, 1)          # signal z(t-1), fill at t
    assert tr.sh_x == pytest.approx(-V / 2 / p.close[3, 0])     # spread high: short x
    assert tr.sh_y == pytest.approx(V / 2 / 100.0)
    assert tr.cost == pytest.approx(5e-4 * V)
    assert daily["net"][3] == pytest.approx(-5e-4 * V)
    nav3 = 1 - 5e-4 * V
    # borrow 50 bp a year on the short value at the previous close
    assert daily["net"][4] == pytest.approx(-0.005 / 252 * (V / 2) / nav3)


def test_low_spread_buys_x_and_no_entry_at_threshold_or_above_four():
    daily, trades, _ = run(panel([-2.5, -2.5, -2.5]))
    assert trades[0].side == -1 and trades[0].sh_x > 0 > trades[0].sh_y
    for z in (2.0, 1.99, 4.5, -4.5):
        assert run(panel([z, z, z]))[1] == []


def test_beta_splits_one_to_beta():
    p = panel([2.5, 2.5, 2.5], beta=2.0)
    _, trades, _ = run(p, pairs=[pair(beta=2.0)])
    tr = trades[0]
    assert abs(tr.sh_x) * p.close[1, 0] == pytest.approx(V / 3)
    assert abs(tr.sh_y) * p.close[1, 1] == pytest.approx(2 * V / 3)


@pytest.mark.parametrize("last_z", [-0.1, 0.0])
def test_exit_zero(last_z):
    p = panel([2.5, 1.0, 0.2, last_z, last_z, last_z])
    daily, trades, _ = run(p)
    (tr,) = trades
    assert (tr.entry, tr.exit, tr.reason) == (1, 4, "exit")
    gain = tr.sh_x * (p.close[4, 0] - p.close[1, 0])
    assert tr.pnl == pytest.approx(gain) and gain > 0
    exit_cost = 5e-4 * (abs(tr.sh_x) * p.close[4, 0] + tr.sh_y * 100.0)
    assert tr.cost == pytest.approx(5e-4 * V + exit_cost)
    nav = np.prod(1 + daily["net"][1:])
    assert nav - 1 == pytest.approx(tr.pnl - tr.cost - tr.borrow, rel=1e-12)


@pytest.mark.parametrize("path, exit_row", [
    ([2.5, 0.6, 0.49, 0.49, 0.49], 3), ([2.5, -0.8, -0.8, -0.8, -0.8], 2),
    ([-2.5, -0.6, -0.49, -0.49, -0.49], 3), ([-2.5, 0.8, 0.8, 0.8, 0.8], 2),
])
def test_exit_half_also_beyond(path, exit_row):
    _, trades, _ = run(panel(path), HALF)
    assert [(t.entry, t.exit) for t in trades] == [(1, exit_row)]


def test_one_change_of_state_a_day():
    _, trades, _ = run(panel([2.5, -2.5, -2.5, -2.5]))
    assert [(t.entry, t.exit, t.side) for t in trades] == [(1, 2, 1), (3, -1, -1)]


def test_stop_four_closes_and_blocks_until_below_entry():
    z = [2.5, 4.5, 3.0, 1.0, 2.5, 2.5, 2.5]
    _, trades, _ = run(panel(z), FOUR)
    assert [(t.entry, t.exit, t.reason) for t in trades] == [(1, 2, "stop"), (5, -1, "open")]
    _, trades, _ = run(panel(z), NONE)          # no stop: the first position is simply held
    assert [(t.entry, t.exit) for t in trades] == [(1, -1)]


def test_above_four_while_flat():
    z = [4.5, 3.0, 3.0, 1.0, 3.0, 3.0]
    assert [t.entry for t in run(panel(z), NONE)[1]] == [2]
    assert [t.entry for t in run(panel(z), FOUR)[1]] == [5]   # choice: flat pairs block too


def test_forced_close_on_the_last_session_and_no_entry_then():
    daily, trades, _ = run(panel([2.5] * 6), last=3)
    assert [(t.entry, t.exit, t.reason) for t in trades] == [(1, 3, "end")]
    assert daily["gross"][3] == 0
    assert run(panel([0.0, 0.0, 2.5, 2.5, 2.5]), last=3)[1] == []


def test_later_pair_is_sized_on_the_cohort_capital_of_the_day_before():
    z = [2.5, 1.5, 1.5, 1.5]
    ccc = 100.0 * np.exp(SD * np.array([0.0, 0.0, 2.5, 2.5]))
    p = panel(z, extra={"CCC": ccc})
    _, trades, _ = run(p, pairs=[pair(), pair(x="BBB", y="CCC")])
    first, second = trades
    assert (first.entry, second.entry) == (1, 3)
    pnl = first.sh_x * (p.close[2, 0] - p.close[1, 0])
    borrow = 0.005 / 252 * (V / 2)
    capital = 1 / 6 - 5e-4 * V + pnl - borrow
    # sizing on day 3 uses the capital at the close of day 2
    assert second.capital == pytest.approx(capital, rel=1e-12)
    assert abs(second.sh_x) * 100.0 == pytest.approx(capital / 20 / 2)


def test_cohort_reset_to_one_sixth_of_nav():
    z = [2.5, 0.5, 0.5, 0.5, 0.5, 0.5, 2.5, 2.5, 2.5]
    p = panel(z, rf=1e-4)
    cohorts = [R.Cohort(1, 6, [pair()])] + [R.Cohort(t, None, []) for t in range(2, 7)]
    cohorts.append(R.Cohort(7, None, [pair()]))            # seventh cohort takes slot 0
    daily, trades, _ = R.simulate(p, cohorts, NONE)
    assert [(t.cohort, t.entry, t.exit) for t in trades] == [(1, 1, 6), (7, 7, -1)]
    nav6 = np.prod(1 + daily["net"][1:7])
    assert trades[1].capital == pytest.approx(nav6 / 6, rel=1e-12)


def test_idle_cash_earns_the_bill_on_nav_minus_long_value():
    p = panel([2.5, 2.5, 2.5], rf=1e-4)
    daily, trades, _ = run(p)
    assert daily["cash"][1] == pytest.approx(1e-4)          # nothing held over night yet
    nav1 = 1 + 1e-4 - 5e-4 * V
    long_value = trades[0].sh_y * 100.0
    assert daily["cash"][2] == pytest.approx((nav1 - long_value) * 1e-4 / nav1)
    assert daily["net"][2] == pytest.approx(
        ((nav1 - long_value) * 1e-4 - 0.005 / 252 * V / 2) / nav1)


def test_entry_and_exit_wait_for_a_price():
    nan = np.nan
    _, trades, cases = run(panel([2.5, nan, 2.5, 2.5]))
    # day 1: no close, no entry; day 2 has no signal (no close on day 1); day 3 looks again
    assert [t.entry for t in trades] == [3]
    assert [c["case"] for c in cases] == ["entry_not_made"]
    _, trades, cases = run(panel([2.5, -1.0, nan, 3.0, 3.0]))
    # exit signalled on day 2 (z of day 1), no close: the order waits
    assert [(t.entry, t.exit, t.reason) for t in trades][0] == (1, 3, "exit")
    assert cases[0]["case"] == "exit_waits"


def test_no_price_for_five_sessions():
    nan = np.nan
    p = panel([-2.5, -2.5, nan, nan, nan, nan, nan, nan])
    daily, trades, cases = run(p)
    (tr,) = trades
    assert (tr.entry, tr.exit, tr.reason) == (1, 6, "no_price")     # fifth missing session
    value = tr.sh_x * p.close[1, 0]
    assert value > 0 and tr.pnl == pytest.approx(-0.30 * value)     # long leg -30 per cent
    assert tr.exit_px_x == pytest.approx(0.7 * p.close[1, 0])
    assert cases[-1]["case"] == "no_price_close"
    short = panel([2.5, 2.5, nan, nan, nan, nan, nan, nan])
    assert run(short)[1][0].pnl == pytest.approx(0.0)                # short leg 0 per cent


def test_ranking_two_per_stock_twenty_at_most_ties_by_ticker():
    x = ["A", "A", "A", "B"]
    y = ["B", "C", "D", "C"]
    assert R.rank_pairs(x, y, np.array([30.0, 40.0, 30.0, 20.0])) == [1, 0, 3]
    xs = [f"S{i:02d}" for i in range(30)]
    ys = [f"T{i:02d}" for i in range(30)]
    assert R.rank_pairs(xs, ys, np.ones(30)) == list(range(20))


def test_universe_filters():
    n = 300
    dates = pd.bdate_range("2009-01-01", periods=n)
    names = ["DV", "GAP", "LOW", "NOSEC", "OK"]
    close = np.full((n, 5), 50.0)
    raw, dv = close.copy(), np.full((n, 5), 3e7)
    dv[-60:, 0] = 2e7                                       # median not above 20M
    close[-100, 1] = np.nan
    raw[-1, 2] = 5.0                                        # not above 5 USD
    p = R.Panel(dates, names, close, raw, dv, np.zeros(n))
    sectors = {t: "S" for t in names if t != "NOSEC"}
    assert R.eligible(p, n - 1, names, sectors) == ["OK"]


def test_corrections_scale_the_days_before():
    df = pd.DataFrame({"close": [10.0, 20.0, 22.0], "close_raw": [10.0, 20.0, 22.0]},
                      index=pd.to_datetime(["2016-07-01", "2016-07-05", "2016-07-06"]))
    out = R.apply_corrections(df, "DHR", [{"ticker": "DHR", "date": "2016-07-05",
                                           "action": "set_return", "value": 0.25}])
    assert out["close"].tolist() == pytest.approx([16.0, 20.0, 22.0])
    assert out["close_raw"].tolist() == [10.0, 20.0, 22.0]


def test_schedule_six_months():
    dates = pd.bdate_range("2004-01-01", "2005-06-30")
    sched = R.cohort_schedule(dates)
    assert dates[sched[0].fill] == pd.Timestamp("2004-08-02")
    assert dates[sched[0].last] == pd.Timestamp("2005-01-31")
    by_month = {dates[s.fill].strftime("%Y-%m"): s.last for s in sched}
    assert by_month["2005-01"] == len(dates) - 1            # ends on the last day of the data
    assert by_month["2005-02"] is None


# ------------------------------------------------------------------- statistics and look-ahead
def cointegrated(n_names, length, seed, extra_lag=0.0):
    rng = np.random.default_rng(seed)
    factor = np.cumsum(rng.normal(0, 0.012, length))
    out = []
    for _ in range(n_names):
        e = np.zeros(length)
        for t in range(2, length):
            e[t] = 0.9 * e[t - 1] + extra_lag * (e[t - 1] - e[t - 2]) + rng.normal(0, 0.008)
        out.append(4.0 + factor * rng.uniform(0.8, 1.2) + e)
    return np.array(out)


def test_fast_statistics_equal_statsmodels():
    xs, ys = [], []
    for seed in range(12):
        a, b = cointegrated(2, 252, seed, extra_lag=0.35 if seed % 2 else 0.0)
        xs.append(a)
        ys.append(b)
        rng = np.random.default_rng(100 + seed)
        xs.append(4 + np.cumsum(rng.normal(0, 0.01, 252)))
        ys.append(3 + np.cumsum(rng.normal(0, 0.02, 252)))
    res = R.compare_windows(np.array(xs), np.array(ys))
    assert res["p_differs"] == res["rank_differs"] == res["keep_differs"] == 0
    assert res["p_above_1"] > 0 and res["p_above_1"] < res["windows"] and res["kept"] > 0
    assert max(res["max_rel_diff"].values()) < 1e-6


def synthetic_market(seed=5):
    dates = pd.bdate_range("2003-01-01", "2006-06-30")
    names = [f"{s}{i}" for s in "AB" for i in range(6)]
    logs = np.vstack([cointegrated(6, len(dates), seed), cointegrated(6, len(dates), seed + 1)])
    close = np.exp(logs.T)
    p = R.Panel(dates, names, close, close.copy(), np.full(close.shape, 5e7),
                np.full(len(dates), 5e-5))
    return p, {t: t[0] for t in names}


def pipeline(p, sectors, cell):
    sched = R.cohort_schedule(p.dates)
    members = [list(p.tickers)] * len(sched)
    pairs, _, _ = R.select_all(p, sched, members, sectors)
    daily, trades, _ = R.simulate(p, R.build_cohorts(p, sched, pairs), cell)
    return pairs, daily, trades


@pytest.mark.parametrize("cell", [R.GRID[0], R.GRID[-1]])
def test_look_ahead(cell):
    p, sectors = synthetic_market()
    k = int(p.dates.searchsorted(pd.Timestamp("2005-06-15")))
    rng = np.random.default_rng(9)
    noisy = p.close.copy()
    noisy[k + 1:] *= np.exp(rng.normal(0, 0.2, noisy[k + 1:].shape))
    q = R.Panel(p.dates, p.tickers, noisy, noisy.copy(), p.dollars, p.rf)
    pa, da, ta = pipeline(p, sectors, cell)
    pb, db, tb = pipeline(q, sectors, cell)
    cut = p.dates[k + 1]
    pd.testing.assert_frame_equal(pa[pa["cohort"] <= cut].reset_index(drop=True),
                                  pb[pb["cohort"] <= cut].reset_index(drop=True))
    assert len(pa[pa["cohort"] <= cut]) > 20
    np.testing.assert_array_equal(da["net"][: k + 1], db["net"][: k + 1])

    def decided(trades):
        return [(t.cohort, t.x, t.y, t.side, t.entry, t.exit if 0 <= t.exit <= k + 1 else None)
                for t in trades if t.signal <= k]

    assert decided(ta) == decided(tb) and len(decided(ta)) > 10
    assert not np.allclose(da["net"][k + 1:], db["net"][k + 1:], equal_nan=True)
