"""Statistics of PROTOCOL section 4 for this candidate, the probes, and file output.

Shared by run_probe.py, run_dev.py and run_locked.py; all numbers come from bench functions.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime

import _paths  # noqa: F401
import data
import numpy as np
import pandas as pd
from bench import engine, intraday, prereg, probes, registry, stats, validate

from quantdesk.validation import json_safe

TEAM = "T5"
HYPOTHESIS = {"1540": "H1_1540", "lag1": "H2_lag1", "shares": "H1_shares",
              "1540_fredvix": "H1_1540_fredvix", "lag1_fredvix": "H2_lag1_fredvix"}
ROBUST_NOTE = "robustness, FRED VIX: VIXCLS in place of the store's ^VIX; decides nothing"
LAG1_NOTE = "comparison form: IBS of the daily bar of t-1, filled at the close of t; not headline"
CODE_FILES = ("rule.py", "data.py", "analysis.py")
COST_BPS = 2.0


# ------------------------------------------------------------------------------ files
def results_dir():
    path = registry.research_dir() / "results" / data.ID
    path.mkdir(parents=True, exist_ok=True)
    return path


def code_hashes() -> dict:
    return {name: hashlib.sha256((_paths.HERE / name).read_bytes()).hexdigest()
            for name in CODE_FILES}


def write_json(path, obj: dict) -> None:
    stamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    path.write_text(json.dumps(json_safe({"written": stamp, **obj}), indent=1, allow_nan=False)
                    + "\n")


def require_same_code(record: dict, what: str) -> None:
    """The code that wrote ``record`` must be the code that runs now."""
    changed = [n for n, h in code_hashes().items() if record.get("code", {}).get(n) != h]
    if changed:
        raise SystemExit(f"{what} was written by other code ({', '.join(changed)} changed since): "
                         "run it again")


# ------------------------------------------------------------------------------ probes
def cells_of(grid: dict) -> list[dict]:
    return validate.grid_cells(grid)


def probe_intraday(signal, panel, grid: dict, cuts: int = 24) -> dict:
    """``intraday.probe`` for every cell (another set of dates per cell)."""
    def one(i: int, cell: dict):
        return intraday.probe(signal, panel, cell, closes=panel.extra["closes"], stamp="start",
                              cuts=cuts, seed=i)
    return _probe_grid(signal, panel, grid, one)


def probe_lag1(signal, panel, grid: dict, cuts: int = 12) -> dict:
    """``probes.lookahead`` for every cell of a lag-1 signal."""
    def one(i: int, cell: dict):
        return probes.lookahead(signal, panel, cell, cuts=cuts, seed=i)
    return _probe_grid(signal, panel, grid, one)


def flat_in_window(weights: pd.DataFrame, panel) -> bool:
    """True if the weight rows give no position on any day of the evaluation window."""
    days = panel.prices.index
    if not len(weights):
        return True
    state = weights.reindex(weights.index.union(days)).ffill().reindex(days).fillna(0.0)
    return bool((state.loc[panel.eval_start:panel.eval_end] == 0).all().all())


def _probe_grid(signal, panel, grid: dict, run) -> dict:
    out = {}
    for i, cell in enumerate(cells_of(grid)):
        weights = signal(panel, **cell)
        if len(weights):
            record = _probe_record(run(i, cell))
        else:  # no order on any date: there is no weight row that could have looked ahead
            record = {"ok": False, "passed": True, "reacts": False,
                      "message": "no order on any date: not probed", "n_errors": 0,
                      "n_differences": 0}
        out[engine.combo_key(cell)] = {**record,
                                       "flat_in_window": flat_in_window(weights, panel)}
    return out


def _probe_record(r) -> dict:
    return {"ok": r.ok, "passed": r.passed, "reacts": r.reacts, "message": r.message(),
            "cuts": r.cuts, "first_difference": r.first_difference,
            "n_differences": len(r.differences), "n_errors": len(r.errors),
            "errors": r.errors[:5], "reacts_to": r.reacts_to, "not_probed": r.not_probed,
            "warnings": r.warnings}


def all_ok(*groups: dict) -> bool:
    """In each probe: no past weight changed in any cell; every cell that holds a position in the
    evaluation window also reacted to its inputs; and at least one cell is fully ok. (A cell that
    is flat throughout cannot react there and has no performance a look-ahead could raise.)"""
    return all(
        any(c["ok"] for c in group.values())
        and all(c["passed"] and (c["reacts"] or c["flat_in_window"]) for c in group.values())
        for group in groups)


# ------------------------------------------------------------------------------ statistics
def safe(fn, *args, **kwargs):
    """A statistic that is undefined (a constant series) is reported, never a crash of a run that
    can be made only once."""
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def sharpe_ci(x: pd.Series) -> dict:
    r = safe(stats.bootstrap_sharpe, x, n_boot=2000, seed=0)
    return {k: r[k] for k in ("sharpe", "lo", "hi", "block", "n_obs", "error") if k in r}


def alpha(y: pd.Series, bench_excess: pd.Series) -> dict:
    r = safe(stats.newey_west_alpha, y, bench_excess.rename("bench"))
    if "error" in r:
        return r
    return {"alpha_ann": r["alpha_ann"], "t": r["t_alpha"], "beta": r["betas"]["bench"],
            "r2": r["r2"], "lags": r["lags"]}


def mean_block(x: pd.Series) -> dict:
    """Annualised mean with its Newey-West t and 95% interval, and the Sharpe with its interval."""
    r = safe(stats.mean_t, x)
    if "error" in r:
        return r
    se = r["mean_ann"] / r["t"] if r["t"] else float("nan")
    half = 1.959964 * abs(se)
    return {"mean_ann": r["mean_ann"], "t": r["t"], "p": r["p"], "lags": r["lags"],
            "ci95_mean_ann": [r["mean_ann"] - half, r["mean_ann"] + half],
            "sharpe": sharpe_ci(x)}


def exposure_matched(excess: pd.Series, index_excess: pd.Series, exposure: pd.Series) -> dict:
    """Net excess minus mean exposure x the index's excess return (C6.11)."""
    m = float(exposure.mean())
    return {"mean_exposure": m, **mean_block(excess - m * index_excess)}


