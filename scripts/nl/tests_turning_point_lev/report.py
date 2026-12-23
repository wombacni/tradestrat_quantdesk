"""Probes, runs, saved paths and statistics of turning_point_lev, shared by run_dev.py,
run_locked.py and run_replication.py so that every stage produces the same numbers.

Every instrument is simulated on its OWN sessions (the pre-registration: "one instrument, on its
own sessions"): its column of the panel, the T-bill return compounded between its sessions, and
the bench engine's day loop (``engine.simulate_cells``) on that calendar. The checks of
``engine.run_weights`` (``check_run``: no probe panel, the right purpose, only cells of the
frozen grid on locked and replication data; the financing floor) are applied first, and every
run on a real panel writes its registry row. Results count from the later of the instrument's
first fill and the panel's first evaluation day.

Rows of one instrument in one window (registry hypothesis id):
    cells         H1               the four cells of the grid
    index         C1_index         the index at 1 times
    constant_k    C2_constant_k    per cell: constant leverage at its mean start-of-day exposure
    constant_b    C3_constant_b    per cell: constant leverage at its regression beta (funds)
    average       C4_average_200   the 200-day rule, one row per scale
    financing     C5_financing     per cell at T-bill plus 1.0%, derived from the base path (funds)
"""

from __future__ import annotations

import json
import subprocess
import sys
import traceback
from dataclasses import asdict, dataclass, field, replace
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from bench import confirm, engine, probes, registry, stats, tier, validate

from quantdesk.validation import json_safe

from . import data, readings, rule

CANDIDATE = "turning_point_lev"
ROOT = Path(__file__).resolve().parents[3]
N_BOOT = 5000
SEED = 0
FROZEN_CODE = ("scripts/nl/tests_turning_point_lev", "config/research/turning_point_lev.yaml",
               "scripts/nl/bench")
DECIMALS = int(rule.CONFIG["constants_decimals"])
SCENARIO = float(rule.CONFIG["financing_scenario"])
HYPOTHESIS = {"cells": "H1", "index": "C1_index", "constant_k": "C2_constant_k",
              "constant_b": "C3_constant_b", "average": "C4_average_200",
              "financing": "C5_financing"}


# ----------------------------------------------------------------------------- places, files
def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def private_dir() -> Path:
    """Daily paths: in the store of the main checkout, never in git."""
    return data.store_dir() / "nl_results" / CANDIDATE


def rounded(obj, digits: int = 6):
    if isinstance(obj, dict):
        return {k: rounded(v, digits) for k, v in obj.items()}
    if isinstance(obj, list):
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


def key_of(cell: dict) -> str:
    return engine.combo_key(cell)


# ---------------------------------------------------------------------------------- probes
def probe_signals(symbol: str, grid: dict, exchange: str | None) -> list[tuple]:
    """``(row, signal, params, reacts to prices)`` of everything that is run on ``symbol``."""
    common = {"symbol": symbol, "exchange": exchange}
    out = [("cells", partial(rule.signal, **common), cell, True)
           for cell in validate.grid_cells(grid)]
    out += [("average", partial(rule.average_signal, **common), {"scale": s}, True)
            for s in grid["scale"]]
    out += [("constant", partial(rule.constant_signal, **common), {"exposure": 1.3}, False),
            ("index", partial(rule.index_signal, **common), {}, False)]
    return out


def probe_all(panel, symbols, grid: dict, exchange: str | None, cuts: int = 12) -> list[dict]:
    """The look-ahead probe on every row of every instrument. Weights only, no performance.
    Rows whose weights are fixed numbers on the decision dates (constant leverage, the index)
    cannot "react" to prices; they must only pass."""
    out = []
    for symbol in symbols:
        for name, signal, params, reacts in probe_signals(symbol, grid, exchange):
            got = probes.lookahead(signal, panel, params, cuts=cuts, seed=SEED)
            out.append({"symbol": symbol, "row": name, "params": params, "passed": got.passed,
                        "reacts": got.reacts, "must_react": reacts,
                        "ok": bool(got.passed and (got.reacts or not reacts)),
                        "message": got.message(), "warnings": got.warnings,
                        "errors": got.errors, "cuts": len(got.cuts)})
    return out


