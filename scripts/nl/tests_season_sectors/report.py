"""Probes, runs, saved paths and statistics of season_sectors, shared by run_dev.py,
run_locked.py and run_replication.py so that every stage produces the same numbers.

Books (registry hypothesis id):
    cells         H1               the rule, one cell per winter_start (and winter_list)
    benchmark     C1_benchmark     the index (SPY, or the French market) bought and held
    mix           C2_mix           half in each list all year, reset on the cell's switch days
    reverse       C3_reverse       the placebo: the lists swapped, one per cell
    start_months  C4_start_month   the rule with the widest lists, started in each other month
    halloween     C5_halloween     the index in winter, T-bills in summer, per winter_start
    rotation      C6_rotation      same-month rotation among the nine funds of 1998
    nine_equal    C6_nine_equal    the nine funds in equal weights, reset monthly

The season spread x is the rule's return minus the reverse rule's: the winter list minus the
summer list in winter, the opposite in summer.
"""

from __future__ import annotations

import json
import subprocess
import sys
import traceback
from dataclasses import asdict, dataclass, field
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from bench import confirm, engine, probes, registry, series, stats, tier, validate

from quantdesk.validation import json_safe

from . import data, rule

CANDIDATE = "season_sectors"
ROOT = Path(__file__).resolve().parents[3]
CFG = rule.CONFIG
N_BOOT = 5000
SEED = 0
FROZEN_CODE = ("scripts/nl/tests_season_sectors", "config/research/season_sectors.yaml",
               "scripts/nl/bench")
#: books whose weights are fixed numbers on calendar dates: no price can move them, so the
#: look-ahead probe cannot show that they "react" (its ``ok``); they must only ``pass``
CALENDAR_ONLY = ("cells", "benchmark", "mix", "reverse", "start_months", "halloween",
                 "nine_equal")
ALL_BOOKS = ("benchmark", "mix", "reverse", "start_months", "halloween", "rotation",
             "nine_equal")
SET_BOOKS = ("benchmark", "mix", "reverse", "start_months", "halloween")
SERIES_NOTE = ("monthly value-weighted French industry returns: list return = mean of its "
               "industries, cost booked in the first month after a switch; lag 0 by the lead's "
               "ruling of 23 Dec 2026 (the signal is the calendar)")


@dataclass(frozen=True)
class Universe:
    """The names of one data set."""

    winter: dict                    # grid value of winter_list -> the winter list
    summer: tuple
    wide: str                       # the winter list of the start-month rows, and the only one
    benchmark: str                  # where the set's grid has no winter_list
    nine: tuple = ()                # comparison 6; empty where it is not run
    mapping: dict = field(default_factory=dict)   # fund -> column of the extra "french12"
    cheap: dict = field(default_factory=dict)     # instrument -> basis points a side, if not 5

    def lists(self, winter_list=None) -> tuple[list, list]:
        key = self.wide if winter_list is None else winter_list
        if key not in self.winter:
            raise ValueError(f"winter_list must be one of {sorted(self.winter)}, got {key!r}")
        return list(self.winter[key]), list(self.summer)

    def renamed(self, prefix: str) -> Universe:
        """The same universe with ``prefix`` before every instrument (made-up data)."""
        def p(x):
            return f"{prefix}{x}"
        return Universe({k: tuple(map(p, v)) for k, v in self.winter.items()},
                        tuple(map(p, self.summer)), self.wide, p(self.benchmark),
                        tuple(map(p, self.nine)), {p(k): v for k, v in self.mapping.items()},
                        {p(k): v for k, v in self.cheap.items()})


def _universe(cfg: dict, **more) -> Universe:
    winter = cfg["winter"]
    if not isinstance(winter, dict):
        winter = {"named": winter}
    return Universe({k: tuple(v) for k, v in winter.items()}, tuple(cfg["summer"]),
                    cfg.get("start_months", next(iter(winter))),
                    cfg.get("benchmark", cfg.get("market")), **more)


FUNDS = _universe(CFG["funds"], nine=tuple(CFG["funds"]["nine"]),
                  mapping=dict(CFG["rotation"]["map"]), cheap=dict(CFG["bps"]))
GLOBAL = _universe(CFG["global"], cheap=dict(CFG["bps"]))
FRENCH_17 = _universe(CFG["french_17"])
FRENCH_49 = _universe(CFG["french_49"])
SPLIT = pd.Timestamp(CFG["split"])
DEV_PERIODS = {"to_2006_12": (None, SPLIT), "from_2007_01": (SPLIT + pd.Timedelta(days=1), None)}
SUB_PERIODS = {name: (pd.Timestamp(a), None if b is None else pd.Timestamp(b))
               for name, (a, b) in CFG["french_49"]["sub_periods"].items()}