def benchmark_returns(prices: pd.DataFrame) -> dict[str, pd.Series]:
    """Total returns: each instrument of the panel, and their daily rebalanced equal blend. On a
    day on which some instruments have no previous close (a fund's first day), the blend is the
    mean over those that have one; :func:`blend_partial_days` counts such days."""
    r = prices.pct_change(fill_method=None)
    out = {name: r[name] for name in prices.columns}
    if len(prices.columns) > 1:
        out["blend"] = r.mean(axis=1, skipna=True)  # NaN only if no instrument has a return
    return out


def blend_partial_days(prices: pd.DataFrame, days: pd.DatetimeIndex) -> dict:
    """The days of ``days`` on which the blend is over fewer than all instruments."""
    r = prices.pct_change(fill_method=None).reindex(days)
    short = r.index[r.isna().any(axis=1)]
    return {"n_days": int(len(short)), "days": [str(d.date()) for d in short[:20]]}


def excess_of(benches: dict, rf: pd.Series) -> dict:
    out = {}
    for name, series in benches.items():
        x = series.reindex(rf.index)
        if x.isna().any():
            raise ValueError(f"benchmark {name} has no return on {x.index[x.isna()][0].date()}")
        out[name] = x - rf
    return out


def summary(daily: pd.DataFrame, benches: dict) -> dict:
    """One path (a cell, an average): ``benches`` are excess returns on the same days."""
    dd = safe(stats.drawdown, daily["net"])
    return {
        "sharpe": sharpe_ci(daily["excess"]),
        "sharpe_double_cost": sharpe_ci(daily["excess_2x"]),
        "return_ann_net": float(np.prod(1.0 + daily["net"]) ** (252 / len(daily)) - 1.0),
        "excess_mean_ann": float(daily["excess"].mean() * 252),
        "max_drawdown": dd.get("depth", dd.get("error")),
        "mean_exposure": float(daily["exposure"].mean()),
        "share_of_days_invested": float((daily["exposure"] > 0).mean()),
        "turnover_year": safe(stats.turnover_year, daily).get("turnover_year"),
        "alpha": {name: {"cost_1x": alpha(daily["excess"], b),
                         "cost_2x": alpha(daily["excess_2x"], b)}
                  for name, b in benches.items()},
        "exposure_matched": {name: exposure_matched(daily["excess"], b, daily["exposure"])
                             for name, b in benches.items()},
    }


def full(daily: pd.DataFrame, benches: dict) -> dict:
    """:func:`summary` plus everything PROTOCOL section 4 asks of the headline."""
    x = daily["excess"]
    return {
        **summary(daily, benches),
        "first": str(daily.index[0].date()), "last": str(daily.index[-1].date()),
        "n_days": len(daily),
        "year_table": safe(stats.year_table, x, daily["rf"]),
        "subperiods": safe(stats.subperiod_table, x, k=3),
        "year_share": safe(stats.year_share, x),
        "best_10_days": safe(stats.drop_best_days, x, 10),
        "drawdown_and_time_under_water": safe(stats.drawdown, daily["net"]),
        "min_detectable_sharpe": safe(stats.min_detectable_sharpe, x),
        "turnover": safe(stats.turnover_year, daily),
        "cost_break_even": safe(stats.cost_break_even, daily, cost_bps=COST_BPS),
    }