def probe_summary(rows: list[dict]) -> dict:
    return {"rows": len(rows), "all_ok": all(r["ok"] for r in rows),
            "passed": sum(r["passed"] for r in rows),
            "react_to_prices": sorted({r["row"] for r in rows if r["reacts"]}),
            "fixed_on_decision_dates": sorted({r["row"] for r in rows if not r["reacts"]}),
            "warnings": sorted({w for r in rows for w in r["warnings"]}),
            "errors": sum(len(r["errors"]) for r in rows)}


# ------------------------------------------------------------------------------------ runs
def simulate(panel, symbol: str, levels: pd.Series, rf: pd.Series, frames: list[pd.DataFrame],
             infos: list, costs: engine.Costs, *, cash: str, lag: int, first_day,
             notes: list[str] | None = None) -> list[engine.Result]:
    """``frames`` (one weights frame each) on the own sessions of ``symbol``: the checks and the
    day loop of the bench engine, results from the later of ``first_day`` and the panel's first
    evaluation day, one registry row per frame on a real panel."""
    register = engine.check_run(panel, infos[0], True, infos)
    engine.check_options(cash, lag, "error")
    costs = engine.costs_for(panel, costs)
    if levels.isna().any():
        raise engine.MissingPrice(f"{symbol}: {int(levels.isna().sum())} own session(s) without "
                                  f"a level, first {levels[levels.isna()].index[0].date()}")
    prices = levels.to_frame(symbol)
    start, end = engine.eval_window(prices.index, max(pd.Timestamp(first_day), panel.eval_start),
                                    panel.eval_end)
    days, names, cols, held, contrib, logs = engine.simulate_cells(
        prices, rf.to_numpy(dtype=float), frames, costs, cash=cash, lag=lag, missing="error",
        delisting=None, start=start, end=end, ppy=panel.ppy)
    settings = {"lag": int(lag), "cash": cash, "missing": "error", "ppy": int(panel.ppy),
                "delisting": {}, **engine.cost_settings(costs), "kind": panel.kind,
                "execution": None, "eval_start": engine.day_text(days[0]),
                "eval_end": engine.day_text(days[-1]), "instrument": symbol,
                "calendar": "the instrument's own sessions"}
    results = []
    for k, info in enumerate(infos):
        daily = pd.DataFrame(engine.finish_columns({n: a[:, k] for n, a in cols.items()}),
                             index=days)
        results.append(engine.Result(
            daily=daily, held=pd.DataFrame(held[:, k], index=days, columns=names),
            contributions=pd.Series(contrib[k], index=names),
            diagnostics=engine.diagnostics_of(settings, **logs[k]),
            info=info, dataset=panel.dataset, ppy=panel.ppy))
    if register:
        for k, result in enumerate(results):
            engine.register_run(result.info, panel.dataset, days,
                                result.daily["excess"].to_numpy(), panel.ppy,
                                (notes or [""] * len(results))[k])
    return results


def financing_path(daily: pd.DataFrame, base: float, scenario: float, ppy: int) -> pd.DataFrame:
    """The daily path at another financing spread, derived from the base path: the difference of
    the spreads is added back each day on the debit balance (exposure above 1 at the start of the
    day). First order: the weights are those of the base path."""
    debit = (daily["long"] - 1.0).clip(lower=0.0)
    out = daily.copy()
    out["pre"] = daily["pre"] + debit * (base - scenario) / ppy
    out["financing"] = daily["financing"] - debit * (base - scenario) / ppy
    out["net"] = (1.0 + out["pre"]) * (1.0 - daily["cost"]) - 1.0
    out["net_2x"] = (1.0 + out["pre"]) * (1.0 - 2.0 * daily["cost"]) - 1.0
    out["excess"], out["excess_2x"] = out["net"] - daily["rf"], out["net_2x"] - daily["rf"]
    return out