# ----------------------------------------------------------------------------- places, files
def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def private_dir() -> Path:
    """Daily paths: in the store of the main checkout, never in git."""
    return data.store_dir() / "nl_results" / CANDIDATE


def rounded(obj, digits: int = 6):
    if isinstance(obj, dict):
        return {k: rounded(v, digits) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [rounded(v, digits) for v in obj]
    return round(obj, digits) if isinstance(obj, float) else obj


def write_json(path: Path, obj, overwrite: bool = False) -> None:
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} exists: results are not overwritten")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rounded(json_safe(obj)), indent=1) + "\n")


def code_state() -> dict:
    """The commit and any uncommitted change in the frozen code."""
    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        if done.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout.strip()
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *FROZEN_CODE).splitlines()}


def registry_rows() -> int:
    """Rows of the trial register that belong to this candidate."""
    return sum(1 for row in registry.read_csv_rows(
        registry.registry_path(), registry.HEADER) if row["candidate"] == CANDIDATE)


# ----------------------------------------------------------------------------------- books
def cell_book(panel, winter_start, winter_list=None, *, uni: Universe, book) -> pd.DataFrame:
    """One cell of the grid for ``book`` (rule.signal, rule.reverse or rule.mix)."""
    winter, summer = uni.lists(winter_list)
    return book(panel, winter_start, winter, summer)


def start_book(panel, start_month: int, *, uni: Universe) -> pd.DataFrame:
    """Comparison 4: the rule with the widest lists, the winter beginning in ``start_month``."""
    return rule.signal(panel, start_month, *uni.lists())


def other_starts(grid: dict) -> list[int]:
    """The calendar months that are not a winter_start of the grid."""
    used = {rule.start_month(v) for v in grid["winter_start"]}
    return [m for m in rule.ALL_MONTHS if m not in used]


def costs_of(pre_costs: dict, uni: Universe) -> engine.Costs:
    """The front matter's costs, with the cheaper instruments of the configuration."""
    bps = pre_costs["bps"]
    if uni.cheap:
        bps = {**uni.cheap, "*": bps}
    return engine.Costs(**{**pre_costs, "bps": bps})


def book_signals(uni: Universe, grid: dict, books=ALL_BOOKS) -> list[tuple]:
    """``(book, signal, grid of that book)`` of everything that is run; {} = a single book."""
    timing = {"winter_start": list(grid["winter_start"])}
    table = {
        "benchmark": (partial(rule.hold, name=uni.benchmark), {}),
        "mix": (partial(cell_book, uni=uni, book=rule.mix), grid),
        "reverse": (partial(cell_book, uni=uni, book=rule.reverse), grid),
        "start_months": (partial(start_book, uni=uni), {"start_month": other_starts(grid)}),
        "halloween": (partial(rule.halloween, name=uni.benchmark), timing),
        "rotation": (partial(rule.rotation, mapping=uni.mapping), {}),
        "nine_equal": (partial(rule.equal_monthly, names=uni.nine), {}),
    }
    out = [("cells", partial(cell_book, uni=uni, book=rule.signal), grid)]
    return out + [(name, *table[name]) for name in books]


# ---------------------------------------------------------------------------------- probes
def probe_all(panel, uni: Universe, grid: dict, books=ALL_BOOKS, cuts: int = 12) -> list[dict]:
    """The look-ahead probe on every book and cell. Weights only, no performance."""
    out = []
    for name, signal, own in book_signals(uni, grid, books):
        for params in (validate.grid_cells(own) if own else [{}]):
            got = probes.lookahead(signal, panel, params, cuts=cuts, seed=SEED)
            calendar = name in CALENDAR_ONLY
            out.append({"book": name, "params": params, "passed": got.passed,
                        "reacts": got.reacts, "calendar_only": calendar,
                        "ok": bool(got.passed and (got.reacts or calendar)),
                        "message": got.message(), "warnings": got.warnings,
                        "errors": got.errors, "cuts": len(got.cuts)})
    return out


def probe_summary(rows: list[dict]) -> dict:
    return {"books": len(rows), "all_ok": all(r["ok"] for r in rows),
            "passed": sum(r["passed"] for r in rows),
            "react_to_data": sorted({r["book"] for r in rows if r["reacts"]}),
            "calendar_only": sorted({r["book"] for r in rows if not r["reacts"]}),
            "warnings": sorted({w for r in rows for w in r["warnings"]}),
            "errors": sum(len(r["errors"]) for r in rows)}


