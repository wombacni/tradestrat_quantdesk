"""Finishing steps 6 and 7 of TEAM_RULES.md from SAVED paths: rebuild engine results without a
rerun, check them against the saved numbers, tier inputs from outside paths, correlations with
other return streams, and the month-end tables of result.json.

Nothing here loads data, calls bench.guard or runs a strategy. Every function takes frames and
series, so that a candidate with another file layout (crypto_trend, xs_premia) only needs its own
reader for the files.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

import numpy as np
import pandas as pd
from bench import engine
from bench.validate import DAILY_COLUMNS, Headline

from quantdesk.validation import annual_sharpe, combo_key, json_safe

SAME = 1e-9          # a rebuilt number must equal the saved one
WORST_SHARE = 0.2    # the "worst days" of the reference series
AVERAGE = "average"


def assert_same(saved: float, rebuilt: float, what: str, tol: float = SAME) -> None:
    if saved is None or rebuilt is None or not abs(float(saved) - float(rebuilt)) <= tol:
        raise AssertionError(f"{what}: saved {saved!r}, rebuilt {rebuilt!r}")


# ------------------------------------------------------------------ rebuild results from files
def split_keys(frame: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """A frame with columns (path key, column) as ``{key: frame}``, in file order."""
    keys = list(dict.fromkeys(frame.columns.get_level_values(0)))
    return {k: frame[k].copy() for k in keys}


def rebuild_result(daily: pd.DataFrame, held: pd.DataFrame, settings: Mapping, *, dataset: str,
                   info: engine.RunInfo, ppy: int = 252) -> engine.Result:
    """An engine ``Result`` from its saved daily columns and held weights. Contributions and the
    lists of the diagnostics are not saved with the paths and stay empty."""
    missing = [c for c in engine.COLUMNS if c not in daily.columns]
    if missing:
        raise ValueError(f"daily columns missing: {missing}")
    return engine.Result(
        daily=daily[list(engine.COLUMNS)].copy(), held=held.copy(),
        contributions=pd.Series(dtype=float), diagnostics={"settings": dict(settings)},
        info=info, dataset=dataset, ppy=ppy)


def rebuild_grid(daily: Mapping[str, pd.DataFrame], held: Mapping[str, pd.DataFrame],
                 cells: list[dict], settings: Mapping, *, dataset: str, info: engine.RunInfo,
                 ppy: int = 252) -> engine.GridResult:
    """The ``GridResult`` of saved cells. The average is computed from the cells by the engine's
    own code and must equal the saved average, column by column."""
    keys = [combo_key(c) for c in cells]
    if set(daily) != {*keys, AVERAGE} or set(held) != {*keys, AVERAGE}:
        raise ValueError(f"saved paths do not match the cells: {sorted(daily)}")
    one = {k: v for k, v in settings.items() if k != "cells"}
    results = [rebuild_result(daily[k], held[k], one, dataset=dataset, info=info, ppy=ppy)
               for k in keys]
    grid = engine.collect(cells, results, info)
    for name, got, saved in (("daily", grid.average.daily, daily[AVERAGE]),
                             ("held", grid.average.held, held[AVERAGE])):
        gap = (got - saved[got.columns]).abs().to_numpy()
        if not (got.index.equals(saved.index) and np.nanmax(gap) <= 1e-12):
            raise AssertionError(f"rebuilt average {name} differs from the saved one")
    return grid


def check_path(daily: pd.DataFrame, saved: Mapping, what: str, ppy: int = 252) -> None:
    """Sharpe and double-cost Sharpe of a path against a saved statistics block."""
    assert_same(saved["sharpe"], annual_sharpe(daily["excess"], ppy), f"{what} Sharpe")
    assert_same(saved["sharpe_double_cost"], annual_sharpe(daily["excess_2x"], ppy),
                f"{what} double-cost Sharpe")


def check_cells(grid: engine.GridResult, saved: list[Mapping], what: str, ppy: int = 252) -> None:
    by_key = {combo_key(row["params"]): row for row in saved}
    if set(by_key) != {combo_key(c) for c in grid.cells}:
        raise AssertionError(f"{what}: the saved cells are not the rebuilt cells")
    for cell, result in zip(grid.cells, grid.results, strict=True):
        check_path(result.daily, by_key[combo_key(cell)], f"{what} {combo_key(cell)}", ppy)


# --------------------------------------------------------------------------- re-implementation
def outside_headline(excess: pd.Series, *, dataset: str, candidate: str, cash: str, lag: int,
                     kind: str = "dev", ppy: int = 252, source: str = "") -> Headline:
    """An independent re-implementation's excess returns as a path for ``tier.from_results``,
    which reads only ``excess``. The other columns are NaN: they were not compared."""
    daily = pd.DataFrame(np.nan, index=excess.index, columns=list(DAILY_COLUMNS))
    daily["excess"] = excess.astype(float)
    settings = {"kind": kind, "lag": lag, "cash": cash, "execution": None, "source": source}
    return Headline("single", daily, None, settings, dataset, ppy, lag, candidate)


def agreement(a: pd.Series, b: pd.Series, ppy: int = 252) -> dict:
    """Daily correlation, Sharpe gap and largest daily difference on the same days."""
    if not a.index.equals(b.index):
        raise ValueError("the two paths cover different days")
    return {"n_days": len(a), "correlation": float(np.corrcoef(a, b)[0, 1]),
            "sharpe": annual_sharpe(a, ppy), "sharpe_other": annual_sharpe(b, ppy),
            "sharpe_gap": abs(annual_sharpe(a, ppy) - annual_sharpe(b, ppy)),
            "max_abs_daily_difference": float((a - b).abs().max())}


# -------------------------------------------------------------------------------- correlations
def book_excess(frame: pd.DataFrame, rf: pd.Series, cash: str) -> pd.Series:
    """Excess returns of a book record (columns ``ret``, ``exposure``), from its first day with a
    position. ``cash``: "tbill" (idle cash earns the T-bill inside ``ret``) or "none" (it earns
    nothing: the T-bill is charged on the invested share only)."""
    active = frame.index[frame["exposure"].abs() > 0]
    if not len(active):
        raise ValueError("the record never holds a position")
    frame = frame.loc[active[0]:]
    rate = rf.reindex(frame.index)
    if cash == "tbill":
        out = frame["ret"] - rate
    elif cash == "none":
        out = frame["ret"] - frame["exposure"].clip(0, 1.5) * rate
    else:
        raise ValueError(f'cash must be "tbill" or "none", got {cash!r}')
    return out.dropna()  # days without a rate (outside the candidate's calendar) drop out


def onto_calendar(frame: pd.DataFrame, calendar: pd.DatetimeIndex) -> pd.DataFrame:
    """A record (``ret``, ``exposure``) on the days of ``calendar``: returns booked on other days
    are compounded into the next calendar day (as audit/streams.py does); exposure: the last."""
    slot = calendar.searchsorted(frame.index)
    if (slot >= len(calendar)).any():
        raise ValueError("the record goes on after the calendar ends")
    days = calendar[slot]
    ret = (1.0 + frame["ret"]).groupby(days).prod() - 1.0
    out = pd.DataFrame({"ret": ret, "exposure": frame["exposure"].groupby(days).last()})
    return out.rename_axis(frame.index.name)


def correlation_row(cand: pd.Series, other: pd.Series, reference: pd.Series,
                    worst: float = WORST_SHARE) -> dict:
    """Correlation of daily returns on common days, and on the days on which ``reference``
    (SPY) lies in its lowest ``worst`` share among those days."""
    both = pd.concat({"a": cand, "b": other, "ref": reference}, axis=1, join="inner").dropna()
    if len(both) < 30:
        return {"n_days": len(both), "correlation": None, "n_worst": 0, "correlation_worst": None}
    bad = both[both["ref"] <= both["ref"].quantile(worst)]
    return {"n_days": len(both), "first": both.index[0], "last": both.index[-1],
            "correlation": float(both["a"].corr(both["b"])), "n_worst": len(bad),
            "correlation_worst": float(bad["a"].corr(bad["b"]))}


# ---------------------------------------------------------------------------- month-end tables
def month_end(net: pd.Series, *, index_digits: int = 2, dd_digits: int = 4,
              base: float = 100.0) -> dict:
    """Month-end equity index of daily ``net`` returns (``base`` before the first day) and the
    drawdown of the ROUNDED index from its running peak, so that the drawdown says nothing the
    index does not. A last month that the path does not finish keeps its last day."""
    wealth = base * (1.0 + net).cumprod()
    ends = wealth.groupby(wealth.index.to_period("M")).tail(1)
    index = ends.round(index_digits)
    peak = np.maximum(index.cummax(), base)
    return {"base": base, "dates": [d.strftime("%Y-%m-%d") for d in index.index],
            "index": [float(x) for x in index],
            "drawdown": [round(float(x), dd_digits) for x in index / peak - 1.0]}


def monthly_returns(net: pd.Series, digits: int = 6) -> dict:
    out = (1.0 + net).groupby(net.index.to_period("M")).prod() - 1.0
    return {"months": [str(p) for p in out.index], "net": [round(float(x), digits) for x in out]}


def write_json(path: Path, obj) -> None:
    """JSON without NaN or inf (they become null)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(json_safe(obj), indent=1, allow_nan=False) + "\n")