def slope(y: pd.Series, x: pd.Series) -> float:
    """OLS slope of y on x (with a constant); NaN where x does not vary."""
    a, b = x.to_numpy(dtype=float), y.to_numpy(dtype=float)
    if np.ptp(a) <= 1e-12 * max(1.0, float(np.abs(a).max())):
        return float("nan")
    return float(np.cov(b, a, ddof=1)[0, 1] / a.var(ddof=1))


def kinds_letters(kinds: list[str]) -> list[str]:
    """constant_k -> k, constant_b -> b."""
    return [kind[-1] for kind in kinds]


@dataclass
class Books:
    """Every row of one instrument in one window."""

    symbol: str
    cells: engine.GridResult
    index: engine.Result
    average: dict                 # scale -> Result
    constant_k: dict              # cell key -> Result
    constant_b: dict              # cell key -> Result ({} where it is not run)
    financing: dict               # cell key -> daily frame at the scenario spread ({}: not run)
    constants: dict               # cell key -> {"k", "b", "k_exact", "b_exact", "measured"}
    decided: pd.DataFrame         # every decision of the instrument: s12, s1, state
    levels: pd.Series
    rf: pd.Series
    base_spread: float
    errors: list = field(default_factory=list)

    @property
    def days(self) -> pd.DatetimeIndex:
        return self.index.daily.index

    def index_excess(self) -> pd.Series:
        """The index's own daily excess return on the evaluated days (no cost, no fill)."""
        return rule.excess_returns(self.levels, self.rf).reindex(self.days)


def measured_constants(cells: engine.GridResult, index_excess: pd.Series) -> dict:
    """k (mean start-of-day exposure) and b (slope on the index's excess return) of every cell
    in this window, exact and rounded as they are used."""
    out = {}
    for cell, result in zip(cells.cells, cells.results, strict=True):
        k = float(result.daily["long"].mean())
        b = slope(result.daily["excess"], index_excess)
        out[key_of(cell)] = {"k": round(k, DECIMALS), "b": round(b, DECIMALS), "k_exact": k,
                             "b_exact": b, "measured": True}
    return out


