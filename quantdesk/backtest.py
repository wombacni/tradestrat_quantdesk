"""Vectorised daily backtester.

Convention (the one rule that prevents look-ahead bias):
a strategy returns *target weights* computed with information up to and
including the close of day ``t``. Those weights are held from the close of ``t``
to the close of ``t+1``, so they earn day ``t+1``'s return. Costs are charged on
the change in weights (turnover) at the moment of trading.

Execution lag (``lag``, default 0): ``lag=1`` is the implementable version for any rule whose signal
needs the day-t close (an order for the close must be in by 15:50 ET, see docs/RESULTS.md). The
weights computed at the close of ``t`` are then traded at the close of ``t+1`` (the signal used data
through ``t`` only, the fill is one day later) and earn from ``t+2``. ``lag=1`` is exactly the
``lag=0`` weights shifted one more trading day.

Weights are fractions of capital: +0.5 = long half the book, -0.5 = short half.
Unallocated capital earns zero (no cash yield modelled yet - see roadmap).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class BacktestResult:
    returns: pd.Series                 # daily net strategy returns
    gross_returns: pd.Series
    weights: pd.DataFrame              # weights actually held each day
    turnover: pd.Series
    costs: pd.Series
    extras: dict = field(default_factory=dict)

    @property
    def equity(self) -> pd.Series:
        return (1 + self.returns).cumprod()


def run_backtest(prices: pd.DataFrame, target_weights: pd.DataFrame,
                 cost_bps: float = 5.0, lag: int = 0) -> BacktestResult:
    if lag < 0:
        raise ValueError("lag must be >= 0")
    prices = prices.sort_index()
    asset_rets = prices.pct_change(fill_method=None).fillna(0.0)
    w = target_weights.reindex(prices.index).reindex(columns=prices.columns).fillna(0.0)
    if lag:
        w = w.shift(lag).fillna(0.0)                   # signal at t, fill at the close of t+lag

    held = w.shift(1).fillna(0.0)                      # weights decided at t-1 close
    gross = (held * asset_rets).sum(axis=1)

    turnover = w.diff().abs().sum(axis=1)
    turnover.iloc[0] = w.iloc[0].abs().sum()
    costs = turnover * cost_bps / 1e4
    # cost of trading at close t is realised in day t's P&L
    net = gross - costs

    first = w.abs().sum(axis=1).gt(0).idxmax() if w.abs().values.any() else w.index[0]
    sl = slice(first, None)
    return BacktestResult(
        returns=net.loc[sl], gross_returns=gross.loc[sl], weights=held.loc[sl],
        turnover=turnover.loc[sl], costs=costs.loc[sl],
    )
