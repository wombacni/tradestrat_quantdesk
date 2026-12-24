"""The desk has two engines on purpose: ``quantdesk.backtest`` (site, strategies) and
``scripts/nl/bench/engine.py`` (pre-registered research). Where their models are the same they must
give the same daily returns to rounding; where they differ, the difference is the one stated here
and nothing else. Owner's decision of 24 Dec 2026: they are not merged.

The differences, by design:

1. Between two rebalances the research engine lets weights drift with prices; the simple one puts
   them back to the target every day without charging for it.
2. The research engine charges costs on what is really traded (drifted to target) and compounds
   them, ``(1 + pre)(1 - cost) - 1``; the simple one subtracts the cost of the change in targets.
3. The research engine can pay T-bills on cash, charges borrow and financing, books delistings
   and refuses a held position without a price; the simple one does none of this (a missing
   return counts as 0).
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quantdesk.backtest import run_backtest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "nl"))
from bench import engine, panel  # noqa: E402

DAYS = pd.bdate_range("2020-01-01", periods=750)


@pytest.fixture(scope="module")
def prices():
    rng = np.random.default_rng(7)
    r = rng.standard_t(4, (len(DAYS), 6)) * 0.01 + 0.0003
    r[300] = -0.12                                                 # a crash day
    return pd.DataFrame(50 * np.cumprod(1 + np.clip(r, -0.5, 0.5), axis=0), index=DAYS,
                        columns=[f"SYN{i}" for i in range(6)])


@pytest.fixture(scope="module")
def targets(prices):
    """New long-only weights every day, sum at most 1."""
    w = np.random.default_rng(8).random(prices.shape) + 0.05
    return pd.DataFrame(w / w.sum(axis=1, keepdims=True) * 0.95, index=DAYS,
                        columns=prices.columns)


def both(prices, weights, bps=0.0, lag=1, rf=None, cash="zero", borrow=0.0):
    simple = run_backtest(prices, weights, cost_bps=bps, lag=lag).returns
    research = engine.run_weights(panel.synthetic_panel(prices, rf), weights,
                                  engine.Costs(bps=bps, borrow_bps=borrow),
                                  cash=cash, info=None, lag=lag).daily
    return simple.reindex(DAYS).fillna(0.0), research


@pytest.mark.parametrize("lag", [0, 1, 2])
def test_same_returns_without_costs_when_weights_are_set_daily(prices, targets, lag):
    simple, research = both(prices, targets, lag=lag)
    np.testing.assert_allclose(simple, research["net"], atol=1e-12)


def test_long_short_books_differ_by_the_borrow_fee_alone(prices, targets):
    w = targets.sub(targets.mean(axis=1), axis=0)
    simple, research = both(prices, w)
    np.testing.assert_allclose(simple, research["net"], atol=1e-12)
    simple, research = both(prices, w, borrow=50.0)
    short = w.clip(upper=0).abs().sum(axis=1).shift(2).fillna(0.0)
    np.testing.assert_allclose(simple - short * 50 / 1e4 / 252, research["net"], atol=1e-12)


def test_the_cost_difference_is_the_stated_one(prices, targets):
    """Recompute the research engine's cost from the simple engine's own numbers."""
    bps, lag = 10.0, 1
    simple, research = both(prices, targets, bps=bps, lag=lag)
    r = prices.pct_change().fillna(0.0)
    fill = targets.shift(lag).fillna(0.0)
    held = fill.shift(1).fillna(0.0)
    pre = (held * r).sum(axis=1)
    drifted = held.mul(1 + r).div(1 + pre, axis=0)
    cost = (fill - drifted).abs().sum(axis=1) * bps / 1e4
    np.testing.assert_allclose((1 + pre) * (1 - cost) - 1, research["net"], atol=1e-12)
    # and it is small beside the cost itself, also on a book that trades every day
    assert abs((simple - research["net"]).sum()) < 0.1 * cost.sum()
    # with one order at the start there is nothing left to disagree about on that day
    once = targets.iloc[[0]].reindex(DAYS).ffill()
    a, b = both(prices, once, bps=bps, lag=lag)
    assert a.iloc[lag] == pytest.approx(b["net"].iloc[lag], abs=1e-12)


def test_the_monthly_difference_is_drift_alone(prices, targets):
    """Monthly weights: handing the simple engine the drifted weights closes the gap."""
    month_end = targets.groupby(targets.index.to_period("M")).tail(1)
    research = engine.run_weights(panel.synthetic_panel(prices), month_end, engine.Costs(bps=0.0),
                                  cash="zero", info=None, lag=1)
    constant = run_backtest(prices, month_end.reindex(DAYS).ffill(), cost_bps=0.0, lag=1).returns
    held = research.held.reindex(columns=prices.columns)           # start of day, drifted
    simple = run_backtest(prices, held.shift(-1), cost_bps=0.0, lag=0).returns
    net = research.daily["net"]
    np.testing.assert_allclose(simple.reindex(DAYS).fillna(0.0).iloc[:-1], net.iloc[:-1],
                               atol=1e-12)
    gap = constant.reindex(DAYS).fillna(0.0) - net
    assert gap.abs().max() > 1e-5 and abs(gap.mean() * 252) < 0.02


def test_cash_interest_is_the_only_effect_of_the_tbill_option(prices, targets):
    rf = pd.Series(0.04 / 252, index=DAYS)
    simple, research = both(prices, targets, rf=rf, cash="tbill")
    held = targets.shift(1).fillna(0.0).shift(1).fillna(0.0)
    np.testing.assert_allclose(simple + (1 - held.sum(axis=1)) * rf, research["net"], atol=1e-12)