def lower_alpha_t(head: dict) -> dict:
    """C6.4: criterion 3 takes the lower Newey-West alpha t of the blend and of SPY."""
    t = {name: head["alpha"][name]["cost_1x"].get("t") for name in ("SPY", "blend")}
    return {**t, "lower": min(t.values()) if None not in t.values() else None}


def form(grid_result, benches: dict) -> dict:
    """All cells and the grid average of one form."""
    keys = [engine.combo_key(c) for c in grid_result.cells]
    sharpes = [stats.sharpe(grid_result.excess[k]).get("sharpe")
               if np.ptp(grid_result.excess[k].to_numpy()) > 0 else float("nan") for k in keys]
    diagnostics = grid_result.average.diagnostics
    return {
        "settings": diagnostics["settings"],
        "cells": {k: {**summary(r.daily, benches), "problems": _problems(r.diagnostics)}
                  for k, r in zip(keys, grid_result.results, strict=True)},
        "average": full(grid_result.average.daily, benches),
        "contributions_by_instrument": {k: float(v) for k, v
                                        in grid_result.average.contributions.items()},
        "plateau_share": validate.plateau_share(sharpes),
        "pbo_reported_only": safe(stats.cscv_pbo, grid_result.excess),
    }


def _problems(diagnostics: dict) -> dict:
    return {k: v for k, v in diagnostics.items() if k.startswith("n_") and v}


def daily_table(forms: dict, benches: dict, rf: pd.Series) -> pd.DataFrame:
    """Headline daily paths (one column group per form) and the benchmarks' total returns."""
    out = {"rf": rf}
    out.update({f"ret_{name}": b.reindex(rf.index) for name, b in benches.items()})
    for label, daily in forms.items():
        for column in ("net", "net_2x", "excess", "excess_2x", "exposure", "turnover", "cost"):
            out[f"{label}_{column}"] = daily[column]
    table = pd.DataFrame(out)
    table.index.name = "date"
    return table


def frozen():
    """(pre-registration, frozen.csv row), verified."""
    return prereg.require_frozen(data.ID)


def info(purpose: str, key: str, note: str = "", **params):
    return engine.RunInfo(team=TEAM, candidate=data.ID, hypothesis_id=HYPOTHESIS[key],
                          purpose=purpose, params=params, note=note)


def runs(panel, grid: dict, costs, purpose: str, signal_same_day, signal_next_day,
         missing: str):
    """The grid in the 15:40 (17:10) form at lag 0 and in the lag-1 form, both registered."""
    same = engine.run_grid(panel, signal_same_day, grid, costs, cash="tbill", lag=0,
                           execution="intraday_1540", info=info(purpose, "1540"), missing=missing)
    nxt = engine.run_grid(panel, signal_next_day, grid, costs, cash="tbill", lag=1,
                          info=info(purpose, "lag1", LAG1_NOTE), missing=missing)
    return same, nxt


def fred_variant(panel, signal, grid: dict, costs, purpose: str, key: str, *, lag: int,
                 missing: str, execution: str | None = None):
    """The registered robustness run with FRED VIXCLS (C12). ``purpose``: "robustness" on the
    development panel; the panel's own kind on a locked or replication panel."""
    return engine.run_grid(panel, signal, grid, costs, cash="tbill", lag=lag,
                           execution=execution, info=info(purpose, key, ROBUST_NOTE),
                           missing=missing)


def variant_block(grid_result, primary, benches: dict) -> dict:
    """All cells and the average of the FRED-VIX variant, and its paired difference to the
    primary run. Nothing here enters a criterion or a falsifier."""
    return {"label": "registered robustness, decides nothing", "source": data.FRED_VIX_SOURCE,
            **form(grid_result, benches),
            "sharpe_minus_primary": safe(
                stats.bootstrap_sharpe_diff, grid_result.average.daily["excess"],
                primary.average.daily["excess"], n_boot=2000, seed=0),
            "days_on_which_the_average_differs": int(
                (~np.isclose(grid_result.average.daily["net"], primary.average.daily["net"],
                             rtol=0.0, atol=1e-12)).sum())}


def orders_per_year(signal, panel, grid: dict) -> dict:
    """Order rows inside the evaluation window per year, per cell (no return involved)."""
    years = len(panel.prices.loc[panel.eval_start:panel.eval_end]) / 252
    return {engine.combo_key(c): len(signal(panel, **c).loc[panel.eval_start:]) / years
            for c in cells_of(grid)}

