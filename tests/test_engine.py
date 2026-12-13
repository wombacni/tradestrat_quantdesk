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


PULLBACK = {"universe": ["A", "B", "C", "D"], "lookback": 120, "min_return": 0.05, "retrace": 0.2,
            "max_retrace": 1.0, "fast": 10, "slow": 30, "max_positions": 2}


@pytest.mark.parametrize("family,params", [
    ("pairs", {"pairs": [["A", "B"]], "hedge_lookback": 60, "z_lookback": 30, "entry_z": 2,
               "exit_z": 0.5, "stop_z": 4, "coint_lookback": 120, "coint_pvalue": 1.0,
               "min_half_life": 0, "max_half_life": 1e9, "max_hold_days": 30}),
    ("trend_pullback", PULLBACK),
])
def test_strategies_run_and_respect_gross(prices, family, params):
    out = REGISTRY[family].run(prices, params)
    assert out.weights.index.equals(prices.index)
    assert np.isfinite(out.weights.values).all()
    assert out.weights.abs().sum(axis=1).max() <= 1.5
    res = run_backtest(prices, out.weights)
    assert res.returns.notna().all()
    assert REGISTRY[family].rules(params)


def test_pullback_trades_and_no_lookahead(prices):
    base = REGISTRY["trend_pullback"].run(prices, PULLBACK)
    assert base.extras["stats"]["trades"] > 0
    cut = prices.index[500]
    bumped = prices.copy()
    bumped.loc[cut:, ["A", "B"]] *= 0.5
    alt = REGISTRY["trend_pullback"].run(bumped, PULLBACK).weights
    before = prices.index[prices.index < cut]
    pd.testing.assert_frame_equal(base.weights.loc[before], alt.loc[before])


def test_pullback_exits_below_correction_low():
    idx = pd.bdate_range("2020-01-01", periods=400)
    up = np.linspace(100, 160, 200)                    # +60 % trend
    down = np.linspace(160, 130, 60)                   # 50 % retrace
    rec = np.linspace(130, 150, 80)                    # recovery: fast MA crosses up
    crash = np.linspace(150, 120, 60)                  # breaks the low at 130
    px = pd.DataFrame({"X": np.r_[up, down, rec, crash]}, index=idx)
    p = {**PULLBACK, "universe": ["X"], "lookback": 300, "min_return": 0.3, "retrace": 0.33,
         "fast": 10, "slow": 30, "max_positions": 1}
    w = REGISTRY["trend_pullback"].run(px, p).weights["X"]
    assert w.max() == 1.0
    first_in = w[w > 0].index[0]
    assert px.loc[first_in, "X"] > 130                 # entered after the low
    exit_day = w[(w.shift(1) > 0) & (w == 0)].index[0]
    assert px.loc[exit_day, "X"] < 130                 # left on the close below the low


def test_opening_strategies_on_synthetic_bars():
    from quantdesk.data import synthetic_intraday_ohlc
    bars = synthetic_intraday_ohlc("SPY", "US", days=60)
    mod = REGISTRY["opening"]
    for params in ({"market": "US", "ticker": "SPY", "mode": "intraday_momentum",
                    "first_minutes": 30, "last_minutes": 30, "min_move": 0.0, "cost_bps": 1},
                   {"market": "US", "ticker": "SPY", "mode": "orb", "or_minutes": 5,
                    "stop_atr": 0.1, "target_r": None, "cost_bps": 1}):
        out = mod.run_intraday(bars, params)
        assert len(out.returns) >= 55 and out.returns.abs().max() < 0.1
        assert out.extras["stats"]["trades"] > 0
        assert mod.rules(params)


def test_opening_bias_uses_only_first_minutes():
    # changing the last hour must not change the trade direction
    from quantdesk.data import synthetic_intraday_ohlc
    bars = synthetic_intraday_ohlc("SPY", "US", days=30)
    p = {"market": "US", "ticker": "SPY", "mode": "intraday_momentum", "first_minutes": 30,
         "last_minutes": 30, "min_move": 0.0, "cost_bps": 0}
    a = REGISTRY["opening"].run_intraday(bars, p).extras["sessions"]
    b2 = bars.copy()
    last_day = b2.index.normalize().max()
    late = (b2.index.normalize() == last_day) & (b2.index.time >= pd.Timestamp("15:55").time())
    b2.loc[late, ["open", "high", "low", "close"]] *= 1.03
    b = REGISTRY["opening"].run_intraday(b2, p).extras["sessions"]
    assert a[0]["date"] == b[0]["date"] and a[0]["side"] == b[0]["side"]
    assert a[0]["ret"] != b[0]["ret"]


def test_deflated_sharpe_penalises_many_trials():
    from quantdesk import research
    rng = np.random.default_rng(0)
    r = pd.Series(rng.normal(0.0004, 0.01, 1500), index=pd.bdate_range("2015-01-01", periods=1500))
    few = research.deflated_sharpe(r, [0.5, 0.6])
    many = research.deflated_sharpe(r, list(rng.normal(0, 0.6, 200)))
    assert 0 <= many < few <= 1


def test_research_grid_runs(prices):
    from quantdesk import research
    grid = {"retrace": [0.2, 0.33], "fast__slow": [[10, 30], [20, 60]]}
    s = {"params": PULLBACK, "research": {"split": "2020-01-01", "grid": grid}}
    res = research.run_research(s, REGISTRY["trend_pullback"].run, prices, 5)
    assert res["n_trials"] == 4 and res["best"]["params"]["retrace"] in (0.2, 0.33)


def test_month_end_skips_unfinished_month():
    from quantdesk.strategies.base import month_end_dates
    idx = pd.bdate_range("2024-01-01", "2024-03-13")
    ends = month_end_dates(idx)
    assert list(ends.strftime("%Y-%m-%d")) == ["2024-01-31", "2024-02-29"]
