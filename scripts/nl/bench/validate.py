"""Walk-forward, grid average and plateau share, on **excess** returns.

The folds and the plateau choice are ``quantdesk.validation.walk_forward``; this module adds the
checks it does not make (it would fill a missing cell with zeros), the double-cost path for the
same choices, and the path a pre-registration fixed as headline.

Timing (lag 1): the book held on the first test day t was filled at the close of t-1 from a
decision at the close of t-2, so training must end at t-2 or earlier. That is ``embargo_days >= 1``;
the default 5 leaves a margin.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from quantdesk import validation as qv

MIN_TRAIN_YEARS = 5.0
TEST_YEARS = 1.0
EMBARGO_DAYS = 5
MIN_TEST_OBS = 21  # a shorter last window is left out
DAILY_COLUMNS = ("net", "net_2x", "gross", "excess", "excess_2x", "rf", "exposure", "n_pos",
                 "turnover", "cost", "pre")


@dataclass(frozen=True)
class WalkForwardResult:
    excess: pd.Series              # stitched out-of-sample excess returns, switch cost included
    excess_2x: pd.Series | None    # the same choices at double cost
    folds: list[dict]              # in the folds.json form of docs/RESULTS.md
    switch_charge: pd.Series       # cost taken on the first test day of a fold that changed cell
    settings: dict
    summary: dict                  # of quantdesk.validation.walk_forward


@dataclass(frozen=True)
class Headline:
    """One evaluated path: ``daily`` has the columns in ``DAILY_COLUMNS``."""

    kind: str                      # grid_average | walk_forward | single
    daily: pd.DataFrame
    folds: list[dict] | None
    settings: dict
    dataset: str
    ppy: int
    lag: int
    candidate: str | None = None
    held: pd.DataFrame | None = None   # weights during each day; None: not known (record.py
    #                                    then publishes statistics only)


def _origin(result) -> dict:
    """Dataset, days a year, lag and candidate of an engine ``Result``."""
    info = getattr(result, "info", None)
    return {"dataset": result.dataset, "ppy": result.ppy,
            "lag": result.diagnostics["settings"]["lag"],
            "candidate": getattr(info, "candidate", None)}


def _holdings(result) -> pd.DataFrame | None:
    """The weights of an engine result; None for a series that came without them."""
    held = getattr(result, "held", None)
    return None if held is None or not len(held.columns) else held


def from_result(result) -> Headline:
    """A single run (no grid) as a headline path."""
    return Headline("single", result.daily[list(DAILY_COLUMNS)].copy(), None,
                    dict(result.diagnostics["settings"]), **_origin(result),
                    held=_holdings(result))


def onto_sessions(path: Headline, sessions: pd.DatetimeIndex) -> Headline:
    """A path on calendar days (crypto) compounded onto exchange sessions, 252 a year: what a
    book of stocks sees. Each day counts toward the next session on or after it; days after the
    last session are left out. Excess is the compounded net minus the compounded T-bill."""
    daily = path.daily
    days = sessions[(sessions >= daily.index[0]) & (sessions <= daily.index[-1])]
    if len(days) < 2:
        raise ValueError("the path and the sessions do not overlap")
    slot = days.searchsorted(daily.index)
    inside = slot < len(days)
    groups = daily[inside].groupby(slot[inside])
    out = {c: groups[c].apply(lambda r: float(np.prod(1.0 + r.to_numpy()) - 1.0))
           for c in ("net", "net_2x", "gross", "rf", "pre")}
    out |= {c: groups[c].sum() for c in ("turnover", "cost")}
    out |= {c: groups[c].last() for c in ("exposure", "n_pos")}
    frame = pd.DataFrame(out).set_axis(days)
    frame["excess"], frame["excess_2x"] = frame.net - frame.rf, frame.net_2x - frame.rf
    note = {"compounded_onto_sessions_from_ppy": path.ppy, "ppy": 252}
    held = None if path.held is None else path.held[inside].groupby(slot[inside]).last()
    return replace(path, daily=frame[list(DAILY_COLUMNS)], ppy=252,
                   held=None if held is None else held.set_axis(days),
                   settings={**path.settings, **note})


def _complete(frame: pd.DataFrame, what: str) -> pd.DataFrame:
    if not isinstance(frame, pd.DataFrame) or frame.empty:
        raise ValueError(f"{what}: a non-empty frame (date x cell)")
    if not (frame.index.is_monotonic_increasing and frame.index.is_unique):
        raise ValueError(f"{what}: dates must be sorted and unique")
    if frame.isna().to_numpy().any():
        raise ValueError(f"{what}: NaN in the returns (a flat day is 0, a missing run is an error)")
    return frame


def grid_cells(grid: dict) -> list[dict]:
    """All combinations of a ``{parameter: [values]}`` grid ({} is one cell)."""
    return [dict(zip(grid, values, strict=True)) for values in itertools.product(*grid.values())]


def grid_average(frame: pd.DataFrame) -> pd.Series:
    """Equal sub-accounts, one per cell: the mean of the cells' returns each day."""
    return _complete(frame, "grid_average").mean(axis=1)


