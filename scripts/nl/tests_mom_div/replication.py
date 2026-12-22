"""The two French replication sets of ``mom_div`` ("Replication, exact"), for the one read.

One series each, monthly: ``BIG HiPRIOR`` minus the value-weighted mean of the five ME5 cells
(weights ``avg_firm_size`` x ``n_firms`` of the month before), minus 1%/12 as the cost given to
``run_series``; no T-bill. Non-US: the equal average of Europe, Japan and Asia Pacific ex Japan,
evaluated from 2010-01 (the earlier years are shown only). US: 1927 to 2004. Months are stamped
with their last weekday (C5.7); the first month of a set is lost to the weights.

Nothing here may be run on the French files by the developer: ``load_tables`` is for the reader,
the functions above it are pure and tested on made-up tables.
"""

from __future__ import annotations

import sys
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"), str(ROOT),
           str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import mom_signal  # noqa: E402
from bench import engine, series  # noqa: E402

COST_YEAR = mom_signal.RULE["replication"]["cost_year"]
SERIES = "BIG_WINNERS_MINUS_BIG"
WINNERS = "BIG HiPRIOR"
#: the five cells of the largest size quintile, in the files' spelling
ME5_CELLS = ("BIG LoPRIOR", "ME5 PRIOR2", "ME5 PRIOR3", "ME5 PRIOR4", "BIG HiPRIOR")
SETS = {
    "big_winners_outside_us": {
        region: f"{region}_25_portfolios_me_prior_12_2"
        for region in ("europe", "japan", "asia_pacific_ex_japan")},
    "big_winners_us_before_2005": {"us": "25_portfolios_me_prior_12_2"},
}
TABLES = ("vw_returns_monthly", "n_firms_monthly", "avg_firm_size_monthly")


def last_weekday(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Each date moved to the last weekday (Monday to Friday) of its month."""
    ends = index + pd.offsets.MonthEnd(0)
    back = pd.to_timedelta((ends.day_of_week - 4).to_numpy().clip(min=0), unit="D")
    return pd.DatetimeIndex(ends - back, name=index.name)


def winners_minus_big(returns: pd.DataFrame, n_firms: pd.DataFrame,
                      avg_size: pd.DataFrame) -> pd.Series:
    """Big winners minus the value-weighted five big cells; the first month is left out.

    The weight of a cell in month t is ``n_firms x avg_size`` of month t-1. A cell without firms
    then has weight 0; a cell without a return in t is left out of that month's mean.
    """
    months = returns.index.to_period("M")
    for frame in (n_firms, avg_size):
        if not frame.index.equals(returns.index):
            raise ValueError("the three tables need the same months")
    if not (np.diff(months.asi8) == 1).all():
        raise ValueError("months are missing: 'the month before' would be wrong")
    cells = list(ME5_CELLS)
    size = (n_firms[cells] * avg_size[cells]).fillna(0.0)
    weight = size.shift(1).where(returns[cells].notna(), 0.0)
    total = weight.sum(axis=1, min_count=1)
    market = (weight * returns[cells].fillna(0.0)).sum(axis=1) / total
    out = (returns[WINNERS] - market).iloc[1:]
    if out.isna().any() or not (total.iloc[1:] > 0).all():
        first = out.index[out.isna()]
        raise ValueError(f"a month without big winners or without a big-stock market, first "
                         f"{first[0].date() if len(first) else 'a zero weight'}")
    return out.rename(SERIES)


def set_series(tables: dict) -> pd.Series:
    """``{part: (returns, n_firms, avg_size)}`` to the one series: the equal mean of the parts,
    which must cover the same months."""
    parts = {part: winners_minus_big(*three) for part, three in tables.items()}
    first = next(iter(parts.values()))
    if any(not p.index.equals(first.index) for p in parts.values()):
        raise ValueError("the parts cover different months")
    out = sum(parts.values()) / len(parts)
    out.index = last_weekday(out.index)
    out.index.name = "date"
    return out.rename(SERIES)


def load_tables(name: str, end=None) -> dict:
    """The French files of the set, months up to ``end`` (the reader only)."""
    import loaders_factors

    out = {}
    for part, file in SETS[name].items():
        three = []
        for table in TABLES:
            frame = loaders_factors.load_french(file, table)
            if end is not None:
                frame = frame[last_weekday(frame.index) <= pd.Timestamp(end)]
            three.append(frame)
        out[part] = tuple(three)
    return out


def panel_data(values: pd.Series) -> dict:
    """What ``fetch`` returns for a series of monthly returns: levels, a zero T-bill, the series."""
    prices = series.levels(values).to_frame(SERIES)
    return {"prices": prices, "rf": pd.Series(0.0, index=values.index, name="rf"),
            "extra": {"series": values.to_frame(SERIES)}}


def _fetch(start, end, *, name: str) -> dict:
    values = set_series(load_tables(name, end))
    values = values[values.index <= pd.Timestamp(end)]
    if start is not None:
        values = values[values.index >= pd.Timestamp(start)]
    return panel_data(values)


def fetch(name: str):
    """``fetch(start, end)`` for ``guard.replication_panel``."""
    if name not in SETS:
        raise KeyError(name)
    return partial(_fetch, name=name)


def run(panel, info: engine.RunInfo | None, note: str) -> engine.Result:
    """The series net of the yearly cost on the evaluation window of ``panel``."""
    index = panel.prices.index
    window = index[(index >= panel.eval_start) & (index <= panel.eval_end)]
    before = panel.extra["series"][SERIES].loc[window]
    cost = pd.Series(COST_YEAR / 12.0, index=window)
    return series.run_series(panel, before, info=info, cost=cost, lag=0, cash="zero",
                             basis="excess", note=note)