# ------------------------------------------------------------------------------------ runs
HYPOTHESIS = {"cells": "H1", "benchmark": "C1_benchmark", "mix": "C2_mix",
              "reverse": "C3_reverse", "start_months": "C4_start_month",
              "halloween": "C5_halloween", "rotation": "C6_rotation",
              "nine_equal": "C6_nine_equal"}


#: the books that trade the index: they take the cheaper cost of the configuration (SPY 2 bp)
INDEX_BOOKS = ("benchmark", "halloween")


def run_books(panel, uni: Universe, *, grid: dict, costs: dict, cash: str, lag: int,
              team: str, purpose: str, other_purpose: str, books=ALL_BOOKS, note: str = "",
              missing: str = "error", on_result=None) -> dict:
    """Every book through the engine; a real panel writes one registry row per run.

    ``grid``: the pre-registered grid of the set. ``costs``: the ``costs`` of the front matter
    (or of the replication set); the books that trade the index pay :func:`costs_of`, all
    others exactly these, so that the cells carry the pre-registered cost setting. ``purpose``:
    of the cells; ``other_purpose``: of the comparison rows. Rows that are no cell of the grid
    carry the whole grid in their parameters, which is what the bench asks of a run on locked
    or replication data. ``missing="hold"`` (the readers' runs): a missing price is carried and
    counted instead of stopping a read that cannot be repeated."""
    plain, index_costs = engine.Costs(**costs), costs_of(costs, uni)
    def info(name: str, kind: str, params: dict):
        if panel.kind == "synthetic":
            return None
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=HYPOTHESIS[name],
                              purpose=kind, params=params, note=note)

    out: dict = {}
    whole = {"grid": dict(grid)}
    for name, signal, own in book_signals(uni, grid, books):
        kind = purpose if name == "cells" else other_purpose
        label = {} if name == "cells" else {"book": name}
        paid = index_costs if name in INDEX_BOOKS else plain
        if own:
            params = label if own is grid else {**label, **whole}
            got = engine.run_grid(panel, signal, own, paid, cash=cash, lag=lag,
                                  missing=missing, info=info(name, kind, params))
        else:
            frame = signal(panel)
            got = engine.run_weights(panel, frame, paid, cash=cash, lag=lag, missing=missing,
                                     info=info(name, kind, {**label, **whole}))
            if name == "rotation":
                got.diagnostics["chosen"] = rule.chosen(frame)
                got.diagnostics["first_row"] = str(frame.index[0].date()) if len(frame) else None
        out[name] = got
        if on_result is not None:
            on_result(name, got)
    return out


def monthly_returns(panel) -> pd.DataFrame:
    """The returns of the evaluation window of a panel of chained monthly levels."""
    returns = panel.prices.pct_change(fill_method=None)
    return returns.loc[panel.eval_start:panel.eval_end]


def run_series_books(panel, uni: Universe, *, grid: dict, switch_cost: float, cash: str,
                     lag: int, team: str, purpose: str, note: str = SERIES_NOTE,
                     on_result=None) -> dict:
    """The monthly set: the paper's strategy as return series (no engine): cells, mix, reverse,
    the other start months and the market, each with its registry row on a real panel."""
    returns = monthly_returns(panel)
    winter_names, summer_names = uni.lists()
    winter = rule.list_return(returns, winter_names)
    summer = rule.list_return(returns, summer_names)
    index = returns.index

    def info(name: str, params: dict):
        if panel.kind == "synthetic":
            return None
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=HYPOTHESIS[name],
                              purpose=purpose, params=params, note="")

    def frames(cells: list[dict], key: str, cold: pd.Series, warm: pd.Series, cost: float):
        before = pd.DataFrame({engine.combo_key(c): rule.season_series(cold, warm, c[key])
                               for c in cells})
        paid = pd.DataFrame({engine.combo_key(c): rule.switch_cost(index, c[key], cost)
                             for c in cells})
        return before, paid

    run = partial(series.run_series_grid, panel, lag=lag, cash=cash, basis="total", note=note)
    whole = {"grid": dict(grid)}
    cells = validate.grid_cells(grid)
    starts = [{"start_month": m} for m in other_starts(grid)]
    out: dict = {}
    plans = (
        ("cells", cells, "winter_start", winter, summer, switch_cost, {}),
        ("reverse", cells, "winter_start", summer, winter, switch_cost, {"book": "reverse"}),
        ("mix", cells, "winter_start", (winter + summer) / 2, (winter + summer) / 2, 0.0,
         {"book": "mix"}),
        ("start_months", starts, "start_month", winter, summer, switch_cost,
         {"book": "start_months", **whole}),
    )
    for name, group, key, cold, warm, cost, params in plans:
        before, paid = frames(group, key, cold, warm, cost)
        out[name] = run(before, cost=paid, info=info(name, params))
        if on_result is not None:
            on_result(name, out[name])
    out["benchmark"] = series.run_series(
        panel, returns[uni.benchmark], lag=lag, cash=cash, basis="total", note=note,
        info=info("benchmark", {"book": "benchmark", **whole}))
    if on_result is not None:
        on_result("benchmark", out["benchmark"])
    return out