def run_instrument(panel, symbol: str, *, grid: dict, costs: engine.Costs, cash: str, lag: int,
                   team: str, purpose: str, other_purpose: str, constants: dict | None = None,
                   with_b: bool = True, with_financing: bool = True,
                   own_calendar: bool = False, exchange: str | None = None,
                   note: str = "") -> Books:
    """All rows of ``symbol`` through the engine; a real panel writes one registry row per row.

    ``constants``: frozen ``{cell key: {"k", "b"}}`` (the locked period); None: measured in this
    window after the cells have run (development, replication). ``own_calendar``: the panel is a
    union of calendars, the instrument's sessions are the dates on which it has a level.
    ``purpose``: of the cells; ``other_purpose``: of the comparison rows."""
    def info(row: str, params: dict, kind: str):
        if panel.kind == "synthetic":
            return None
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=HYPOTHESIS[row],
                              purpose=kind, params={"instrument": symbol, **params}, note=note)

    sessions = panel.prices[symbol].dropna().index if own_calendar else None
    levels, rf = rule.market(panel, symbol, sessions)
    decided = rule.decisions(levels, rf, exchange)
    if decided.empty:
        raise ValueError(f"{symbol}: no month end with {rule.LONG} returns")
    dates = decided.index
    after = levels.index[levels.index > dates[0]]
    if not len(after):
        raise ValueError(f"{symbol}: no session after the first decision")
    run = partial(simulate, panel, symbol, levels, rf, costs=costs, cash=cash, lag=lag,
                  first_day=after[0])
    whole = {"grid": dict(grid)}
    cells = validate.grid_cells(grid)
    scales = list(grid["scale"])

    frames = [rule.frame(rule.cell_targets(decided, **c), symbol) for c in cells]
    infos = [info("cells", c, purpose) for c in cells]
    frames.append(rule.frame(rule.index_targets(dates), symbol))
    infos.append(info("index", {"book": "index_1x", **whole}, other_purpose))
    for s in scales:
        frames.append(rule.frame(rule.average_targets(levels, dates, s), symbol))
        infos.append(info("average", {"book": "average_200", "scale": s, **whole}, other_purpose))
    got = run(frames, infos)
    n = len(cells)
    head = None if infos[0] is None else replace(
        infos[0], params={"instrument": symbol, **whole})
    grid_result = engine.collect(cells, got[:n], head)
    index = got[n]
    average = dict(zip(scales, got[n + 1:], strict=True))

    index_excess = rule.excess_returns(levels, rf).reindex(index.daily.index)
    found = measured_constants(grid_result, index_excess)
    if constants is None:
        used = found
    else:
        used = {k: {**found[k], "k": float(constants[k]["k"]), "b": float(constants[k]["b"]),
                    "measured": False} for k in found}

    kinds = ["constant_k", "constant_b"] if with_b else ["constant_k"]
    odd = [k for k, c in used.items() if not all(np.isfinite(c[x]) for x in kinds_letters(kinds))]
    if odd:
        raise ValueError(f"{symbol}: no finite constant for {odd}")
    frames, infos = [], []
    for kind in kinds:
        letter = kind[-1]
        for c in cells:
            value = used[key_of(c)][letter]
            frames.append(rule.frame(rule.constant_targets(dates, value), symbol))
            infos.append(info(kind, {**c, "book": kind, letter: value}, other_purpose))
    got = run(frames, infos)
    constant_k = {key_of(c): r for c, r in zip(cells, got[:n], strict=True)}
    constant_b = {key_of(c): r for c, r in zip(cells, got[n:], strict=True)} if with_b else {}

    base = engine.costs_for(panel, costs).financing_spread
    financing = {}
    if with_financing:
        for c, result in zip(cells, grid_result.results, strict=True):
            path = financing_path(result.daily, base, SCENARIO, panel.ppy)
            financing[key_of(c)] = path
            one = info("financing", {**c, "book": "financing_scenario",
                                     "financing_spread": SCENARIO, "derived": True},
                       other_purpose)
            if one is not None:
                engine.register_run(one, panel.dataset, path.index, path["excess"].to_numpy(),
                                    panel.ppy, "derived from the base path, not simulated")
    return Books(symbol=symbol, cells=grid_result, index=index, average=average,
                 constant_k=constant_k, constant_b=constant_b, financing=financing,
                 constants=used, decided=decided, levels=levels, rf=rf, base_spread=base)


def mean_path(paths) -> pd.DataFrame:
    """Equal sub-accounts: the mean of every daily column over the paths."""
    paths = [p.daily if hasattr(p, "daily") else p for p in paths]
    out = sum(paths) / len(paths)
    out["rf"] = paths[0]["rf"]
    return out


def save_paths(folder: Path, label: str, books: Books) -> None:
    """Every daily path of one instrument as one parquet file (outside git)."""
    folder.mkdir(parents=True, exist_ok=True)
    paths = {f"cell {key_of(c)}": r.daily
             for c, r in zip(books.cells.cells, books.cells.results, strict=True)}
    paths["average of the cells"] = books.cells.average.daily
    paths["index"] = books.index.daily
    paths |= {f"average_200 scale {s}": r.daily for s, r in books.average.items()}
    paths |= {f"constant_k {k}": r.daily for k, r in books.constant_k.items()}
    paths |= {f"constant_b {k}": r.daily for k, r in books.constant_b.items()}
    paths |= {f"financing {k}": d for k, d in books.financing.items()}
    name = books.symbol.replace("^", "").replace(".", "_")
    pd.concat(paths, axis=1).to_parquet(folder / f"{label}_{name}_daily.parquet")
    books.decided.to_parquet(folder / f"{label}_{name}_decisions.parquet")


