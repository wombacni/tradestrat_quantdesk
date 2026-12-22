"""Small tests of the mom_div re-implementation, on synthetic data only.

PYTHONPATH=scripts/nl/data:. pytest -q scripts/nl/reimpl_mom_div
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reimpl as R  # noqa: E402

from quantdesk.strategies.momentum_rotation import tbill_daily  # noqa: E402


def synthetic(n_names=260, start="2000-01-03", end="2005-06-30", seed=1, late=()):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start, end)
    frames = {}
    for k in range(n_names):
        px = 50.0 * np.cumprod(1.0 + rng.normal(0.0004, 0.02, len(dates)))
        px = np.maximum(px, 6.0)
        f = pd.DataFrame({"close": px, "close_raw": px, "volume": 2e6}, index=dates)
        if k in late:
            f = f.iloc[-500:]
        frames[f"S{k:03d}"] = f
    etf = 100.0 * np.cumprod(1.0 + rng.normal(0.0003, 0.01, (len(dates), 4)), axis=0)
    rf = np.full(len(dates), 0.02 / 252)
    return R.build_market(dates, frames, rf, etf)


def scramble_after(m, i, seed=7):
    """A copy of the market in which everything after row ``i`` is different."""
    rng = np.random.default_rng(seed)
    frames = {}
    for k, t in enumerate(m.tickers):
        f = pd.DataFrame({"close": m.adj[:, k], "close_raw": m.raw[:, k], "volume": 2e6},
                         index=m.dates).dropna()
        after = f.index > m.dates[i]
        f.loc[after] = f.loc[after].to_numpy() * rng.uniform(0.01, 30.0, (after.sum(), 3))
        frames[t] = f
    etf, rf = m.etf.copy(), m.rf.copy()
    etf[i + 1:] *= rng.uniform(0.5, 1.5, etf[i + 1:].shape)
    rf[i + 1:] *= 5.0
    return R.build_market(m.dates, frames, rf, etf)


def test_no_look_ahead_in_scores_and_universe():
    m = synthetic(late=(3, 4))
    i = R.fill_days(m.dates)[14][0] - 1
    other = scramble_after(m, i)
    members = m.tickers
    c0, c1 = R.eligible(m, i, members), R.eligible(other, i, members)
    assert len(c0) > 200
    np.testing.assert_array_equal(c0, c1)
    s0, s1 = R.scores(m, i, c0), R.scores(other, i, c1)
    for key in s0:
        np.testing.assert_allclose(s0[key], s1[key], rtol=1e-9, equal_nan=True)


def test_no_look_ahead_in_targets():
    m = synthetic(n_names=230, end="2004-06-30")
    fills = R.fill_days(m.dates)
    t = fills[9][0]
    other = scramble_after(m, t - 1)
    members = lambda d: m.tickers  # noqa: E731
    a, b = R.strategy_targets(m, members), R.strategy_targets(other, members)
    for name, targets in a["targets"].items():
        for row, w in targets.items():
            if row <= t:
                np.testing.assert_array_equal(w, b["targets"][name][row])
    five_a, five_b = R.five_name_targets(m, members)[0], R.five_name_targets(other, members)[0]
    for row in [r for r in five_a if r <= t]:
        np.testing.assert_allclose(five_a[row], five_b[row], rtol=1e-9)


def test_late_listing_gets_median_residual_rank_and_needs_253_closes():
    m = synthetic(late=(0, 1))
    i = len(m.dates) - 1
    c = R.eligible(m, i, m.tickers)
    assert {0, 1} <= set(c)                         # 500 closes: eligible, but not 36 blocks
    resid = R.residual_momentum(m, i, c)
    assert np.isnan(resid[:2]).all() and np.isfinite(resid[2:]).all()
    pct = R.residual_percentile(resid)
    assert pct[0] == pct[1] == pytest.approx((len(c) + 1) / (2 * len(c)))
    early = len(m.dates) - 300                      # here the late names have 200 closes
    assert not {0, 1} & set(R.eligible(m, early, m.tickers))


def test_residual_momentum_against_a_direct_regression():
    m = synthetic(n_names=3)
    i = 1100
    got = R.residual_momentum(m, i, np.array([0]))[0]
    rows = []
    for k in range(1, 37):
        a, b = i - 21 * k, i - 21 * (k - 1)
        bill = np.prod(1.0 + m.rf[a + 1:b + 1]) - 1.0
        spy, iwm, iwd, iwf = m.etf[b] / m.etf[a] - 1.0
        rows.append((m.adj[b, 0] / m.adj[a, 0] - 1.0 - bill, 1.0, spy - bill, iwm - spy,
                     iwd - iwf))
    y, x = np.array(rows)[:, 0], np.array(rows)[:, 1:]
    e = (y - x @ np.linalg.solve(x.T @ x, x.T @ y))[1:12]
    assert got == pytest.approx(e.sum() / e.std(ddof=1))


def test_keep_band_and_ties_by_ticker():
    ranked = R.ranking(np.array([0.5, 0.9, 0.5, 0.1]), np.array([0, 1, 2, 3]))
    assert ranked == [1, 0, 2, 3]
    assert R.renew([], list(range(10)), 3) == [0, 1, 2]
    assert R.renew([5, 6, 9], list(range(10)), 3) == [5, 0, 1]     # rank 6 stays, 7 goes


def test_fill_days_are_sessions_1_6_11_16():
    dates = pd.bdate_range("2004-01-01", "2004-03-31")
    fills = R.fill_days(dates)
    jan = [dates[t] for t, _ in fills if dates[t].month == 1]
    assert jan == [dates[0], dates[5], dates[10], dates[15]]
    assert [j for _, j in fills[:5]] == [1, 2, 3, 4, 1]


def test_engine_drift_cost_missing_and_delisting():
    adj = np.array([[10.0, 10.0, 10.0],
                    [11.0, 10.0, 10.0],
                    [12.1, np.nan, 10.0],
                    [12.1, 12.0, np.nan],
                    [12.1, 12.0, np.nan]])
    ret, has, gone = R.returns_and_delisting(adj)
    assert gone.tolist() == [-1, -1, 3]
    assert ret[2, 1] == 0.0 and ret[3, 1] == pytest.approx(0.2) and ret[3, 2] == -0.30
    rf = np.full(5, 0.001)
    half = np.array([0.5, 0.25, 0.25])
    targets = {0: half, 2: np.array([0.0, 0.9, 0.1])}
    out = R.simulate(ret, has, gone, rf, targets, 5.0)
    assert out.net[0] == pytest.approx((1 + 0.001) * (1 - 5e-4) - 1)     # all cash, then buy
    pre = 0.5 * 0.1
    assert out.net[1] == pytest.approx(pre)
    w1 = half * np.array([1.1, 1.0, 1.0]) / (1 + pre)
    pre2 = w1[0] * 0.1
    w2 = w1 * np.array([1.1, 1.0, 1.0]) / (1 + pre2)
    turn = w2[0] + abs(0.1 - w2[2])                  # name 1 has no price: not traded
    assert out.turnover[2] == pytest.approx(turn)
    assert out.net[2] == pytest.approx((1 + pre2) * (1 - turn * 5e-4) - 1)
    long3 = w2[1] + 0.1
    pre3 = w2[1] * 0.2 + 0.1 * -0.30 + (1 - long3) * 0.001
    assert out.net[3] == pytest.approx(pre3)
    assert out.n_pos[4] == 1                         # the delisted name is now cash


def test_price_correction_changes_only_the_event_return():
    f = pd.DataFrame({"close": [10.0, 11.0, 16.0, 17.0]},
                     index=pd.bdate_range("2016-01-04", periods=4))
    g = R.apply_set_return(f, f.index[2], 0.02)
    r0, r1 = f.close.pct_change(), g.close.pct_change()
    assert r1.iloc[2] == pytest.approx(0.02)
    np.testing.assert_allclose(r1.drop(f.index[2]).iloc[1:], r0.drop(f.index[2]).iloc[1:])


def test_tbill_matches_the_library():
    idx = pd.bdate_range("2010-01-04", periods=40)
    rates = pd.Series(np.linspace(0.1, 2.0, 30), index=idx[:30])
    rates.iloc[5] = np.nan
    np.testing.assert_allclose(R.tbill(rates, idx), tbill_daily(rates, idx).to_numpy())