def save_paths(folder: Path, label: str, name: str, result) -> None:
    """Daily columns (and held weights) of one book as parquet; a grid: every cell."""
    folder.mkdir(parents=True, exist_ok=True)
    if isinstance(result, engine.GridResult):
        paths = {engine.combo_key(c): r for c, r in zip(result.cells, result.results, strict=True)}
        paths["average"] = result.average
    else:
        paths = {name: result}
    pd.concat({k: r.daily for k, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_{name}_daily.parquet")
    held = {k: r.held for k, r in paths.items() if r.held.shape[1]}
    if held:
        pd.concat(held, axis=1).to_parquet(folder / f"{label}_{name}_held.parquet")


# ------------------------------------------------------------------------------- statistics
def cagr(returns: pd.Series, ppy: int) -> float:
    """Compound return a year of a path of simple returns."""
    return float(np.prod(1.0 + returns.to_numpy()) ** (ppy / len(returns)) - 1.0)


def invested(daily: pd.DataFrame) -> pd.DataFrame:
    """``daily`` from the first day a position is held (books that start later than the window)."""
    held = (daily["exposure"] > 0).to_numpy()
    if not held.any():
        raise ValueError("the book never holds a position")
    return daily.iloc[int(np.argmax(held)):]


def path_block(daily: pd.DataFrame, ppy: int) -> dict:
    """Excess Sharpe with its bootstrap interval, compound returns, largest loss."""
    x = daily["excess"]
    boot = stats.bootstrap_sharpe(x, n_boot=N_BOOT, seed=SEED, ppy=ppy)
    fall = stats.drawdown(daily["net"])
    return {
        "sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"], "block": boot["block"],
        "sharpe_double_cost": stats.sharpe(daily["excess_2x"], ppy)["sharpe"],
        "cagr": cagr(daily["net"], ppy), "cagr_double_cost": cagr(daily["net_2x"], ppy),
        "mean_excess_a_year": float(x.mean() * ppy),
        "volatility": float(x.std(ddof=1) * np.sqrt(ppy)),
        "largest_loss": fall["depth"], "peak": fall["peak"], "trough": fall["trough"],
        "recovery": fall["recovery"],
        "longest_under_water_periods": fall["longest_underwater_days"],
        "share_under_water": fall["share_underwater"],
        "turnover_a_year": float(daily["turnover"].mean() * ppy),
        "cost_a_year": float(daily["cost"].mean() * ppy),
        "first": daily.index[0], "last": daily.index[-1], "n": len(daily),
    }


def versus(y: pd.DataFrame, x: pd.DataFrame, name: str, ppy: int) -> dict:
    """``y`` against ``x`` on the same days: paired Sharpe difference (bootstrap), difference of
    the compound returns, Newey-West t of the mean return difference, alpha of y on x."""
    if not y.index.equals(x.index):
        raise ValueError("the two paths cover different days")
    gap = stats.bootstrap_sharpe_diff(y["excess"], x["excess"], n_boot=N_BOOT, seed=SEED, ppy=ppy)
    spread = y["net"] - x["net"]
    mean = stats.mean_t(spread, ppy=ppy)
    fit = stats.newey_west_alpha(y["excess"], x["excess"].rename(name), ppy=ppy)
    return {
        "against": name,
        "sharpe_difference": gap["diff"], "lo": gap["lo"], "hi": gap["hi"],
        "share_of_draws_not_above": gap["p_le_zero"], "block": gap["block"],
        "cagr_difference": cagr(y["net"], ppy) - cagr(x["net"], ppy),
        "mean_return_difference_a_year": mean["mean_ann"], "t_mean_difference": mean["t"],
        "tracking_error": float(spread.std(ddof=1) * np.sqrt(ppy)),
        "correlation": float(np.corrcoef(y["net"], x["net"])[0, 1]),
        "alpha_a_year": fit["alpha_ann"], "t_alpha": fit["t_alpha"], "p_alpha": fit["p_alpha"],
        "beta": fit["betas"][name], "r2": fit["r2"], "lags": fit["lags"],
    }


def factor_block(daily: pd.DataFrame, factors: pd.DataFrame | None, ppy: int) -> dict:
    """Newey-West alpha against the pre-registered factors, on the days that have them."""
    if factors is None or factors.empty:
        return {"error": "no factor data"}
    x = factors.reindex(daily.index).dropna()
    fit = stats.newey_west_alpha(daily["excess"].loc[x.index], x, ppy=ppy)
    return {"alpha_a_year": fit["alpha_ann"], "t_alpha": fit["t_alpha"], "p_alpha": fit["p_alpha"],
            "betas": fit["betas"], "r2": fit["r2"], "n": fit["n_obs"],
            "days_without_factors": int(len(daily) - len(x)), "last_factor_day": x.index[-1]}


def mean_block(x: pd.Series, ppy: int) -> dict | None:
    """Mean a year and Newey-West t of a series; None where it is too short to say anything."""
    if len(x) < 12 or float(np.ptp(x.to_numpy())) == 0.0:
        return None
    got = stats.mean_t(x, ppy=ppy)
    return {"mean_a_year": got["mean_ann"], "t": got["t"], "p_two_sided": got["p"],
            "n": got["n_obs"], "lags": got["lags"], "first": x.index[0], "last": x.index[-1]}


def spread_block(rule_daily: pd.DataFrame, reverse_daily: pd.DataFrame, ppy: int,
                 periods: dict | None = None) -> dict:
    """The season spread x = rule minus reverse rule (net), whole and by period
    (``periods``: name -> (first, last), None = open)."""
    x = rule_daily["net"] - reverse_daily["net"]
    out = {"whole": mean_block(x, ppy),
           "volatility": float(x.std(ddof=1) * np.sqrt(ppy))}
    for name, (first, last) in (periods or {}).items():
        out[name] = mean_block(x.loc[first:last], ppy)
    return out


def by_timing(grid) -> dict:
    """{winter_start value: mean of the daily frames of its cells} of a grid of the rule."""
    out: dict = {}
    for cell, result in zip(grid.cells, grid.results, strict=True):
        out.setdefault(cell["winter_start"], []).append(result.daily)
    return {key: sum(frames) / len(frames) for key, frames in out.items()}


def half_year_block(cells, reverse, ppy: int) -> dict:
    """Per winter_start: the mean return of each list in each half-year (before costs, per
    half-year) and "winter list minus summer list" in winter and in summer with its t. In winter
    the rule holds the winter list and the reverse rule the summer list; in summer the opposite."""
    half = ppy / 2.0
    out = {}
    ours, theirs = by_timing(cells), by_timing(reverse)
    for key, daily in ours.items():
        a, b = daily["gross"], theirs[key]["gross"]
        cold = pd.Series(rule.in_winter(a.index.month, rule.start_month(key)), index=a.index)
        gap = (a - b).where(cold, b - a)            # winter list minus summer list, every day
        winter, summer = mean_block(gap[cold], ppy), mean_block(gap[~cold], ppy)
        out[str(key)] = {
            "winter_list_in_winter": float(a[cold].mean() * half),
            "summer_list_in_winter": float(b[cold].mean() * half),
            "winter_list_in_summer": float(b[~cold].mean() * half),
            "summer_list_in_summer": float(a[~cold].mean() * half),
            "winter_minus_summer_list_in_winter": float(gap[cold].mean() * half),
            "t_in_winter": None if winter is None else winter["t"],
            "winter_minus_summer_list_in_summer": float(gap[~cold].mean() * half),
            "t_in_summer": None if summer is None else summer["t"],
            "difference_winter_minus_summer": float((gap[cold].mean() - gap[~cold].mean()) * half),
            "t_difference": (mean_block(a - b, ppy) or {}).get("t"),
            "periods_in_winter": int(cold.sum()), "periods_in_summer": int((~cold).sum()),
        }
    return out


def cells_block(books: dict, ppy: int) -> list[dict]:
    """Every cell: its own numbers, and against its own mix and its own reverse rule."""
    out = []
    grid = books["cells"]
    for k, (cell, result) in enumerate(zip(grid.cells, grid.results, strict=True)):
        daily = result.daily
        row = {**cell, "sharpe": stats.sharpe(daily["excess"], ppy)["sharpe"],
               "sharpe_double_cost": stats.sharpe(daily["excess_2x"], ppy)["sharpe"],
               "cagr": cagr(daily["net"], ppy),
               "largest_loss": stats.drawdown(daily["net"])["depth"],
               "fills": int((daily["turnover"] > 0).sum()),
               "turnover_a_year": float(daily["turnover"].mean() * ppy),
               "cost_a_year": float(daily["cost"].mean() * ppy)}
        for name in ("mix", "reverse"):
            if name in books:
                other = books[name].results[k].daily
                row[f"sharpe_{name}"] = stats.sharpe(other["excess"], ppy)["sharpe"]
                row[f"cagr_{name}"] = cagr(other["net"], ppy)
        if "reverse" in books:
            spread = mean_block(daily["net"] - books["reverse"].results[k].daily["net"], ppy)
            row["season_spread_a_year"] = None if spread is None else spread["mean_a_year"]
            row["t_season_spread"] = None if spread is None else spread["t"]
        out.append(row)
    return out


def start_month_block(books: dict, uni: Universe, ppy: int) -> dict:
    """The twelve start months of the rule with the widest lists: Sharpe, compound return, and
    the season spread of each start (its path minus the path that starts six months later)."""
    paths = {int(c["start_month"]): r.daily
             for c, r in zip(books["start_months"].cells, books["start_months"].results,
                             strict=True)}
    for cell, result in zip(books["cells"].cells, books["cells"].results, strict=True):
        if cell.get("winter_list", uni.wide) == uni.wide:
            paths[rule.start_month(cell["winter_start"])] = result.daily
    if sorted(paths) != list(rule.ALL_MONTHS):
        raise ValueError(f"start months {sorted(paths)}: twelve are needed")
    table = {}
    for month in rule.ALL_MONTHS:
        daily, mirror = paths[month], paths[(month + 5) % 12 + 1]
        spread = mean_block(daily["net"] - mirror["net"], ppy)
        table[str(month)] = {
            "sharpe": stats.sharpe(daily["excess"], ppy)["sharpe"], "cagr": cagr(daily["net"], ppy),
            "season_spread_a_year": None if spread is None else spread["mean_a_year"],
            "t_season_spread": None if spread is None else spread["t"]}
    ranks = pd.Series({m: v["sharpe"] for m, v in table.items()}).rank(ascending=False)
    return {"winter_list": uni.wide, "table": table,
            "rank_by_sharpe": {m: int(r) for m, r in ranks.items()}}


def year_block(paths: dict[str, pd.DataFrame], ppy: int) -> dict:
    """Net total return of each calendar year, per path."""
    tables = {name: stats.year_table(d["excess"], d["rf"], ppy=ppy) for name, d in paths.items()}
    years = sorted({y for t in tables.values() for y in t})
    return {y: {name: t[y]["return"] for name, t in tables.items() if y in t} for y in years}


def late_block(daily: pd.DataFrame, others: dict[str, pd.DataFrame], ppy: int) -> dict:
    """A book that may start later than the window, and the other paths on its own days."""
    own = invested(daily)
    out = path_block(own, ppy)
    out["same_days"] = {name: {"sharpe": stats.sharpe(d.loc[own.index, "excess"], ppy)["sharpe"],
                               "cagr": cagr(d.loc[own.index, "net"], ppy)}
                        for name, d in others.items()}
    return out


def attempt(out: dict, key: str, how) -> None:
    """A block that fails is recorded with its error; the others are still computed (a one-time
    read must not be lost to one statistic)."""
    try:
        out[key] = how()
    except Exception as exc:
        out[key] = {"error": f"{type(exc).__name__}: {exc}"}
        out["errors"].append(key)
        print(f"STATISTIC {key} FAILED:\n{traceback.format_exc()}", file=sys.stderr)


def statistics(books: dict, uni: Universe, *, ppy: int, factors: pd.DataFrame | None = None,
               pre=None, periods: dict | None = None) -> dict:
    """All numbers of one evaluation window. ``periods``: the sub-periods of the season spread.
    ``pre``: the pre-registration, where the tier inputs of the bench are wanted (development;
    the grid must be the pre-registered one)."""
    grid = books["cells"]
    average, bench = grid.average.daily, books["benchmark"].daily
    mix, reverse = books["mix"].average.daily, books["reverse"].average.daily
    out: dict = {"window": [average.index[0], average.index[-1]], "n": len(average), "ppy": ppy,
                 "settings": grid.results[0].diagnostics["settings"], "errors": []}
    attempt(out, "headline_grid_average", lambda: path_block(average, ppy))
    attempt(out, "benchmark", lambda: {"name": uni.benchmark, **path_block(bench, ppy)})
    attempt(out, "mix", lambda: path_block(mix, ppy))
    attempt(out, "reverse", lambda: path_block(reverse, ppy))
    attempt(out, "average_against_benchmark", lambda: versus(average, bench, uni.benchmark, ppy))
    attempt(out, "average_against_mix", lambda: versus(average, mix, "mix", ppy))
    attempt(out, "average_against_reverse", lambda: versus(average, reverse, "reverse", ppy))
    attempt(out, "falsifier_1_not_above_mix",
            lambda: not out["average_against_mix"]["sharpe_difference"] > 0)
    attempt(out, "falsifier_3_reverse_as_good",
            lambda: not out["average_against_reverse"]["sharpe_difference"] > 0)
    attempt(out, "season_spread", lambda: spread_block(average, reverse, ppy, periods))
    attempt(out, "half_years", lambda: half_year_block(grid, books["reverse"], ppy))
    attempt(out, "alpha_factors", lambda: factor_block(average, factors, ppy))
    attempt(out, "cells", lambda: cells_block(books, ppy))
    attempt(out, "cell_spread", lambda: {
        "sharpe": [min(c["sharpe"] for c in out["cells"]), max(c["sharpe"] for c in out["cells"])],
        "cagr": [min(c["cagr"] for c in out["cells"]), max(c["cagr"] for c in out["cells"])],
        "share_positive": validate.plateau_share([c["sharpe"] for c in out["cells"]])})
    if "start_months" in books:
        attempt(out, "start_months", lambda: start_month_block(books, uni, ppy))
    others = {"rule_average": average, "benchmark": bench, "mix": mix}
    if "halloween" in books:
        attempt(out, "halloween", lambda: {
            **path_block(books["halloween"].average.daily, ppy),
            "share_of_days_invested": float((books["halloween"].average.daily["exposure"] > 0)
                                            .mean()),
            "cells": [{**c, "sharpe": stats.sharpe(r.daily["excess"], ppy)["sharpe"],
                       "cagr": cagr(r.daily["net"], ppy)}
                      for c, r in zip(books["halloween"].cells, books["halloween"].results,
                                      strict=True)]})
    for name in ("rotation", "nine_equal"):
        if name in books:
            attempt(out, name, lambda n=name: late_block(books[n].daily, others, ppy))
    if "rotation" in books and "nine_equal" in books:
        attempt(out, "rotation_against_nine_equal", lambda: versus(
            invested(books["rotation"].daily),
            books["nine_equal"].daily.loc[invested(books["rotation"].daily).index],
            "nine_equal", ppy))
        out["rotation_chosen"] = books["rotation"].diagnostics.get("chosen")
        out["rotation_first_row"] = books["rotation"].diagnostics.get("first_row")
    attempt(out, "years", lambda: year_block(
        {"rule_average": average, "benchmark": bench, "mix": mix, "reverse": reverse}, ppy))
    every = [r for b in books.values() for r in getattr(b, "results", [b])]
    attempt(out, "diagnostics", lambda: {
        k: int(sum(r.diagnostics.get(k, 0) for r in every))
        for k in ("n_missing_prices", "n_skipped_orders", "n_unfilled", "n_delistings")})
    if pre is not None:
        head = validate.headline(pre, grid)
        both = {uni.benchmark: bench["net"], "all-year mix": mix["net"]}
        attempt(out, "tier_inputs", lambda: asdict(tier.from_results(
            pre, head, grid, benchmark=both, prior_confirmed=None, tradable_declared=None,
            factors=None if factors is None else factors.reindex(head.daily.index))))
        attempt(out, "confirmatory_p", lambda: confirm.confirmatory_p(pre, head, benchmark=both))
        attempt(out, "min_detectable_sharpe",
                lambda: stats.min_detectable_sharpe(average["excess"], ppy=ppy, seed=SEED))
    return out


def reproduction_block(cells, ppy: int) -> dict:
    """The paper's Table 6 from the ``november`` cell before costs: mean and standard deviation
    a month, and the mean in winter and in summer months, in percent, beside the published
    numbers."""
    daily = next(r.daily for c, r in zip(cells.cells, cells.results, strict=True)
                 if rule.start_month(c["winter_start"]) == rule.STARTS["november"])
    out = {}
    for window, published in CFG["french_49"]["table_6"].items():
        first, last = window.split(":")
        x = daily["gross"].loc[first:last]
        cold = rule.in_winter(x.index.month, rule.STARTS["november"])
        ours = {"mean": float(x.mean() * 100), "sd": float(x.std(ddof=1) * 100),
                "winter": float(x[cold].mean() * 100), "summer": float(x[~cold].mean() * 100)}
        out[window] = {"months": len(x), "ours": ours, "published": published,
                       "difference": {k: ours[k] - published[k] for k in published}}
    return out


def summary_lines(name: str, out: dict) -> str:
    """A short print of the headline figures."""
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, {out['n']} "
             f"periods; failed blocks: {out['errors']}"]
    for key in ("headline_grid_average", "benchmark", "mix", "reverse"):
        p = out.get(key, {"error": "not run"})
        if "error" not in p:
            lines.append(f"{key:22s} excess Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to "
                         f"{p['hi']:.3f}), compound {p['cagr']:.2%}, largest loss "
                         f"{p['largest_loss']:.1%}")
    for key in ("average_against_mix", "average_against_benchmark", "average_against_reverse"):
        d = out.get(key, {"error": "not run"})
        if "error" not in d:
            lines.append(f"rule minus {d['against']}: Sharpe {d['sharpe_difference']:.3f} "
                         f"({d['lo']:.3f} to {d['hi']:.3f}), compound "
                         f"{d['cagr_difference']:.2%}, alpha {d['alpha_a_year']:.2%} "
                         f"(t {d['t_alpha']:.2f})")
    s = out.get("season_spread", {"error": "not run"})
    if "error" not in s:
        for key, part in s.items():
            if isinstance(part, dict):
                lines.append(f"season spread {key}: {part['mean_a_year']:.2%} a year "
                             f"(t {part['t']:.2f}, n {part['n']})")
    return "\n".join(lines)


