"""Results for return paths that no engine can simulate: published portfolios (monthly, ppy 12),
a pooled average over markets, a window-minus-other-days series.

The returns come from outside. This module adds or subtracts the T-bill return, books a cost and
puts them into the shape of an engine ``Result``, with the engines' checks and registry row.

    basis="excess"   before_cost is already net of the T-bill rate (or long-short):
                     pre = before_cost + rf
    basis="total"    pre = before_cost
    net     = (1 + pre)(1 - cost) - 1
    net_2x  = (1 + pre)(1 - 2 cost) - 1
    excess  = net - rf

``gross`` = ``pre``; ``long`` = ``exposure`` (1.0 if not given); ``n_pos`` = 1 where the exposure
is not 0. Short, turnover, borrow, financing and cash income are not known and are 0; ``held``
and ``contributions`` are empty. ``lag`` and ``cash`` are recorded as stated by the caller: they
describe how the outside returns were made and change no number here.
"""

from __future__ import annotations

import json
from dataclasses import replace

import numpy as np
import pandas as pd

from . import engine
from .engine import GridResult, Result, RunInfo
from .panel import Panel

SOURCE = "returns computed outside the engine"


def _column(series: pd.Series | None, days: pd.DatetimeIndex, what: str,
            default: float) -> np.ndarray:
    """``series`` as numbers on exactly ``days``; ``default`` on every day if None."""
    if series is None:
        return np.full(len(days), default)
    if not isinstance(series, pd.Series):
        raise TypeError(f"{what} must be a Series")
    if not series.index.equals(days):
        raise ValueError(
            f"{what} must have exactly the {len(days)} panel dates of the evaluation window "
            f"{engine.day_text(days[0])} to {engine.day_text(days[-1])}")
    values = series.to_numpy(dtype=float)
    if not np.isfinite(values).all():
        day = days[int(np.argmin(np.isfinite(values)))]
        raise ValueError(f"{what}: NaN or infinite on {engine.day_text(day)}")
    return values


def _run(panel: Panel, cells: list[tuple], infos: list, *, lag: int, cash: str, basis: str,
         note: str, register: bool) -> list[Result]:
    """One result per ``(before_cost, cost, exposure)``; all are computed before any registry
    row is written."""
    engine.check_options(cash, lag, "error")
    if basis not in ("excess", "total"):
        raise ValueError(f'basis must be "excess" or "total", got {basis!r}')
    if not (isinstance(note, str) and note.strip()):
        raise ValueError("note: say where the returns come from")
    start, end = engine.eval_window(panel.prices.index, panel.eval_start, panel.eval_end)
    days = panel.prices.index[start : end + 1]
    rf = panel.rf.to_numpy(dtype=float)[start : end + 1]
    results = []
    for k, (before_cost, cost, exposure) in enumerate(cells):
        if before_cost is None:
            raise TypeError("before_cost must be a Series")
        x = _column(before_cost, days, "before_cost", 0.0)
        paid = _column(cost, days, "cost", 0.0)
        held = _column(exposure, days, "exposure", 1.0)
        if (paid < 0).any():
            raise ValueError("cost must be >= 0")
        pre = x + rf if basis == "excess" else x
        lost = ~(1 + pre > 0) | ~(1 - 2 * paid > 0)
        if lost.any():
            i = int(np.argmax(lost))
            ruin = engine.Ruin(days[i], "market moves" if not 1 + pre[i] > 0
                               else "trading costs", k)
            if register:
                engine.register_run(infos[k], panel.dataset, days, None, panel.ppy,
                                    f"{note}; ruin: {ruin}")
            raise ruin
        zero = np.zeros(len(days))
        columns = {"pre": pre, "gross": pre, "rf": rf, "cost": paid, "exposure": held,
                   "long": held, "short": zero, "turnover": zero, "borrow": zero,
                   "financing": zero, "cash_income": zero, "n_pos": (held != 0).astype(float)}
        settings = {"lag": int(lag), "cash": cash, "ppy": int(panel.ppy), "kind": panel.kind,
                    "source": SOURCE, "basis": basis, "note": note,
                    "exposure": "not given: 1.0" if exposure is None else "given",
                    "eval_start": engine.day_text(days[0]), "eval_end": engine.day_text(days[-1])}
        results.append(Result(
            daily=pd.DataFrame(engine.finish_columns(columns), index=days),
            held=pd.DataFrame(index=days), contributions=pd.Series(dtype=float),
            diagnostics=engine.diagnostics_of(settings, missing_prices=[], skipped_orders=[],
                                              delistings=[], unfilled=[]),
            info=infos[k], dataset=panel.dataset, ppy=panel.ppy))
    if register:
        for result in results:
            engine.register_run(result.info, panel.dataset, days,
                                result.daily["excess"].to_numpy(), panel.ppy, note)
    return results


