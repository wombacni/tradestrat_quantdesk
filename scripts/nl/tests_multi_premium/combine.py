"""The replication "core_and_trend_before_etfs" (prereg "Replication", C17.9).

Two daily excess-return series, K1 in its three-asset futures form (French dates) and K2 on futures
set 1, held in shares by the book's rule (``rule.share_path``): budgets 1 and 1, no caps, floor 6%,
band 2%, sd_252 and sd_756. No netting, no overlays, rf = 0. Resets cost nothing in the headline;
``cost_bps`` charges the change of the shares beside it. Double cost uses the series' own net_2x.

Timing: the return of day t is earned by the shares after the close of t-1. The first order is
decided at the close of the session before the replication's first day and filled on that day.
All returns here are excess returns, "net" included. ``trend`` must not start before ``core``.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
from bench import engine, series, sleeves

from tests_multi_premium import PARAMS, rule

SETTINGS = PARAMS["replication"]


def onto_dates(returns: pd.Series, dates: pd.DatetimeIndex) -> pd.Series:
    """Compound returns onto ``dates``: each counts toward the next date on or after it (returns
    after the last date are left out). A date without a return between the first and the last one
    is 0; NaN before and after."""
    if not returns.notna().all():
        raise ValueError("a hole (NaN) in the returns")
    if len(returns) and returns.index[0] < dates[0]:
        raise ValueError("the dates must reach back to the first return")
    slot = dates.searchsorted(returns.index)
    inside = slot < len(dates)
    grown = (1.0 + returns[inside]).groupby(slot[inside]).prod() - 1.0
    out = np.full(len(dates), np.nan)
    if len(grown):
        out[grown.index.min() : grown.index.max() + 1] = 0.0
        out[grown.index.to_numpy()] = grown.to_numpy()
    return pd.Series(out, index=dates, name=returns.name)


def combine(core: pd.DataFrame, trend: pd.DataFrame, vol: str, *, cost_bps: float = 0.0,
            first_fill=None) -> pd.DataFrame:
    """``core``, ``trend``: columns ``net`` and ``net_2x``, daily excess returns, each on its own
    dates; ``core``'s dates are the calendar. Returns from the first fill on: ``before_cost``,
    ``before_cost_2x``, ``cost``, ``net``, ``net_2x`` and the shares after each close."""
    dates = core.index
    names = list(SETTINGS["budgets"])
    tables = {}
    for column in ("net", "net_2x"):
        parts = {names[0]: core[column], names[1]: onto_dates(trend[column], dates).dropna()}
        tables[column] = sleeves.net_table(parts, dates)
    start = rule.first_decision(dates, first_fill or SETTINGS["first_fill"])
    path = rule.share_path(tables["net"], tables["net"], SETTINGS["budgets"], {},
                           SETTINGS["remainder"], int(PARAMS["vol_windows"][vol]), start)
    held = path.after.shift(1).fillna(0.0)  # in force during the day
    before = {k: (held * t.fillna(0.0)).sum(axis=1) for k, t in tables.items()}
    cost = cost_bps / 1e4 * path.traded.abs().sum(axis=1).reindex(dates, fill_value=0.0)
    out = pd.DataFrame({"before_cost": before["net"], "before_cost_2x": before["net_2x"],
                        "cost": cost, "net": (1.0 + before["net"]) * (1.0 - cost) - 1.0,
                        "net_2x": (1.0 + before["net_2x"]) * (1.0 - 2.0 * cost) - 1.0})
    for name in names:
        out[f"share_{name}"] = path.after[name]
    return out.iloc[len(dates) if start is None else start + 1 :]


def run_combination(panel, core: pd.DataFrame, trend: pd.DataFrame, *,
                    info: engine.RunInfo | None, cost_bps: float = 0.0,
                    first_fill=None) -> engine.GridResult:
    """The two cells (sd_252, sd_756) through ``bench.series`` (registry rows), the 2x path from
    the series' own net_2x. The panel's evaluation window starts on ``first_fill``; its dates are
    ``core``'s."""
    start, end = engine.eval_window(panel.prices.index, panel.eval_start, panel.eval_end)
    days, rf = panel.prices.index[start : end + 1], panel.rf.iloc[start : end + 1]
    cells = {engine.combo_key({"vol": vol}): combine(core, trend, vol, cost_bps=cost_bps,
                                                     first_fill=first_fill)
             for vol in PARAMS["vol_windows"]}

    def table(column: str) -> pd.DataFrame:
        return pd.DataFrame({k: frame[column].reindex(days) for k, frame in cells.items()})

    grid = series.run_series_grid(
        panel, table("before_cost"), cost=table("cost"), info=info, lag=1, cash="zero",
        basis="excess", note=f"K1 and K2 futures series combined, {cost_bps:g} bp on share changes")
    results = []
    for cell, result in zip(grid.cells, grid.results, strict=True):
        frame = cells[engine.combo_key(cell)].reindex(days)
        daily = result.daily.copy()
        daily["net_2x"] = (1.0 + frame["before_cost_2x"] + rf) * (1.0 - 2.0 * frame["cost"]) - 1.0
        daily["excess_2x"] = daily["net_2x"] - rf
        results.append(replace(result, daily=daily))
    return engine.collect(grid.cells, results, info)