# ------------------------------------------------------------------------------- statistics
def path_block(daily: pd.DataFrame, ppy: int) -> dict:
    """Excess Sharpe with its bootstrap interval, compound return, largest loss, exposure."""
    x = daily["excess"]
    boot = stats.bootstrap_sharpe(x, n_boot=N_BOOT, seed=SEED, ppy=ppy)
    fall = stats.drawdown(daily["net"])
    grown = readings.growth(daily["net"], ppy)
    return {
        "sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"], "block": boot["block"],
        "sharpe_double_cost": stats.sharpe(daily["excess_2x"], ppy)["sharpe"],
        "cagr": grown["cagr"], "cagr_double_cost": readings.growth(daily["net_2x"], ppy)["cagr"],
        "mean_excess_a_year": float(x.mean() * ppy),
        "volatility": float(x.std(ddof=1) * np.sqrt(ppy)),
        "variance_drag": grown["variance_drag"],
        "largest_loss": fall["depth"], "peak": fall["peak"], "trough": fall["trough"],
        "recovery": fall["recovery"], "share_under_water": fall["share_underwater"],
        "average_exposure": float(daily["long"].mean()),
        "financing_a_year": float(daily["financing"].mean() * ppy),
        "cost_a_year": float(daily["cost"].mean() * ppy),
        "turnover_a_year": float(daily["turnover"].mean() * ppy),
        "first": daily.index[0], "last": daily.index[-1], "n": len(daily),
    }


def versus(y: pd.DataFrame, x: pd.DataFrame, name: str, ppy: int) -> dict:
    """``y`` against ``x`` on the same days: paired Sharpe difference (bootstrap), alpha and beta
    of y on x (Newey-West)."""
    gap = stats.bootstrap_sharpe_diff(y["excess"], x["excess"], n_boot=N_BOOT, seed=SEED, ppy=ppy)
    fit = stats.newey_west_alpha(y["excess"], x["excess"].rename(name), ppy=ppy)
    return {"against": name, "sharpe_difference": gap["diff"], "lo": gap["lo"], "hi": gap["hi"],
            "share_of_draws_not_above": gap["p_le_zero"],
            "alpha_a_year": fit["alpha_ann"], "t_alpha": fit["t_alpha"], "p_alpha": fit["p_alpha"],
            "beta": fit["betas"][name], "r2": fit["r2"], "lags": fit["lags"]}


def against(y: pd.DataFrame, x: pd.DataFrame, name: str, ppy: int) -> dict:
    """The registered paired readings of the path ``y`` against the comparison ``x``."""
    return {"against": name,
            "exposure": {"rule": float(y["long"].mean()), "comparison": float(x["long"].mean())},
            "losses": readings.paired_losses(y["net"], x["net"]),
            "growth": readings.paired_growth(y["net"], x["net"], ppy, n_boot=N_BOOT, seed=SEED),
            "sharpe": versus(y, x, name, ppy)}


def cells_block(books: Books, ppy: int) -> list[dict]:
    first, last = books.days[0], books.days[-1]
    index_excess = books.index_excess()
    out = []
    for cell, result in zip(books.cells.cells, books.cells.results, strict=True):
        key, daily = key_of(cell), result.daily
        const = books.constant_k[key].daily
        row = {**cell, "sharpe": stats.sharpe(daily["excess"], ppy)["sharpe"],
               "sharpe_double_cost": stats.sharpe(daily["excess_2x"], ppy)["sharpe"],
               "cagr": readings.growth(daily["net"], ppy)["cagr"],
               "volatility": float(daily["excess"].std(ddof=1) * np.sqrt(ppy)),
               "largest_loss": stats.drawdown(daily["net"])["depth"],
               "average_exposure": float(daily["long"].mean()),
               "regression_beta": slope(daily["excess"], index_excess),
               "k_used": books.constants[key]["k"], "b_used": books.constants[key]["b"],
               "constants_measured_here": books.constants[key]["measured"],
               "state_changes_a_year": readings.state_changes_a_year(
                   rule.cell_targets(books.decided, **cell), first, last),
               "turnover_a_year": float(daily["turnover"].mean() * ppy),
               "cost_a_year": float(daily["cost"].mean() * ppy),
               "financing_a_year": float(daily["financing"].mean() * ppy),
               "share_of_days_above_1": float((daily["long"] > 1.0 + 1e-9).mean()),
               "constant_k": {"sharpe": stats.sharpe(const["excess"], ppy)["sharpe"],
                              "cagr": readings.growth(const["net"], ppy)["cagr"],
                              "average_exposure": float(const["long"].mean())},
               "losses_against_constant_k": readings.paired_losses(daily["net"], const["net"]),
               "growth_difference_to_constant_k":
                   readings.growth(daily["net"], ppy)["log_growth"]
                   - readings.growth(const["net"], ppy)["log_growth"]}
        if key in books.financing:
            alt = books.financing[key]
            row["financing_scenario"] = {
                "spread": SCENARIO, "sharpe": stats.sharpe(alt["excess"], ppy)["sharpe"],
                "cagr": readings.growth(alt["net"], ppy)["cagr"]}
        out.append(row)
    return out


