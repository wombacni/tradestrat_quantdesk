"""Runs, probes, saved paths and the statistics of protocol section 4, shared by run_dev.py,
run_locked.py and run_shares.py so that all produce the same outputs."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import traceback
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, probes, registry, stats, validate  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_xs_premia import data, rule  # noqa: E402

CANDIDATE = "xs_premia"
HYPOTHESIS = "H1"                 # the frozen rule (the gate's row is "gate")
LOADERS = ("common.py", "loaders_factors.py", "loaders_xasset.py")
# "frozen" = committed at HEAD: nothing here may differ from it at a one-time read
FROZEN_PATHS = ("scripts/nl/tests_xs_premia", "config/research/xs_premia.yaml",
                "scripts/nl/bench", "quantdesk/store.py", "quantdesk/feeds/calendar.py",
                "quantdesk/strategies/momentum_rotation.py")
BEST_DAYS, TOP_NAMES, SUBPERIODS = 10, 5, 3
N_BOOT = rule.CONFIG["statistics"]["n_boot"]
REPLICATION_T = rule.CONFIG["falsified"]["replication_t"]


def stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def default_dirs() -> tuple[Path, Path]:
    """``(bulky, numbers)``: daily paths go outside git, numbers into the research folder."""
    return (data.store_root() / "nl_results" / CANDIDATE,
            registry.research_dir() / "results" / CANDIDATE)


def code_state() -> dict:
    """The commit, every uncommitted change in the frozen code (this folder, its constants, the
    bench, the calendar and rate code) and the content hashes of the data loaders."""
    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        if done.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout.strip()
    changed = git("status", "--porcelain", "--", *FROZEN_PATHS)
    # the loaders belong to team 1B and may not be committed yet: pinned by content instead
    loaders = {n: hashlib.sha256((ROOT / "scripts" / "nl" / "data" / n).read_bytes()).hexdigest()
               for n in LOADERS}
    return {"commit": git("rev-parse", "HEAD"), "uncommitted": changed.splitlines(),
            "loaders_sha256": loaders}


# ------------------------------------------------------------------------------------- runs
def probe_all(panel, pre, signal_fn=rule.signal, cuts: int = 12, seed: int = 0) -> list[dict]:
    """The look-ahead probe on every cell. Weights only."""
    out = []
    for cell in validate.grid_cells(pre.grid):
        got = probes.lookahead(signal_fn, panel, cell, cuts=cuts, seed=seed)
        out.append({"params": cell, "ok": got.ok, "passed": got.passed, "reacts": got.reacts,
                    "reacts_to": got.reacts_to, "message": got.message(),
                    "warnings": got.warnings, "cuts": got.cuts})
    return out


def run_info(panel, pre, *, team: str, purpose: str, params=None, note: str = ""):
    if panel.kind == "synthetic":
        return None
    return engine.RunInfo(team=team, candidate=pre.id, hypothesis_id=HYPOTHESIS, purpose=purpose,
                          params=dict(params or {}), note=note)


def run_etf(panel, pre, *, team: str, purpose: str, signal_fn=rule.signal):
    """The grid through the engine: lag 1, the pre-registered costs, cash at T-bill, a day
    without a price holds."""
    info = run_info(panel, pre, team=team, purpose=purpose)
    return engine.run_grid(panel, signal_fn, pre.grid, engine.Costs(**pre.costs), cash=pre.cash,
                           info=info, lag=1, missing="hold")


def average_rows(panel, grid, signal_fn=rule.signal) -> pd.DataFrame:
    """The orders of the average book: the mean of the cells' rows (all cells order on the same
    days)."""
    frames = [signal_fn(panel, **cell) for cell in validate.grid_cells(grid)]
    if not all(f.index.equals(frames[0].index) for f in frames):
        raise ValueError("the cells do not order on the same days")
    return sum(frames) / len(frames)


def book_facts(panel, grid, book_fn=rule.etf_book) -> list[dict]:
    """Per cell: the order days, how often each bucket had weight, the gross of the book."""
    out = []
    for cell in validate.grid_cells(grid):
        book = book_fn(panel, **cell)
        rows = book.weights.loc[panel.eval_start :]
        gross = rows.abs().sum(axis=1)
        out.append({"params": cell, "first_row": book.weights.index[0] if len(book.weights)
                    else None, "rows_in_window": int(len(rows)),
                    "share_of_tranches_with_weight": book.weighted.loc[panel.eval_start :]
                    .mean().to_dict(), "gross_mean": float(gross.mean()),
                    "gross_min": float(gross.min())})
    return out


# ----------------------------------------------------------------------------------- saving
def first_fill(daily: pd.DataFrame) -> int:
    """Position of the first day with a trade or a position (the entry cost belongs to the
    path)."""
    active = (daily["exposure"].to_numpy() > 0) | (daily["turnover"].to_numpy() > 0)
    if not active.any():
        raise ValueError("no trade and no position on any day")
    return int(np.argmax(active))


def save_results(folder: Path, label: str, results: dict, *, cells=None,
                 from_first_fill_too: bool = False) -> None:
    """What rebuilds the engine's results without a run (scripts/nl/finish_t4/lib.py): for every
    path of ``results`` ({key: Result}) all ``engine.COLUMNS`` and the held weights, as parquet
    with the key as first column level, and ``<label>_settings.json`` with the engine settings,
    data set, contributions and the first day of the window with a trade or a position.
    ``from_first_fill_too``: the same paths cut at that day, as ``<label>_from_first_fill_*``."""
    folder.mkdir(parents=True, exist_ok=True)
    daily = pd.concat({k: r.daily[list(engine.COLUMNS)] for k, r in results.items()}, axis=1)
    held = pd.concat({k: r.held for k, r in results.items()}, axis=1)
    daily.to_parquet(folder / f"{label}_daily.parquet")
    held.to_parquet(folder / f"{label}_held.parquet")
    one = next(iter(results.values()))
    try:
        first = first_fill(one.daily)
    except ValueError:
        first = None
    info = None if one.info is None else {
        k: getattr(one.info, k)
        for k in ("team", "candidate", "hypothesis_id", "purpose", "params", "note")}
    write_json(folder / f"{label}_settings.json", {
        "settings": one.diagnostics["settings"], "dataset": one.dataset, "ppy": one.ppy,
        "info": info, "cells": cells,
        "first_day_with_position": None if first is None else one.daily.index[first],
        "contributions": {k: r.contributions.to_dict() for k, r in results.items()}})
    if from_first_fill_too and first is not None:
        daily.iloc[first:].to_parquet(folder / f"{label}_from_first_fill_daily.parquet")
        held.iloc[first:].to_parquet(folder / f"{label}_from_first_fill_held.parquet")


def save_paths(folder: Path, label: str, grid_result, *, from_first_fill_too: bool = False) -> None:
    """:func:`save_results` for the grid average (key "average", first) and every cell."""
    results = {"average": grid_result.average}
    results |= {engine.combo_key(c): r
                for c, r in zip(grid_result.cells, grid_result.results, strict=True)}
    save_results(folder, label, results, cells=grid_result.cells,
                 from_first_fill_too=from_first_fill_too)


def write_json(path: Path, obj) -> None:
    if path.exists():
        raise FileExistsError(f"{path} exists: results are not overwritten")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(json_safe(obj), indent=1) + "\n")


# ------------------------------------------------------------------------------- statistics
def _try(out: dict, key: str, how) -> None:
    """A block that fails is recorded with its error and printed; the others are still computed
    (a one-time read must not be lost to one statistic)."""
    try:
        out[key] = how()
    except Exception as exc:
        out[key] = {"error": f"{type(exc).__name__}: {exc}"}
        out.setdefault("errors", []).append(key)
        print(f"STATISTIC {key} FAILED:\n{traceback.format_exc()}", file=sys.stderr)


def _total(r: pd.Series) -> float:
    return float(np.prod(1.0 + r.to_numpy()) - 1.0)


def path_block(daily: pd.DataFrame, seed: int = 0) -> dict:
    """Sharpe with bootstrap interval, double cost, t of the mean, totals, sides and costs."""
    x, net = daily["excess"], daily["net"]
    years = len(daily) / 252
    boot = stats.bootstrap_sharpe(x, n_boot=N_BOOT, seed=seed)
    return {
        "sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"], "block": boot["block"],
        "sharpe_double_cost": stats.sharpe(daily["excess_2x"])["sharpe"],
        "t_mean_excess": stats.mean_t(x)["t"], "mean_excess_ann": float(x.mean() * 252),
        "mean_net_ann": float(net.mean() * 252), "vol_ann": float(x.std() * np.sqrt(252)),
        "n_days": len(daily), "cagr_total": float((1.0 + _total(net)) ** (1.0 / years) - 1.0),
        "total_excess": _total(x), "drawdown": stats.drawdown(net),
        "mean_long": float(daily["long"].mean()), "mean_short": float(daily["short"].mean()),
        "mean_positions": float(daily["n_pos"].mean()),
        "share_days_flat": float((daily["exposure"] == 0).mean()),
        "turnover_year": float(daily["turnover"].mean() * 252),
        "cost_ann": float(daily["cost"].mean() * 252),
        "borrow_ann": float(daily["borrow"].mean() * 252),
        "cash_income_ann": float(daily["cash_income"].mean() * 252),
    }


def from_first_fill(daily: pd.DataFrame, seed: int = 0) -> dict:
    """The same from the first trade or position, and how long the window was flat before."""
    first = first_fill(daily)
    return {"first_day": daily.index[first], "flat_days_before": first,
            "path": path_block(daily.iloc[first:], seed)}


def cells_block(grid_result, seed: int = 0) -> list[dict]:
    return [{"params": cell, **path_block(result.daily, seed)}
            for cell, result in zip(grid_result.cells, grid_result.results, strict=True)]


def diagnostics_block(grid_result) -> dict:
    """The counts of the engine's lists (skipped orders, carried prices, rolls), summed over the
    cells."""
    out: dict = {}
    for result in grid_result.results:
        for key, value in result.diagnostics.items():
            if key.startswith("n_"):
                out[key] = out.get(key, 0) + int(value)
    return out


def deflated_block(x: pd.Series, grid_result) -> dict:
    """Own trials as bench.tier counts them (the registry's development and robustness runs, the
    gate included, CLARIFICATIONS C7.14), the grid cells alone, and all trials of the
    programme."""
    cells = [stats.sharpe(grid_result.excess[k])["sharpe"] for k in grid_result.excess]
    own = registry.own_trials(CANDIDATE)
    n = max(len(cells), own or 0)
    spread = registry.own_trial_sharpes(CANDIDATE) if n > len(cells) else cells
    out = {"own": stats.dsr(x, trial_sharpes=spread, n_trials=n),
           "grid_only": stats.dsr(x, trial_sharpes=cells), "registered_own_trials": own}
    every, count = registry.trial_sharpes(), registry.count_trials()
    out["programme"] = stats.dsr(x, trial_sharpes=every, n_trials=count) if len(every) > 1 \
        else None
    return out


def on_dates(daily: pd.DataFrame, dates: pd.DatetimeIndex) -> pd.Series:
    """Excess returns on the dates of a reference series: net and T-bill of the days in between
    are compounded into the next of them (identity if the calendars agree)."""
    days = dates[(dates >= daily.index[0]) & (dates <= daily.index[-1])]
    if len(days) < 2:
        raise ValueError("the path and the reference dates do not overlap")
    part = daily.loc[days[0] : days[-1]]
    slot = days.searchsorted(part.index)
    groups = (1.0 + part[["net", "rf"]]).groupby(slot).prod() - 1.0
    return pd.Series((groups["net"] - groups["rf"]).to_numpy(), index=days, name="excess")


def alpha_block(daily: pd.DataFrame, x_frame: pd.DataFrame | None) -> dict:
    """Newey-West regression of the path's excess returns on excess return series."""
    if x_frame is None:
        return {"error": "series not available"}
    x_frame = x_frame.dropna()
    y = on_dates(daily, x_frame.index)
    return {**stats.newey_west_alpha(y, x_frame.loc[y.index]), "first_day": y.index[0],
            "last_day": y.index[-1], "path_last_day": daily.index[-1]}