# ------------------------------------------------------- made-up data (tests and --check runs)
def _made_up_returns(index: pd.DatetimeIndex, names: list[str], scale: float,
                     seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    market = rng.normal(0.03 * scale**2, scale, (len(index), 1))
    own = rng.normal(0.0, scale, (len(index), len(names)))
    return pd.DataFrame(0.7 * market + 0.7 * own, index=index, columns=names)


def made_up_history(names: list[str], last: str, months: int = 420, seed: int = 5
                    ) -> pd.DataFrame:
    """A monthly table like the extra ``french12``: returns and an ``available`` date."""
    index = pd.date_range(end=pd.Timestamp(last) + pd.offsets.MonthEnd(0), periods=months,
                          freq="ME")
    table = _made_up_returns(index, names, 0.05, seed)
    table["available"] = index + pd.offsets.MonthEnd(2)
    return table[table["available"] <= pd.Timestamp(last)]


def made_up_daily(uni: Universe = FUNDS, first: str = "1999-01-04", last: str = "2012-12-31",
                  eval_start: str | None = None, seed: int = 0):
    """``(panel, universe)`` with the shape of a fund panel: NYSE sessions, the universe's
    instruments with ``SYN_`` before the name, T-bill, six factors and the monthly history."""
    from bench.panel import synthetic_panel

    made = uni.renamed("SYN_")
    days = data.nyse_sessions(first, last)
    names = list(dict.fromkeys([*made.nine, *(n for v in made.winter.values() for n in v),
                                *made.summer, made.benchmark]))
    prices = 100.0 * (1.0 + _made_up_returns(days, names, 0.012, seed)).cumprod()
    extra = {"factors": _made_up_returns(days, list(data.FACTORS), 0.006, seed + 1)}
    if made.mapping:
        extra["french12"] = made_up_history(list(made.mapping.values()), last)
    panel = synthetic_panel(prices, pd.Series(0.00008, index=days), extra=extra,
                            eval_start=eval_start)
    return panel, made


def made_up_monthly(uni: Universe = FRENCH_49, first: str = "1950-07-31", months: int = 360,
                    seed: int = 0):
    """``(panel, universe)`` with the shape of the monthly French set: month ends, the ten
    industries and the market, one row before the first return."""
    from bench.panel import synthetic_panel

    made = uni.renamed("SYN_")
    index = pd.date_range(first, periods=months, freq="ME")
    names = [*made.lists()[0], *made.summer, made.benchmark]
    prices = data.with_base_row(_made_up_returns(index, names, 0.05, seed),
                                index[0] - pd.offsets.MonthEnd(1))
    rf = pd.Series(0.003, index=prices.index)
    rf.iloc[0] = 0.0
    return synthetic_panel(prices, rf, eval_start=index[0], ppy=12), made
