"""Benchmarks (C17.6) and the books for criterion 8 (C17.12). Timing as the book: a row dated t is
filled at the close of t+1."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd
from bench import engine

from tests_multi_premium import PARAMS, inputs, rule


def month_rows(panel, weights: Mapping[str, float]) -> pd.DataFrame:
    """Fixed weights, ordered at the first decision of the book and at every month end after it:
    filled on the first session of each month, the first time on ``first_fill``."""
    dates = panel.prices.index
    start = rule.first_decision(dates, PARAMS["first_fill"])
    keep = np.zeros(len(dates), dtype=bool)
    if start is not None:
        keep[start:] = rule.month_end_mask(dates)[start:]
    days = dates[keep]
    return pd.DataFrame({name: np.full(len(days), w) for name, w in weights.items()}, index=days)


def sixty_forty(panel, weights: Mapping[str, float] | None = None) -> pd.DataFrame:
    """60% SPY, 40% IEF, reset monthly; run with the pre-registered costs (2 and 5 bp)."""
    return month_rows(panel, weights or PARAMS["benchmarks"]["sixty_forty"])


def spy_alone(panel, instrument: str | None = None) -> pd.DataFrame:
    """SPY bought once on ``first_fill``; run with cost 0 (total return without cost)."""
    return month_rows(panel, {instrument or PARAMS["benchmarks"]["spy"]: 1.0}).iloc[:1]


def sleeve_alone(panel, name: str) -> pd.DataFrame:
    """A sleeve's own saved path on the evaluation days (K1 alone: "rb_core"), no book costs."""
    days = panel.prices.index
    days = days[(days >= panel.eval_start) & (days <= panel.eval_end)]
    rf = panel.rf.loc[days]
    out = pd.DataFrame({"net": panel.extra["net"].loc[days, name],
                        "net_2x": panel.extra["net_2x"].loc[days, name], "rf": rf})
    if out.isna().to_numpy().any():
        raise ValueError(f"{name} has no return on every evaluation day")
    out["excess"], out["excess_2x"] = out["net"] - rf, out["net_2x"] - rf
    return out


def average_book(panel, rows: Sequence[pd.DataFrame], costs: engine.Costs) -> pd.DataFrame:
    """The one book that stands for the four cells (C17.12): on a day when any cell orders, the
    mean of the order rows and of the other cells' weights after that close, the same way a
    sleeve's grid average is formed."""
    names = panel.prices.columns
    rows = [frame.reindex(columns=names, fill_value=0.0) for frame in rows]
    runs = inputs.after_close(panel.prices, panel.rf, rows, engine.costs_for(panel, costs),
                              cash="tbill", missing=PARAMS["missing"],
                              delisting=inputs.delisting_of(panel))
    return rule.average_state([(own, run.held) for own, run in zip(rows, runs, strict=True)])[0]


def whole_share_inputs(panel, fractional: Sequence[str] | None = None
                       ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """``(close, dividends, splits)`` for ``shares.run_shares``: prices as traded from the sleeves.
    ``fractional`` instruments (K4) get a level, and dividends, scaled down so far that whole units
    of them are in effect fractions."""
    if "close" not in panel.extra:
        raise ValueError("the sleeves give no prices as traded (close, dividend, split)")
    fractional = [PARAMS["crypto"]["instrument"]] if fractional is None else list(fractional)
    names = panel.prices.columns
    close = panel.extra["close"].reindex(columns=names).astype(float)
    dividend = panel.extra["dividend"].reindex(columns=names).astype(float)
    small, scale = names.intersection(fractional), float(PARAMS["whole_shares"]["fraction_scale"])
    close[small], dividend[small] = close[small] * scale, dividend[small] * scale
    return close, dividend, panel.extra["split"].reindex(columns=names)


def orders_per_month(units: pd.DataFrame, close: pd.DataFrame,
                     splits: pd.DataFrame | None = None) -> float:
    """Orders a month of a whole-share run (criterion 8): instrument-days on which the units
    after the close differ from the day before (times the split ratio), over the calendar months
    of the run; a position that ends without a price (delisting) is no order. The first day of the
    run is not counted. ``units``: ``SharesResult.shares``. For fractional orders, run with every
    instrument in ``fractional`` of :func:`whole_share_inputs`."""
    close = close.reindex(index=units.index, columns=units.columns)
    ratio = 1.0 if splits is None else splits.reindex_like(units).fillna(1.0)
    change = units - units.shift(1) * ratio
    traded = (change.abs() > 0.5) & close.notna()
    return float(traded.iloc[1:].to_numpy().sum() / units.index.to_period("M").nunique())