def plateau_share(sharpes) -> float:
    """Share of cells with a positive net Sharpe; a cell without a number does not count."""
    values = np.array(list(sharpes.values()) if isinstance(sharpes, dict) else list(sharpes),
                      dtype=float)
    if not len(values):
        raise ValueError("plateau_share needs at least one cell")
    return float(np.mean(values > 0))  # NaN > 0 is False


def walk_forward(data, cells: list[dict] | None = None, grid: dict | None = None, *,
                 switch_cost_bps: float, min_train_years: float = MIN_TRAIN_YEARS,
                 test_years: float = TEST_YEARS, embargo_days: int = EMBARGO_DAYS,
                 excess_2x: pd.DataFrame | None = None, gross: pd.DataFrame | None = None,
                 ppy: int | None = None) -> WalkForwardResult:
    """Expanding walk-forward with a plateau choice.

    ``data``: a ``GridResult`` or a frame of daily excess returns (date x ``combo_key``), then with
    ``cells``. ``switch_cost_bps``: charge for going from one cell's book to another's, per unit of
    half the exchanged gross, i.e. twice the per-side cost in basis points. Doubled on the 2x path.
    The choice is made on base-cost returns only.
    """
    if hasattr(data, "excess"):  # GridResult
        frame = data.excess
        cells = data.cells if cells is None else cells
        excess_2x = data.excess_2x if excess_2x is None else excess_2x
        if gross is None and getattr(data, "results", None):
            gross = pd.DataFrame({qv.combo_key(c): r.daily["exposure"]
                                  for c, r in zip(data.cells, data.results, strict=True)})
        ppy = ppy or data.results[0].ppy
    else:
        frame = data
    ppy = ppy or 252
    if not cells:
        raise ValueError("walk_forward needs the cells (parameter dicts) of the columns")
    keys = [qv.combo_key(c) for c in cells]
    _complete(frame, "walk_forward")
    if len(set(keys)) != len(keys) or set(frame.columns) != set(keys):
        raise ValueError("walk_forward: the frame's columns must be exactly the cells' combo_keys")
    for other, name in ((excess_2x, "excess_2x"), (gross, "gross")):
        if other is not None:
            _complete(other, name)
            if not (other.index.equals(frame.index) and set(other.columns) == set(keys)):
                raise ValueError(f"walk_forward: {name} must have the same dates and columns")
    if int(embargo_days) != embargo_days or embargo_days < 1:
        raise ValueError("embargo_days must be a whole number of at least 1 (lag 1)")
    if switch_cost_bps < 0 or min_train_years <= 0 or test_years <= 0:
        raise ValueError("switch_cost_bps >= 0, min_train_years > 0 and test_years > 0")

    done = qv.walk_forward(
        frame, cells, grid=grid, train_years=min_train_years, test_years=test_years,
        expanding=True, embargo_days=int(embargo_days), selection="plateau", plateau_stat="mean",
        switch_cost_bps=switch_cost_bps, min_test_obs=MIN_TEST_OBS, periods_per_year=ppy,
        gross=gross,
    )
    if done.folds.empty:
        raise ValueError(
            f"no fold: {min_train_years} training years plus a test window do not fit into "
            f"{frame.index[0].date()} to {frame.index[-1].date()}"
        )
    folds, charges, doubled = [], [], []
    for row in done.folds.to_dict("records"):
        key = qv.combo_key(row["params"])
        window = slice(row["test_start"], row["test_end"])
        charge = frame.loc[window, key] - done.returns.loc[window]  # only the first day differs
        charges.append(charge)
        if excess_2x is not None:
            doubled.append(excess_2x.loc[window, key] - 2 * charge)
        folds.append({
            "train": [str(row["train_start"].date()), str(row["train_end"].date())],
            "test": [str(row["test_start"].date()), str(row["test_end"].date())],
            "params": row["params"], "train_metric": float(row["train_sharpe"]),
            "test_metric": float(row["test_sharpe"]), "metric": "sharpe",
        })
    settings = {
        "min_train_years": min_train_years, "test_years": test_years,
        "embargo_days": int(embargo_days), "selection": "plateau", "plateau_stat": "mean",
        "switch_cost_bps": switch_cost_bps, "switch_cost_scaled_by_gross": gross is not None,
        "expanding": True, "ppy": ppy, "min_test_days": MIN_TEST_OBS,
        # a last window shorter than min_test_days is in no fold
        "days_after_last_fold": int((frame.index > done.returns.index[-1]).sum()),
    }
    return WalkForwardResult(
        excess=done.returns.rename("excess"),
        excess_2x=pd.concat(doubled).rename("excess_2x") if doubled else None,
        folds=folds, switch_charge=pd.concat(charges).rename("switch_charge"),
        settings=settings, summary=done.summary,
    )