def bucket_block(contributions: pd.Series, buckets) -> dict:
    return {b.name: float(contributions.reindex(list(b.members)).fillna(0.0).sum())
            for b in buckets}


def falsified_block(daily: pd.DataFrame, kind: str) -> dict:
    """prereg falsified_if for this set."""
    x = daily["excess"]
    if kind == "dev":
        mean = float(x.mean() * 252)
        return {"rule": "development grid average with a negative net mean",
                "mean_excess_ann": mean, "mean_net_ann": float(daily["net"].mean() * 252),
                "falsified": mean < 0}
    if kind == "replication":
        sharpe, t = stats.sharpe(x)["sharpe"], stats.mean_t(x)["t"]
        return {"rule": f"futures: net Sharpe <= 0 or t < {REPLICATION_T}", "sharpe": sharpe,
                "t": t, "falsified": not (sharpe > 0 and t >= REPLICATION_T)}
    return {"rule": "none for the locked period", "falsified": None}


def statistics(pre, grid_result, *, kind: str, spy: pd.Series | None,
               factors: pd.DataFrame | None, buckets, seed: int = 0) -> dict:
    """All statistics of protocol section 4 for one evaluation window.

    ``kind``: "dev", "locked" or "replication". ``spy``: daily excess returns of SPY, ``factors``:
    French mkt_rf, smb, hml, mom (None if not available)."""
    head = validate.headline(pre, grid_result)
    daily = grid_result.average.daily
    x = head.daily["excess"]
    out: dict = {"kind": kind, "window": [daily.index[0], daily.index[-1]], "n_days": len(daily),
                 "dataset": head.dataset, "settings": head.settings,
                 "diagnostics": diagnostics_block(grid_result), "errors": []}
    _try(out, "path", lambda: path_block(daily, seed))
    _try(out, "from_first_fill", lambda: from_first_fill(daily, seed))
    _try(out, "cells", lambda: cells_block(grid_result, seed))
    _try(out, "plateau_share", lambda: validate.plateau_share(
        [stats.sharpe(grid_result.excess[k])["sharpe"] for k in grid_result.excess]))
    _try(out, "alpha_spy", lambda: alpha_block(
        daily, None if spy is None else spy.to_frame("SPY")))
    _try(out, "alpha_factors", lambda: alpha_block(daily, factors))
    _try(out, "deflated_sharpe", lambda: deflated_block(x, grid_result))
    _try(out, "pbo", lambda: stats.cscv_pbo(grid_result.excess))
    _try(out, "years", lambda: stats.year_table(x, daily["rf"]))
    _try(out, "subperiods", lambda: stats.subperiod_table(x, k=SUBPERIODS))
    _try(out, "year_share", lambda: stats.year_share(x))
    _try(out, "without_best_days", lambda: stats.drop_best_days(x, BEST_DAYS))
    contributions = grid_result.average.contributions
    _try(out, "top_names", lambda: stats.top_names_share(contributions, TOP_NAMES))
    _try(out, "by_bucket", lambda: bucket_block(contributions, buckets))
    _try(out, "cost_break_even", lambda: stats.cost_break_even(
        daily, cost_bps=pre.costs["bps"] if kind != "replication" else None))
    _try(out, "min_detectable_sharpe", lambda: stats.min_detectable_sharpe(x, seed=seed))
    _try(out, "falsified", lambda: falsified_block(daily, kind))
    return out


def summary_lines(name: str, out: dict) -> str:
    """A short print of the headline figures."""
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, "
             f"{out['n_days']} days, diagnostics {out['diagnostics']}"]
    p = out["path"]
    if "error" not in p:
        lines.append(f"grid average Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to {p['hi']:.3f}), "
                     f"double cost {p['sharpe_double_cost']:.3f}, t {p['t_mean_excess']:.2f}")
    lines.append(f"falsified {out['falsified']}; errors {out['errors']}")
    return "\n".join(lines)
