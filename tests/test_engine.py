import numpy as np
import pandas as pd
import pytest

from quantdesk import metrics
from quantdesk.backtest import run_backtest
from quantdesk.data import synthetic_prices
from quantdesk.strategies import REGISTRY
from quantdesk.strategies.base import band_positions


@pytest.fixture(scope="module")
def prices():
    return synthetic_prices(["A", "B", "C", "D", "SPY"], start="2018-01-01", end="2021-12-31")


def test_no_lookahead_weights_apply_next_day(prices):
    # a weight set on day t must not earn day t's return
    w = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
    t = prices.index[100]
    w.loc[t, "A"] = 1.0
    res = run_backtest(prices, w, cost_bps=0)
    rets = prices["A"].pct_change()
    nxt = prices.index[101]
    assert res.gross_returns.loc[t] == 0
    assert res.gross_returns.loc[nxt] == pytest.approx(rets.loc[nxt])


def test_costs_charged_on_turnover(prices):
    w = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
    w.iloc[10:, 0] = 1.0
    res = run_backtest(prices, w, cost_bps=10)
    assert res.costs.sum() == pytest.approx(10 / 1e4)


def test_band_positions_enter_and_exit():
    z = pd.Series([0, 1, 2.5, 1.0, 0.3, -2.2, -1, -0.2, 0])
    pos = band_positions(z, entry=2, exit_=0.5)
    assert list(pos) == [0, 0, -1, -1, 0, 1, 1, 0, 0]


def test_metrics_basic():
    r = pd.Series([0.01, -0.005] * 300, index=pd.bdate_range("2020-01-01", periods=600))
    m = metrics.summary(r)
    assert m["max_drawdown"] < 0
    assert m["sharpe"] > 0
    assert set(["cagr", "vol", "sortino", "calmar"]) <= set(m)


@pytest.mark.parametrize("family,params", [
    ("pairs", {"pairs": [["A", "B"]], "hedge_lookback": 60, "z_lookback": 30, "entry_z": 2,
               "exit_z": 0.5, "stop_z": 4, "coint_lookback": 120, "coint_pvalue": 1.0,
               "max_hold_days": 30}),
    ("momentum", {"mode": "cross_sectional", "universe": ["A", "B", "C", "D"], "lookback": 120,
                  "skip": 21, "top_n": 2, "absolute_filter": False}),
    ("momentum", {"mode": "time_series", "universe": ["A", "B", "C", "D"], "lookback": 120,
                  "skip": 0, "vol_target": 0.1, "vol_lookback": 63, "max_leverage": 1.0}),
    ("etf_tracking", {"etf": "SPY", "constituents": ["A", "B", "C", "D"], "fit_lookback": 63,
                      "refit_every": 21, "z_lookback": 40, "entry_z": 2, "exit_z": 0.5,
                      "max_hold_days": 20}),
])
def test_strategies_run_and_respect_gross(prices, family, params):
    out = REGISTRY[family].run(prices, params)
    assert out.weights.index.equals(prices.index)
    assert np.isfinite(out.weights.values).all()
    assert out.weights.abs().sum(axis=1).max() <= 1.5
    res = run_backtest(prices, out.weights)
    assert res.returns.notna().all()


def test_etf_weights_are_out_of_sample(prices):
    # perturbing a future return must not change weights decided before it
    params = {"etf": "SPY", "constituents": ["A", "B", "C"], "fit_lookback": 63,
              "refit_every": 21, "z_lookback": 40, "entry_z": 2, "exit_z": 0.5}
    base = REGISTRY["etf_tracking"].run(prices, params).weights
    bumped = prices.copy()
    cut = prices.index[400]
    bumped.loc[cut:, "A"] *= 1.5
    alt = REGISTRY["etf_tracking"].run(bumped, params).weights
    before = prices.index[prices.index < cut]
    pd.testing.assert_frame_equal(base.loc[before], alt.loc[before])


def test_month_end_skips_unfinished_month():
    from quantdesk.strategies.base import month_end_dates
    idx = pd.bdate_range("2024-01-01", "2024-03-13")
    ends = month_end_dates(idx)
    assert list(ends.strftime("%Y-%m-%d")) == ["2024-01-31", "2024-02-29"]