def states_block(books: Books, ppy: int) -> dict:
    first, last = books.days[0], books.days[-1]
    in_force = readings.state_in_force(books.decided, books.levels.index)
    decided = books.decided.loc[first:last, "state"]
    return {
        "month_ends": len(decided),
        "share_of_month_ends": {s: float((decided == s).mean()) for s in rule.STATES},
        "daily_by_state_in_force": readings.by_state_daily(books.index_excess(), in_force, ppy),
        "next_month_by_state": readings.by_state_monthly(books.levels, books.rf, books.decided,
                                                         first, last),
    }


def year_block(paths: dict[str, pd.DataFrame], ppy: int) -> dict:
    """Net total return of each calendar year, per path."""
    tables = {name: stats.year_table(d["excess"], d["rf"], ppy=ppy) for name, d in paths.items()}
    years = sorted({y for t in tables.values() for y in t})
    return {y: {name: t[y]["return"] for name, t in tables.items() if y in t} for y in years}


def factor_block(daily: pd.DataFrame, factors: pd.DataFrame | None, ppy: int) -> dict:
    """Newey-West alpha against the pre-registered factors, on the days that have them."""
    if factors is None or factors.empty:
        return {"error": "no factor data"}
    x = factors.reindex(daily.index).dropna()
    fit = stats.newey_west_alpha(daily["excess"].loc[x.index], x, ppy=ppy)
    return {"alpha_a_year": fit["alpha_ann"], "t_alpha": fit["t_alpha"], "p_alpha": fit["p_alpha"],
            "betas": fit["betas"], "r2": fit["r2"], "n": fit["n_obs"],
            "days_without_factors": int(len(daily) - len(x)), "last_factor_day": x.index[-1]}


def attempt(out: dict, key: str, how) -> None:
    """A block that fails is recorded with its error; the others are still computed (a one-time
    read must not be lost to one statistic)."""
    try:
        out[key] = how()
    except Exception as exc:
        out[key] = {"error": f"{type(exc).__name__}: {exc}"}
        out["errors"].append(key)
        print(f"STATISTIC {key} FAILED:\n{traceback.format_exc()}", file=sys.stderr)


