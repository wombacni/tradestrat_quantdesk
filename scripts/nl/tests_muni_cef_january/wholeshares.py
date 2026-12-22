"""The grid-average book in whole shares (criterion 8). Raw prices, implied cash distributions.

The book is one account that holds the average of the cells' books. On the day a cell orders, the
book's target takes that cell's target; for a cell that does not order it takes the weights the
cell holds, drifted through the decision day (no rebalancing inside a window, and no price of the
fill day is used). A row is filled at the close of the next session, as in the engine.
"""

from __future__ import annotations

import pandas as pd
from bench import engine, shares

from . import data, rule, runner


def book_weights(frames: list[pd.DataFrame], held: list[pd.DataFrame]) -> pd.DataFrame:
    """Combined weights rows. ``frames``: the cells' weights; ``held``: the cells' weights at the
    start of each reported day (``Result.held``). Rows before the first reported day are left
    out, which is only right if every cell is flat then."""
    days, columns = held[0].index, held[0].columns
    if any(h.iloc[0].abs().sum() > 0 for h in held):
        raise ValueError("a position is open on the first reported day: the book would lose it")
    dates = sorted(set().union(*[set(f.index) for f in frames]))
    rows = {}
    for day in dates:
        if day < days[0]:
            continue
        i = days.get_loc(day)
        if i + 1 >= len(days):
            continue  # filled after the last day: no order
        fill = days[i + 1]
        books = [f.loc[day, columns] if day in f.index else h.loc[fill]
                 for f, h in zip(frames, held, strict=True)]
        rows[day] = sum(books) / len(books)
    if not rows:
        return pd.DataFrame(columns=columns, index=pd.DatetimeIndex([]), dtype=float)
    return pd.DataFrame.from_dict(rows, orient="index")[list(columns)].sort_index()


def run(panel, pre, grid_result, capital: float, delisting: dict):
    """The whole-share account of ``capital`` dollars, with its registry row (real panels)."""
    frames = [rule.signal(panel, **cell) for cell in grid_result.cells]
    book = book_weights(frames, [r.held for r in grid_result.results])
    close_raw = panel.extra["close_raw"][list(panel.prices.columns)]
    dividends, counts = data.implied_dividends(panel.prices, close_raw)
    info = engine.RunInfo(team=runner.TEAM, candidate=pre.id, hypothesis_id=runner.HYPOTHESIS,
                          purpose="dev", note="grid-average book in whole shares",
                          params={"grid": runner.plain_grid(pre.grid),
                                  "whole_share_capital": capital})
    result = shares.run_shares(
        close_raw, book, runner.costs_of(pre), rf=panel.rf, cash=pre.cash, capital=capital,
        lag=pre.lag, dividends=dividends, missing="hold", delisting=delisting, panel=panel,
        info=info)
    result.diagnostics["implied_dividends"] = counts
    return result