def switch_cost_of(costs: dict) -> float:
    """Twice the largest per-side cost of a pre-registration's ``costs`` (basis points)."""
    bps = costs.get("bps")
    if bps is None:
        raise ValueError("costs are not in basis points: pass switch_cost_bps")
    return 2.0 * float(max(bps.values()) if isinstance(bps, dict) else bps)


def headline(prereg, grid_result, *, switch_cost_bps: float | None = None,
             min_train_years: float = MIN_TRAIN_YEARS, test_years: float = TEST_YEARS,
             embargo_days: int = EMBARGO_DAYS) -> Headline:
    """The path ``prereg.headline`` fixed. The grid must be the whole pre-registered grid."""
    wanted = {qv.combo_key(c) for c in grid_cells(prereg.grid)}
    got = {qv.combo_key(c) for c in grid_result.cells}
    if wanted != got:
        raise ValueError(
            f"the runs are not the pre-registered grid: {len(wanted - got)} cell(s) missing, "
            f"{len(got - wanted)} not pre-registered"
        )
    origin = _origin(grid_result.results[0])
    settings = dict(grid_result.results[0].diagnostics["settings"])
    if prereg.headline == "grid_average":
        daily = grid_result.average.daily
        return Headline("grid_average", daily[list(DAILY_COLUMNS)].copy(), None,
                        {**settings, "cells": len(got)}, **origin,
                        held=_holdings(grid_result.average))
    if prereg.headline != "walk_forward":
        raise ValueError(f"unknown headline {prereg.headline!r}")
    cost = switch_cost_of(prereg.costs) if switch_cost_bps is None else switch_cost_bps
    wf = walk_forward(grid_result, grid=prereg.grid, switch_cost_bps=cost,
                      min_train_years=min_train_years, test_years=test_years,
                      embargo_days=embargo_days)
    by_key = {qv.combo_key(c): r.daily
              for c, r in zip(grid_result.cells, grid_result.results, strict=True)}
    pieces = [by_key[qv.combo_key(f["params"])].loc[slice(*f["test"]), list(DAILY_COLUMNS)]
              for f in wf.folds]
    daily = pd.concat(pieces).astype(float)
    # "pre" stays: the net return at m times the costs, net + (1 - m)(pre - net), then holds
    for column, times in (("net", 1), ("excess", 1), ("net_2x", 2), ("excess_2x", 2),
                          ("cost", -1)):
        daily[column] -= times * wf.switch_charge
    if cost > 0:
        daily["turnover"] += wf.switch_charge * 2e4 / cost
    held = {qv.combo_key(c): _holdings(r)
            for c, r in zip(grid_result.cells, grid_result.results, strict=True)}
    parts = [held[qv.combo_key(f["params"])] for f in wf.folds]
    weights = None if any(p is None for p in parts) else pd.concat(
        [p.loc[slice(*f["test"])] for p, f in zip(parts, wf.folds, strict=True)]).fillna(0.0)
    return Headline("walk_forward", daily, wf.folds, {**settings, **wf.settings}, **origin,
                    held=weights)