def statistics(books: Books, *, ppy: int, factors: pd.DataFrame | None = None,
               pre=None) -> dict:
    """All numbers of one instrument in one window. ``pre``: the pre-registration, where the
    tier inputs of the bench are wanted (the headline instrument in development)."""
    head, index = books.cells.average.daily, books.index.daily
    const_k = mean_path(books.constant_k.values())
    out: dict = {"instrument": books.symbol, "window": [head.index[0], head.index[-1]],
                 "n": len(head), "ppy": ppy,
                 "first_decision": books.decided.index[0],
                 "settings": books.cells.results[0].diagnostics["settings"], "errors": []}
    attempt(out, "headline_average", lambda: path_block(head, ppy))
    attempt(out, "headline_regression_beta", lambda: slope(head["excess"], books.index_excess()))
    attempt(out, "index", lambda: path_block(index, ppy))
    attempt(out, "cells", lambda: cells_block(books, ppy))
    attempt(out, "cell_spread", lambda: {
        "sharpe": [min(c["sharpe"] for c in out["cells"]), max(c["sharpe"] for c in out["cells"])],
        "share_positive": validate.plateau_share([c["sharpe"] for c in out["cells"]])})
    out["constants"] = books.constants
    attempt(out, "constant_k_average", lambda: path_block(const_k, ppy))
    attempt(out, "against_constant_k",
            lambda: against(head, const_k, "constant leverage at the same average exposure", ppy))
    if books.constant_b:
        const_b = mean_path(books.constant_b.values())
        attempt(out, "constant_b_average", lambda: path_block(const_b, ppy))
        attempt(out, "against_constant_b",
                lambda: against(head, const_b, "constant leverage at the regression beta", ppy))
    attempt(out, "against_index", lambda: against(head, index, "the index at 1 times", ppy))
    attempt(out, "average_200", lambda: {
        str(s): path_block(r.daily, ppy) for s, r in books.average.items()})
    attempt(out, "against_average_200", lambda: against(
        head, mean_path(books.average.values()), "the 200-day rule, mean of the scales", ppy))
    if books.financing:
        attempt(out, "financing_scenario_average", lambda: {
            "spread": SCENARIO, "base_spread": books.base_spread,
            **path_block(mean_path(books.financing.values()), ppy)})
    attempt(out, "states", lambda: states_block(books, ppy))
    attempt(out, "episodes", lambda: readings.vote(
        readings.episodes(index["net"]), head["net"], const_k["net"], books.symbol))
    attempt(out, "years", lambda: year_block(
        {"rule_average": head, "index": index, "constant_k_average": const_k}, ppy))
    attempt(out, "alpha_factors", lambda: factor_block(head, factors, ppy))
    attempt(out, "min_detectable_sharpe",
            lambda: stats.min_detectable_sharpe(head["excess"], ppy=ppy, seed=SEED))
    attempt(out, "diagnostics", lambda: {
        k: int(sum(r.diagnostics.get(k, 0) for r in books.cells.results))
        for k in ("n_missing_prices", "n_skipped_orders", "n_unfilled", "n_delistings")})
    if pre is not None:
        headline = validate.headline(pre, books.cells)
        attempt(out, "tier_inputs", lambda: asdict(tier.from_results(
            pre, headline, books.cells, benchmark=index["net"], prior_confirmed=None,
            tradable_declared=None,
            factors=None if factors is None else factors.reindex(headline.daily.index))))
        attempt(out, "confirmatory_p", lambda: confirm.confirmatory_p(
            pre, headline, benchmark=index["net"]))
    return out


# ------------------------------------------------------------------------------- falsifiers
def loss_reading_holds(stat: dict) -> bool:
    """Falsifier (a) for one series: the four-cell average has a smaller mean of the worst 5% of
    months AND a smaller largest drawdown than constant leverage at the same average exposure."""
    losses = stat["against_constant_k"]["losses"]
    return bool(losses["mean_worst_months"]["rule_lost_less"]
                and losses["largest_drawdown"]["rule_lost_less"])


def growth_below_zero(stat: dict) -> bool:
    """The growth falsifier for one series: the 95% interval lies wholly below zero."""
    return bool(stat["against_constant_k"]["growth"]["growth_difference"]["hi"] < 0)


def verdict(series: dict[str, dict], development: dict | None = None) -> dict:
    """The pre-registered falsifiers from the statistics of the replication series
    (``{series name: statistics}``) and, for the growth claim, of SPY in development."""
    needed = int(rule.CONFIG["series_needed"])
    decisive = rule.CONFIG["decisive_series"]
    holds = {name: loss_reading_holds(stat) for name, stat in series.items()}
    a = sum(holds.values()) >= needed and holds.get(decisive, False)
    voted = [e for stat in series.values() for e in stat["episodes"]]
    grouped = readings.clusters(voted)
    b = readings.sign_test(grouped)
    growth = {name: growth_below_zero(series[name]) for name in (decisive,) if name in series}
    if development is not None:
        growth["development"] = growth_below_zero(development)
    return {
        "series": len(series), "complete": len(series) == 10 and decisive in series,
        "loss_readings_hold": holds, "series_holding": sum(holds.values()),
        "series_needed": needed, "decisive_series": decisive, "a_loss_readings": bool(a),
        "b_sign_test": b,
        "clusters": [{"first": c["first"], "last": c["last"], "series": c["series"],
                      "wins": c["wins"], "losses": c["losses"], "rule_wins": c["rule_wins"]}
                     for c in grouped],
        "loss_claim": "falsified" if not a and not b["holds"]
        else "holds" if a and b["holds"] else "undecided",
        "growth_interval_below_zero": growth,
        "insurance_at_a_price_not_a_strategy": bool(any(growth.values())),
    }