def run_series(panel: Panel, before_cost: pd.Series, *, info: RunInfo | None,
               cost: pd.Series | None = None, exposure: pd.Series | None = None, lag: int,
               cash: str = "zero", basis: str = "excess", note: str,
               register: bool = True) -> Result:
    """``before_cost``: the return of every period, on the panel dates of the evaluation window.
    ``cost``: fraction of NAV paid in that period. ``note``: where the returns come from (goes
    into the settings and the registry). ``panel.ppy`` says how many periods a year has. The
    prices of the panel are not used, only its dates, rf and kind."""
    register = engine.check_run(panel, info, register)
    return _run(panel, [(before_cost, cost, exposure)], [info], lag=lag, cash=cash, basis=basis,
                note=note, register=register)[0]


def run_series_grid(panel: Panel, before_cost: pd.DataFrame, *, info: RunInfo | None,
                    cost: pd.DataFrame | None = None, exposure: pd.DataFrame | None = None,
                    lag: int, cash: str = "zero", basis: str = "excess", note: str,
                    register: bool = True) -> GridResult:
    """:func:`run_series` for a frame of cells (date x ``engine.combo_key(cell)``); ``cost`` and
    ``exposure`` with the same columns. One registry row per cell, the cell's parameters merged
    into ``info.params``; the average is N equal sub-accounts."""
    if not isinstance(before_cost, pd.DataFrame) or not before_cost.columns.is_unique \
            or not len(before_cost.columns):
        raise TypeError("before_cost must be a DataFrame with one column per cell")
    keys = list(before_cost.columns)
    try:
        cells = [dict(json.loads(key)) for key in keys]
    except (TypeError, ValueError) as exc:
        raise ValueError("columns must be engine.combo_key(cell) of each cell") from exc
    for name, frame in (("cost", cost), ("exposure", exposure)):
        if frame is not None and set(frame.columns) != set(keys):
            raise ValueError(f"{name} needs the same columns as before_cost")
    infos = [None if info is None else replace(info, params={**info.params, **cell})
             for cell in cells]
    register = engine.check_run(panel, info, register, infos)
    paths = [(before_cost[key], None if cost is None else cost[key],
              None if exposure is None else exposure[key]) for key in keys]
    results = _run(panel, paths, infos, lag=lag, cash=cash, basis=basis, note=note,
                   register=register)
    return engine.collect(cells, results, info)


def levels(returns: pd.Series | pd.DataFrame, base: float = 100.0) -> pd.Series | pd.DataFrame:
    """Price levels chained from returns per period, to put published returns into a panel.

    NaN before a column's first return and after its last one. The row before the first return
    holds ``base``; if the first return is on the first row there is none, and that return cannot
    be read from the levels (no price change leads to it). Holes and returns <= -1 are refused.
    """
    frame = returns.to_frame() if isinstance(returns, pd.Series) else returns
    values = frame.to_numpy(dtype=float)
    out = np.full_like(values, np.nan)
    for j, name in enumerate(frame.columns):
        known = np.flatnonzero(~np.isnan(values[:, j]))
        if not len(known):
            continue
        first, last = known[0], known[-1]
        r = values[first : last + 1, j]
        if not (np.isfinite(r).all() and (r > -1).all()):
            raise ValueError(f"{name}: a hole, an infinite value or a return <= -1")
        out[first : last + 1, j] = base * np.cumprod(1.0 + r)
        if first:
            out[first - 1, j] = base
    table = pd.DataFrame(out, index=frame.index, columns=frame.columns)
    return table.iloc[:, 0] if isinstance(returns, pd.Series) else table
