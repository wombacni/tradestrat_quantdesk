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


PULLBACK = {"universe": ["A", "B", "C", "D"], "top_pct": 0.5, "trend_filter": "none",
            "trigger": "breakout", "slots": 2, "min_history": 200}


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


# constructed-path tests of the pullback rules: tests/test_pullback.py


def test_opening_strategies_on_synthetic_bars():
    from quantdesk.data import synthetic_intraday_ohlc
    bars = synthetic_intraday_ohlc("SPY", "US", days=60)
    mod = REGISTRY["opening"]
    for params in ({"market": "US", "ticker": "SPY", "mode": "orb", "or_minutes": 5,
                    "stop_atr": 0.1, "target_r": None, "cost_bps": 1},):
        out = mod.run_intraday(bars, params)
        assert len(out.returns) >= 55 and out.returns.abs().max() < 0.1
        assert out.extras["stats"]["trades"] > 0
        assert mod.rules(params)


def test_opening_bias_uses_only_first_minutes():
    # changing the last hour must not change the opening range or its bias
    from quantdesk.data import synthetic_intraday_ohlc
    bars = synthetic_intraday_ohlc("SPY", "US", days=30)
    p = {"market": "US", "ticker": "SPY", "mode": "orb", "or_minutes": 5, "stop_atr": 0.1,
         "target_r": None, "cost_bps": 0}
    a = REGISTRY["opening"].run_intraday(bars, p).extras["sessions"]
    b2 = bars.copy()
    last_day = b2.index.normalize().max()
    late = (b2.index.normalize() == last_day) & (b2.index.time >= pd.Timestamp("15:55").time())
    b2.loc[late, ["open", "high", "low", "close"]] *= 1.03
    b = REGISTRY["opening"].run_intraday(b2, p).extras["sessions"]
    assert a[0]["date"] == b[0]["date"] and a[0]["first"] == b[0]["first"]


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


def test_count_openings_weights_fallback():
    from quantdesk.strategies.base import count_openings
    idx = pd.bdate_range("2024-01-01", periods=9)
    w = pd.DataFrame({"A": [0, 0.1, 0.2, 0.3, 0, 0, -0.1, -0.2, 0.0],
                      "B": 0.0}, index=idx)
    # A: entry, resize, resize, exit, short entry, resize, exit -> 2 openings
    assert count_openings(w) == 2
    flip = pd.DataFrame({"A": [0.1, 0.1, -0.1, -0.1]}, index=idx[:4])
    assert count_openings(flip) == 2  # opening on day one, then a sign flip
    assert count_openings(pd.DataFrame()) == 0


def test_pairs_like_daily_drift_is_one_trade():
    from quantdesk import research
    from quantdesk.strategies.base import StrategyOutput
    idx = pd.bdate_range("2024-01-01", periods=30)
    wa = pd.Series(0.0, index=idx)
    wa.iloc[5:20] = 0.3 + 0.01 * np.arange(15)   # hedge ratio drifts every day while open
    w = pd.DataFrame({"A": wa, "B": -wa * 0.8})
    px = pd.DataFrame(100.0, index=idx, columns=["A", "B"])
    out = StrategyOutput(weights=w)
    assert int((w.diff().abs().sum(axis=1) > 1e-9).sum()) > 10  # the old, misleading count
    s = {"params": {}, "research": {"split": "2024-01-20", "grid": {"x": [1]}}}
    res = research.run_research(s, lambda p, q: out, px, 5)
    assert res["trials"][0]["trades"] == 2  # one per leg: the weights fallback counts per asset


def test_research_uses_strategy_reported_trades():
    from quantdesk import research
    from quantdesk.strategies.base import StrategyOutput
    idx = pd.bdate_range("2024-01-01", periods=30)
    w = pd.DataFrame({"A": 0.1, "B": -0.1}, index=idx)
    px = pd.DataFrame(100.0, index=idx, columns=["A", "B"])
    s = {"params": {}, "research": {"split": "2024-01-20", "grid": {"x": [1]}}}
    res = research.run_research(
        s, lambda p, q: StrategyOutput(weights=w, extras={"n_trades": 7}), px, 5)
    assert res["trials"][0]["trades"] == 7


def test_strategies_report_n_trades(prices):
    pp = {"pairs": [["A", "B"]], "hedge_lookback": 60, "z_lookback": 30, "entry_z": 1.5,
          "exit_z": 0.5, "stop_z": 4, "coint_lookback": 120, "coint_pvalue": 1.0,
          "min_half_life": 0, "max_half_life": 1e9, "max_hold_days": 30}
    out = REGISTRY["pairs"].run(prices, pp)
    # one entry into a spread (two legs) is one trade, however much the weights drift
    assert out.extras["n_trades"] == out.extras["pairs"][0]["trades"] > 0
    assert out.extras["n_trades"] < int((out.weights.diff().abs().sum(axis=1) > 1e-9).sum())
    pb = REGISTRY["trend_pullback"].run(prices, PULLBACK)
    assert pb.extras["n_trades"] == pb.extras["stats"]["trades"]


def test_lag_one_is_lag_zero_weights_shifted_one_more_day(prices):
    rng = np.random.default_rng(3)
    w = pd.DataFrame(rng.uniform(0, 0.25, size=prices.shape), index=prices.index,
                     columns=prices.columns)
    r0 = run_backtest(prices, w, cost_bps=5, lag=0)
    r1 = run_backtest(prices, w, cost_bps=5, lag=1)
    r0s = run_backtest(prices, w.shift(1), cost_bps=5, lag=0)
    pd.testing.assert_series_equal(r1.returns, r0s.returns)
    common = r1.weights.index.intersection(r0.weights.index)[1:]
    pd.testing.assert_frame_equal(r1.weights.loc[common], r0.weights.shift(1).loc[common])
    # a weight set on day t is filled at the close of t+1 and earns from t+2
    w2 = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
    t = prices.index[100]
    w2.loc[t, "A"] = 1.0
    res = run_backtest(prices, w2, cost_bps=0, lag=1)
    ra = prices["A"].pct_change()
    assert res.gross_returns.loc[prices.index[101]] == 0
    assert res.gross_returns.loc[prices.index[102]] == pytest.approx(ra.loc[prices.index[102]])
    with pytest.raises(ValueError):
        run_backtest(prices, w2, lag=-1)


def test_sortino_is_the_same_number_as_in_the_tear_sheet():
    from quantdesk import tearsheet

    r = pd.Series(np.random.default_rng(3).normal(0.0005, 0.01, 500),
                  index=pd.bdate_range("2024-01-01", periods=500))
    down = np.sqrt((np.minimum(r, 0) ** 2).mean() * 252)
    assert metrics.summary(r)["sortino"] == pytest.approx(r.mean() * 252 / down)
    assert metrics.summary(r)["sortino"] == pytest.approx(tearsheet.perf_stats(r)["sortino"])