def summary_lines(name: str, out: dict) -> str:
    """A short print of the headline figures of one instrument."""
    lines = [f"--- {name} {out['instrument']}: {out['window'][0].date()} to "
             f"{out['window'][1].date()}, {out['n']} days; failed blocks: {out['errors']}"]
    for key in ("headline_average", "index", "constant_k_average"):
        p = out.get(key, {"error": ""})
        if "error" not in p:
            lines.append(f"{key:20s} excess Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to "
                         f"{p['hi']:.3f}), compound {p['cagr']:.2%}, largest loss "
                         f"{p['largest_loss']:.1%}, exposure {p['average_exposure']:.2f}")
    d = out.get("against_constant_k", {"error": ""})
    if "error" not in d:
        g = d["growth"]["growth_difference"]
        lines.append(f"growth minus constant k: {g['difference']:.2%} ({g['lo']:.2%} to "
                     f"{g['hi']:.2%})")
    return "\n".join(lines)


# ------------------------------------------------------- made-up data (tests and --check runs)
def made_up_funds(first: str = "1993-02-01", last: str = "2006-12-29",
                  eval_start: str | None = None, late: int = 400, seed: int = 0):
    """``(panel, (headline, beside))`` with the shape of the fund panel: NYSE sessions, two funds
    (the second starts ``late`` sessions later), T-bill and the market factor."""
    from bench.panel import synthetic_panel

    days = data.nyse_sessions(first, last)
    rng = np.random.default_rng(seed)
    calm = np.sin(np.arange(len(days)) / 180.0) > -0.3          # calm and wild stretches
    market = rng.normal(0.0004, np.where(calm, 0.007, 0.018))
    own = rng.normal(0.0, 0.006, len(days))
    names = [f"SYN_{n}" for n in data.FUNDS]
    prices = pd.DataFrame({names[0]: 100 * np.cumprod(1 + market),
                           names[1]: 50 * np.cumprod(1 + 1.2 * market + own)}, index=days)
    prices.iloc[:late, 1] = np.nan
    factors = pd.DataFrame({"mkt_rf": market - 0.0001}, index=days)
    start = eval_start or days[rule.LONG + 25]
    panel = synthetic_panel(prices, pd.Series(0.0001, index=days), extra={"factors": factors},
                            eval_start=start)
    return panel, tuple(names)


def made_up_indices(first: str = "1970-01-05", last: str = "1984-12-31", seed: int = 1):
    """``(panel, names)`` with the shape of a set of several indices: weekdays, three series
    with holidays of their own (one closed on the first three weekdays of every January) and
    different first dates."""
    from bench.panel import synthetic_panel

    days = pd.bdate_range(first, last)
    rng = np.random.default_rng(seed)
    wild = np.cos(np.arange(len(days)) / 150.0) < -0.4
    world = rng.normal(0.0003, np.where(wild, 0.02, 0.007))
    names = ["SYN_A", "SYN_B", "SYN_C"]
    prices = pd.DataFrame({n: 100 * np.cumprod(1 + world + rng.normal(0, 0.005, len(days)))
                           for n in names}, index=days)
    january = pd.Series(days.month == 1, index=days)
    early = january & (january.groupby([days.year, days.month]).cumsum() <= 3)
    prices.loc[early.to_numpy(), "SYN_A"] = np.nan
    prices.loc[rng.random(len(days)) < 0.02, "SYN_B"] = np.nan
    prices.iloc[:300, 2] = np.nan
    prices = prices[prices.notna().any(axis=1)]
    panel = synthetic_panel(prices, pd.Series(0.0002, index=prices.index))
    return panel, tuple(names)
