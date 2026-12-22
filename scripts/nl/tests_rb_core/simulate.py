"""Own simulation for the replication sets: a different cost per leg (5 bp for the French market,
ticks and fee for futures) and explicit rolls (clarification C2.5).

One day t, in this order, everything a fraction of NAV:
    w        weights held since the close of t-1; r = return of t (0 without a price)
    pre      = sum(w r) + cash, cash = max(0, 1 - long) rf if cash="tbill", else 0
    drift    = w (1 + r) / (1 + pre)
    roll     contracts stay, so the notional becomes drift x ratio and pays
             |drift| roll_old + |drift x ratio| roll_new
    order    on the fill day (decision date + lag), for legs with a price: pays
             |target - drift| side; with a roll on that day |drift| roll_old + |target| side
    net      = (1 + pre)(1 - cost) - 1; net_2x with twice the cost
Shorts are refused. Exposure above 1: with cash="zero" every leg is an excess return, so it costs
nothing more, as in ``bench.futures``; it arises from the contracts kept across a roll and from
costs, and shows in "exposure". With cash="tbill" it would be a loan, which is not modelled
(refused).

``sizing``: what the weights are after a day with costs.
    "before_cost"  targets are fractions of NAV before the day's costs, as ``bench.futures``
                   sizes contracts: w = (target or notional after roll) / (1 - cost)
    "after_cost"   targets are fractions of NAV after costs, as ``bench.engine``:
                   w = target where filled, else notional / (1 - cost)
Without rolls "after_cost" is ``engine.run_weights``; with sizing "before_cost" and
cash="zero" it is ``futures.run_futures`` in fractional contracts (both tested).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd
from bench import engine

SIZING = ("before_cost", "after_cost")


@dataclass
class Book:
    """``daily``: the engine's columns, from ``start``. ``held``: weights at the start of each
    day. ``contributions``: per leg, sum of w r minus its cost (x (1 + pre)).
    ``rolls`` and ``skipped``: what happened, by day."""

    daily: pd.DataFrame
    held: pd.DataFrame
    contributions: pd.Series
    rolls: list[dict]
    skipped: list[dict]
    unfilled: list[dict]


def _leg_returns(prices: pd.DataFrame) -> np.ndarray:
    """Return since the last price; 0 without a price and before the first."""
    filled = prices.ffill()
    ret = (filled / filled.shift(1) - 1.0).where(prices.notna(), 0.0).fillna(0.0)
    return ret.to_numpy(dtype=float)


def _matrix(market: Mapping[str, pd.DataFrame], column: str, prices: pd.DataFrame,
            dtype) -> np.ndarray:
    frame = market[column]
    if not (frame.index.equals(prices.index) and set(frame.columns) == set(prices.columns)):
        raise ValueError(f"{column}: needs the dates and legs of the prices")
    return frame[list(prices.columns)].to_numpy(dtype=dtype)


def simulate(prices: pd.DataFrame, rows: pd.DataFrame, market: Mapping[str, pd.DataFrame], *,
             rf: pd.Series, cash: str, lag: int, start, end, sizing: str) -> Book:
    """``prices``: total-return levels, day x leg. ``rows``: decision date x leg, target weights.
    ``market``: day x leg frames "priced", "side", "roll", "roll_old", "roll_new", "ratio".
    Days before ``start`` are simulated (warm-up) but not reported."""
    engine.check_options(cash, lag, "hold")
    if sizing not in SIZING:
        raise ValueError(f"sizing must be one of {SIZING}")
    dates, names = prices.index, list(prices.columns)
    first, last = engine.eval_window(dates, start, end)
    positions, values = engine.read_targets(rows, dates, names)
    target, ordered, unfilled = engine.schedule(positions, values, lag, last, dates)
    if (target < 0).any():
        raise ValueError("shorts are not modelled")
    ret = _leg_returns(prices)
    priced = _matrix(market, "priced", prices, bool)
    side = _matrix(market, "side", prices, float)
    rolls = _matrix(market, "roll", prices, bool)
    old = _matrix(market, "roll_old", prices, float)
    new = _matrix(market, "roll_new", prices, float)
    ratio = _matrix(market, "ratio", prices, float)
    rate = rf.reindex(dates).to_numpy(dtype=float)
    n_days, n = last + 1, len(names)
    columns = {name: np.zeros(n_days) for name in engine.COLUMNS
               if name not in ("net", "net_2x", "excess", "excess_2x")}
    held = np.zeros((n_days, n))
    contributions = np.zeros(n)
    rolled_log, skipped = [], []
    w = np.zeros(n)
    for i in range(n_days):
        long = w[w > 0].sum()
        if cash == "tbill" and long > 1 + 1e-9:
            raise ValueError(f"long exposure {long} above 1 on {dates[i].date()}: a loan is not "
                             "modelled")
        pnl = w * ret[i]
        cash_income = max(0.0, 1 - long) * rate[i] if cash == "tbill" else 0.0
        pre = pnl.sum() + cash_income
        drift = w * (1 + ret[i]) / (1 + pre)
        rolled = rolls[i] & priced[i]
        moved = np.where(rolled, drift * ratio[i], drift)
        fill = ordered[i] & priced[i]
        goal = np.where(fill, target[i], moved)
        opening = np.where(fill, side[i], new[i])
        cost_leg = np.where(rolled, np.abs(drift) * old[i] + np.abs(goal) * opening,
                            np.where(fill, np.abs(goal - drift) * side[i], 0.0))
        if not np.isfinite(cost_leg).all():
            raise ValueError(f"no cost for a trade on {dates[i].date()}")
        traded = np.where(rolled, np.abs(drift) + np.abs(goal),
                          np.where(fill, np.abs(goal - drift), 0.0))
        cost = cost_leg.sum()
        engine.check_costs_survivable(dates[i], cost)
        if sizing == "after_cost":
            after = np.where(fill, target[i], moved / (1 - cost))
        else:
            after = goal / (1 - cost)
        if ordered[i]:
            for j in np.flatnonzero(~priced[i] & (target[i] != drift)):
                skipped.append({"date": engine.day_text(dates[i]), "leg": names[j],
                                "decision_date": engine.day_text(dates[i - lag]),
                                "target": float(target[i, j])})
        for j in np.flatnonzero(rolled & (drift != 0)):
            rolled_log.append({"date": engine.day_text(dates[i]), "leg": names[j],
                               "weight": float(drift[j])})
        held[i] = w
        if i >= first:
            contributions += pnl - cost_leg * (1 + pre)
        for name, value in (("pre", pre), ("gross", pre), ("rf", rate[i]), ("long", long),
                            ("exposure", np.abs(w).sum()), ("cost", cost),
                            ("turnover", traded.sum()), ("cash_income", cash_income),
                            ("n_pos", np.count_nonzero(w))):
            columns[name][i] = value
        w = after
    days = dates[first : last + 1]
    daily = engine.finish_columns({name: column[first:] for name, column in columns.items()})
    return Book(pd.DataFrame(daily, index=days), pd.DataFrame(held[first:], days, names),
                pd.Series(contributions, index=names), rolled_log, skipped, unfilled)


def engine_result(book: Book, *, info, dataset: str, ppy: int, lag: int, cash: str, kind: str,
                  sizing: str) -> engine.Result:
    """``book`` as an ``engine.Result``, so that grids are collected like the engine's."""
    days = book.daily.index
    settings = {"lag": lag, "cash": cash, "ppy": ppy, "kind": kind, "sizing": sizing,
                "source": "tests_rb_core.simulate (own mixed-cost simulation)", "execution": None,
                "eval_start": engine.day_text(days[0]), "eval_end": engine.day_text(days[-1])}
    diagnostics = engine.diagnostics_of(settings, rolls=book.rolls, skipped_orders=book.skipped,
                                        unfilled=book.unfilled)
    return engine.Result(daily=book.daily, held=book.held, contributions=book.contributions,
                         diagnostics=diagnostics, info=info, dataset=dataset, ppy=ppy)
