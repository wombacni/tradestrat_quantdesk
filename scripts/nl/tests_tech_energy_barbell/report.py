"""Probes, runs, saved paths and statistics of tech_energy_barbell, shared by run_dev.py,
run_locked.py and run_replication.py so that every stage produces the same numbers.

Books (registry hypothesis id):
    cells            H1                 the pair, one cell per rebalance_month
    benchmark, shown C1_benchmark, C1_shown   bought on the first day and held
    equal_weight     C2_equal_weight    all funds, reset each January
    pairs            C3_pairs           every pair of the funds, reset each January
    never_reset      C4_never_reset     the pair, bought once
    part_a, part_b   C4_parts           each fund of the pair alone (for the Booth and Fama gain)
    past_pair        C5_past_pair       the pair chosen from past data
"""

from __future__ import annotations

import json
import subprocess
import sys
import traceback
from dataclasses import asdict, dataclass
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from bench import confirm, engine, probes, registry, stats, tier, validate
from scipy.stats import spearmanr

from quantdesk.validation import json_safe

from . import data, rule

CANDIDATE = "tech_energy_barbell"
ROOT = Path(__file__).resolve().parents[3]
N_BOOT = 5000
SEED = 0
FROZEN_CODE = ("scripts/nl/tests_tech_energy_barbell", "config/research/tech_energy_barbell.yaml",
               "scripts/nl/bench")
#: books whose weights are fixed numbers on calendar dates: no price can move them, so the
#: look-ahead probe cannot show that they "react" (its ``ok``); they must only ``pass``
CALENDAR_ONLY = ("cells", "benchmark", "shown", "equal_weight", "pairs", "never_reset")


@dataclass(frozen=True)
class Universe:
    """The names of one data set: the pair, the pool of the pairs, the benchmark."""

    pair: tuple[str, str]
    funds: tuple[str, ...]
    benchmark: str
    shown: str | None = None


FUNDS = Universe(rule.PAIR, rule.SECTORS, rule.BENCHMARK, rule.SHOWN)
FRENCH = Universe(tuple(data.FRENCH["pair"]), tuple(data.FRENCH["industries"]),
                  data.FRENCH["market"])
ALL_BOOKS = ("benchmark", "shown", "equal_weight", "never_reset", "part_a", "part_b", "past_pair")
FRENCH_BOOKS = ("benchmark", "never_reset", "part_a", "part_b")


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


# ---------------------------------------------------------------------------------- probes
def probe_signals(uni: Universe, grid: dict, books=ALL_BOOKS) -> list[tuple]:
    """``(book, signal, params)`` of everything that is run."""
    months = grid.get("rebalance_month", [rule.JANUARY])
    out = [("cells", partial(rule.signal, pair=uni.pair), {"rebalance_month": m}) for m in months]
    out += [("pairs", rule.pair_signal, {"pair": p}) for p in rule.all_pairs(uni.funds)]
    singles = {
        "benchmark": (partial(rule.hold, name=uni.benchmark), {}),
        "shown": (partial(rule.hold, name=uni.shown), {}),
        "equal_weight": (partial(rule.equal_weight, names=uni.funds), {}),
        "never_reset": (partial(rule.never_reset, pair=uni.pair), {}),
        "past_pair": (partial(rule.past_pair, names=uni.funds), {}),
    }
    out += [(name, *singles[name]) for name in books
            if name in singles and not (name == "shown" and uni.shown is None)]
    return out


def probe_all(panel, uni: Universe, grid: dict, books=ALL_BOOKS, cuts: int = 12) -> list[dict]:
    """The look-ahead probe on every book. Weights only, no performance."""
    out = []
    for name, signal, params in probe_signals(uni, grid, books):
        got = probes.lookahead(signal, panel, params, cuts=cuts, seed=SEED)
        calendar = name in CALENDAR_ONLY
        out.append({"book": name, "params": params, "passed": got.passed, "reacts": got.reacts,
                    "calendar_only": calendar,
                    "ok": bool(got.passed and (got.reacts or calendar)),
                    "message": got.message(), "warnings": got.warnings,
                    "errors": got.errors, "cuts": len(got.cuts)})
    return out


def probe_summary(rows: list[dict]) -> dict:
    return {"books": len(rows), "all_ok": all(r["ok"] for r in rows),
            "passed": sum(r["passed"] for r in rows),
            "react_to_prices": sorted({r["book"] for r in rows if r["reacts"]}),
            "calendar_only": sorted({r["book"] for r in rows if not r["reacts"]}),
            "warnings": sorted({w for r in rows for w in r["warnings"]}),
            "errors": sum(len(r["errors"]) for r in rows)}


# ------------------------------------------------------------------------------------ runs
def period_start_book(panel, uni: Universe) -> pd.DataFrame:
    """The pair at 50/50 at the first fill of the evaluation window and then left alone: decided
    on the last session before the window (locked period: the day the January cell is reset)."""
    before = panel.prices.index[panel.prices.index < panel.eval_start]
    if not len(before):
        raise ValueError("no session before the evaluation window")
    return pd.DataFrame(rule.halves(uni.pair), index=before[-1:])


def run_books(panel, uni: Universe, *, grid: dict, costs: engine.Costs, cash: str, lag: int,
              team: str, purpose: str, other_purpose: str, books=ALL_BOOKS,
              pairs: bool = True, period_book: bool = False, missing: str = "error",
              note: str = "", other_note: str = "", on_result=None) -> dict:
    """Every book through the engine; a real panel writes one registry row per run.

    ``grid``: the pre-registered grid of the set ({}: the January reset alone). ``purpose``: of
    the cells; ``other_purpose``: of the comparison rows. Books that hold under every cell of the
    grid carry the whole grid in their parameters. ``missing="hold"`` (the readers' runs): a
    missing price does not end the run; the position is carried and listed in the diagnostics."""
    def info(hypothesis: str, params: dict, kind: str, more: str = ""):
        if panel.kind == "synthetic":
            return None
        text = "; ".join(t for t in (note if hypothesis == "H1" else other_note, more) if t)
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                              purpose=kind, params=params, note=text)

    def done(name: str, result):
        out[name] = result
        if on_result is not None:
            on_result(name, result)

    out: dict = {}
    run = partial(engine.run_weights, panel, costs=costs, cash=cash, lag=lag, missing=missing)
    whole = {"grid": dict(grid)} if grid else {}
    january = {"rebalance_month": rule.JANUARY}
    cell_signal = partial(rule.signal, pair=uni.pair)
    if grid:
        done("cells", engine.run_grid(panel, cell_signal, grid, costs, cash=cash, lag=lag,
                                      missing=missing, info=info("H1", {}, purpose)))
    else:
        one = run(cell_signal(panel, rule.JANUARY), info=info("H1", january, purpose))
        done("cells", engine.collect([january], [one], one.info))
    if pairs:
        done("pairs", engine.run_grid(
            panel, rule.pair_signal,
            {"pair": rule.all_pairs(uni.funds), "rebalance_month": [rule.JANUARY]}, costs,
            cash=cash, lag=lag, missing=missing, info=info("C3_pairs", {}, other_purpose)))
    a, b = uni.pair
    late = "in T-bills before its first day: the Sharpe of this row includes those days"
    singles = {   # name: (hypothesis, parameters, weights, note)
        "benchmark": ("C1_benchmark", {"book": uni.benchmark, **whole},
                      lambda: rule.hold(panel, uni.benchmark), ""),
        "shown": ("C1_shown", {"book": uni.shown, **whole},
                  lambda: rule.hold(panel, uni.shown), late),
        "equal_weight": ("C2_equal_weight", {"book": "equal_weight", **january},
                         lambda: rule.equal_weight(panel, uni.funds), ""),
        "never_reset": ("C4_never_reset", {"book": "never_reset", **whole},
                        lambda: rule.never_reset(panel, uni.pair), ""),
        "part_a": ("C4_parts", {"book": a, **whole}, lambda: rule.hold(panel, a), ""),
        "part_b": ("C4_parts", {"book": b, **whole}, lambda: rule.hold(panel, b), ""),
        "past_pair": ("C5_past_pair",
                      {"book": "past_pair", **january, "lookback": rule.LOOKBACK,
                       "first_year": rule.FIRST_YEAR},
                      lambda: rule.past_pair(panel, uni.funds), late),
    }
    for name in books:
        if name == "shown" and uni.shown is None:
            continue
        hypothesis, params, weights, more = singles[name]
        frame = weights()
        result = run(frame, info=info(hypothesis, params, other_purpose, more))
        if name == "past_pair":
            result.diagnostics["chosen"] = rule.chosen_pairs(frame)
        done(name, result)
    if period_book:
        done("never_reset_period", run(
            period_start_book(panel, uni),
            info=info("C4_never_reset_period", {"book": "never_reset_period", **whole},
                      other_purpose)))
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
    if name != "pairs":
        pd.concat({k: r.held for k, r in paths.items()}, axis=1).to_parquet(
            folder / f"{label}_{name}_held.parquet")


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


def cells_block(grid, ppy: int) -> list[dict]:
    out = []
    for cell, result in zip(grid.cells, grid.results, strict=True):
        daily = result.daily
        trades = daily["turnover"] > 0
        out.append({**cell, "sharpe": stats.sharpe(daily["excess"], ppy)["sharpe"],
                    "sharpe_double_cost": stats.sharpe(daily["excess_2x"], ppy)["sharpe"],
                    "cagr": cagr(daily["net"], ppy),
                    "largest_loss": stats.drawdown(daily["net"])["depth"],
                    "fills": int(trades.sum()),
                    "turnover_a_year": float(daily["turnover"].mean() * ppy),
                    "cost_a_year": float(daily["cost"].mean() * ppy)})
    return out


def january_cell(grid):
    """The result of the cell ``rebalance_month: 1`` (the only cell where there is no grid)."""
    for cell, result in zip(grid.cells, grid.results, strict=True):
        if cell.get("rebalance_month") == rule.JANUARY:
            return result
    raise ValueError("the grid has no January cell")


def pairs_block(grid, uni: Universe, ppy: int) -> dict:
    """Sharpe and compound return of every pair, and the rank of the pair (1 = highest)."""
    table = {c["pair"]: {"sharpe": stats.sharpe(r.daily["excess"], ppy)["sharpe"],
                         "cagr": cagr(r.daily["net"], ppy)}
             for c, r in zip(grid.cells, grid.results, strict=True)}
    frame = pd.DataFrame(table).T
    ranks = frame.rank(ascending=False, method="min").astype(int)
    name = rule.pair_name(uni.pair, uni.funds)
    return {"pairs": len(frame), "pair": name,
            "rank_by_sharpe": int(ranks.loc[name, "sharpe"]),
            "rank_by_cagr": int(ranks.loc[name, "cagr"]),
            "sharpe": float(frame.loc[name, "sharpe"]), "cagr": float(frame.loc[name, "cagr"]),
            "median_sharpe": float(frame["sharpe"].median()),
            "median_cagr": float(frame["cagr"].median()),
            "best_by_sharpe": frame["sharpe"].idxmax(), "best_by_cagr": frame["cagr"].idxmax(),
            "table": table}


def rebalancing_block(reset: pd.DataFrame, never: pd.DataFrame, part_a: pd.DataFrame,
                      part_b: pd.DataFrame, held_last: dict, ppy: int) -> dict:
    """The gain from the yearly reset, all on the days from the pair's first holding day.

    ``gain_against_never_reset``: compound return of the January cell minus that of the pair
    bought once. ``diversification_return``: the January cell's compound return minus the mean of
    the two funds' compound returns (Booth and Fama's quantity, before costs), and its
    approximation: half of (mean variance of the two funds minus the variance of the mix)."""
    days = invested(never).index
    reset, never, part_a, part_b = (d.loc[days] for d in (reset, never, part_a, part_b))
    var_a, var_b = (float(d["gross"].var(ddof=1) * ppy) for d in (part_a, part_b))
    var_mix = float(reset["gross"].var(ddof=1) * ppy)
    parts = [cagr(part_a["gross"], ppy), cagr(part_b["gross"], ppy)]
    return {
        "first": days[0], "last": days[-1],
        "cagr_reset_each_january": cagr(reset["net"], ppy),
        "cagr_never_reset": cagr(never["net"], ppy),
        "gain_against_never_reset": cagr(reset["net"], ppy) - cagr(never["net"], ppy),
        "gain_against_never_reset_before_costs":
            cagr(reset["gross"], ppy) - cagr(never["gross"], ppy),
        "sharpe_reset_each_january": stats.sharpe(reset["excess"], ppy)["sharpe"],
        "sharpe_never_reset": stats.sharpe(never["excess"], ppy)["sharpe"],
        "largest_loss_never_reset": stats.drawdown(never["net"])["depth"],
        "never_reset_last_weights": held_last,
        "cagr_parts_before_costs": parts,
        "diversification_return": cagr(reset["gross"], ppy) - float(np.mean(parts)),
        "booth_fama_approximation": 0.5 * ((var_a + var_b) / 2.0 - var_mix),
        "volatility_parts": [float(np.sqrt(var_a)), float(np.sqrt(var_b))],
        "volatility_mix": float(np.sqrt(var_mix)),
        "correlation_parts": float(np.corrcoef(part_a["gross"], part_b["gross"])[0, 1]),
    }


def diagnostics_block(books: dict) -> dict:
    """Missing prices, skipped and unfilled orders: summed over the cells, and per other book
    where there are any. An unfilled order is a row decided on the last day of the data."""
    keys = ("n_missing_prices", "n_skipped_orders", "n_unfilled", "n_delistings")

    def counts(results) -> dict:
        return {k: int(sum(r.diagnostics.get(k, 0) for r in results)) for k in keys}

    out = {"cells": counts(books["cells"].results), "other_books": {}}
    for name, book in books.items():
        found = counts(book.results if isinstance(book, engine.GridResult) else [book])
        if name != "cells" and any(found.values()):
            out["other_books"][name] = {k: v for k, v in found.items() if v}
    return out


def year_block(paths: dict[str, pd.DataFrame], ppy: int) -> dict:
    """Net total return of each calendar year, per path."""
    tables = {name: stats.year_table(d["excess"], d["rf"], ppy=ppy) for name, d in paths.items()}
    years = sorted({y for t in tables.values() for y in t})
    return {y: {name: t[y]["return"] for name, t in tables.items() if y in t} for y in years}


def late_block(daily: pd.DataFrame, others: dict[str, pd.DataFrame], ppy: int) -> dict:
    """A book that starts later than the window, and the other paths on its own days."""
    own = invested(daily)
    out = path_block(own, ppy)
    out["same_days"] = {name: {"sharpe": stats.sharpe(d.loc[own.index, "excess"], ppy)["sharpe"],
                               "cagr": cagr(d.loc[own.index, "net"], ppy)}
                        for name, d in others.items()}
    return out


def rank_carry(first: dict, second: dict, funds, draws: int = 5000) -> dict:
    """Spearman correlation of the pairs' Sharpe ratios (and compound returns) between two
    periods. The pairs share funds, so the usual p-value is too small: ``p_fund_labels`` is the
    share of random relabellings of the funds in the second period whose correlation is at least
    as large."""
    names = sorted(first)
    if names != sorted(second):
        raise ValueError("the two periods hold different pairs")
    rng = np.random.default_rng(SEED)
    out = {"pairs": len(names)}
    for key in ("sharpe", "cagr"):
        x = np.array([first[n][key] for n in names])
        rho = float(spearmanr(x, [second[n][key] for n in names])[0])
        shuffled = []
        for _ in range(draws):
            new = dict(zip(funds, rng.permutation(funds), strict=True))
            y = [second[rule.pair_name([new[f] for f in n.split("+")], funds)][key]
                 for n in names]
            shuffled.append(spearmanr(x, y)[0])
        out[key] = {"spearman": rho, "above_zero": rho > 0,
                    "p_fund_labels": float(np.mean(np.array(shuffled) >= rho))}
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
               pre=None) -> dict:
    """All numbers of one evaluation window. ``pre``: the pre-registration, where the tier inputs
    of the bench are wanted (development; the grid must be the pre-registered one)."""
    grid = books["cells"]
    average, january = grid.average.daily, january_cell(grid).daily
    bench = books["benchmark"].daily
    out: dict = {"window": [average.index[0], average.index[-1]], "n": len(average), "ppy": ppy,
                 "settings": grid.results[0].diagnostics["settings"], "errors": []}
    attempt(out, "headline_grid_average", lambda: path_block(average, ppy))
    attempt(out, "january_cell", lambda: path_block(january, ppy))
    attempt(out, "benchmark", lambda: {"name": uni.benchmark, **path_block(bench, ppy)})
    attempt(out, "average_against_benchmark", lambda: versus(average, bench, uni.benchmark, ppy))
    attempt(out, "january_against_benchmark", lambda: versus(january, bench, uni.benchmark, ppy))
    attempt(out, "falsifier_sharpe_not_above_benchmark",
         lambda: not out["average_against_benchmark"]["sharpe_difference"] > 0)
    attempt(out, "alpha_factors", lambda: factor_block(average, factors, ppy))
    attempt(out, "cells", lambda: cells_block(grid, ppy))
    attempt(out, "cell_spread", lambda: {
        "sharpe": [min(c["sharpe"] for c in out["cells"]), max(c["sharpe"] for c in out["cells"])],
        "cagr": [min(c["cagr"] for c in out["cells"]), max(c["cagr"] for c in out["cells"])],
        "share_positive": validate.plateau_share([c["sharpe"] for c in out["cells"]])})
    if "pairs" in books:
        attempt(out, "pairs", lambda: pairs_block(books["pairs"], uni, ppy))
    for name in ("never_reset", "never_reset_period"):
        if name in books and "part_a" in books:
            attempt(out, f"rebalancing_{name}", lambda n=name: rebalancing_block(
                january, books[n].daily, books["part_a"].daily, books["part_b"].daily,
                {k: float(v) for k, v in books[n].held.iloc[-1].items() if v}, ppy))
    others = {"pair_average": average, "benchmark": bench}
    for name in ("equal_weight", "past_pair", "shown"):
        if name in books:
            attempt(out, name, lambda n=name: late_block(books[n].daily, others, ppy))
    if "past_pair" in books:
        out["past_pair_chosen"] = books["past_pair"].diagnostics.get("chosen")
    attempt(out, "years", lambda: year_block(
        {"pair_average": average, "january": january, "benchmark": bench}, ppy))
    attempt(out, "subperiods", lambda: {
        name: stats.subperiod_table(d["excess"], k=3, ppy=ppy)
        for name, d in (("pair_average", average), ("benchmark", bench))})
    attempt(out, "diagnostics", lambda: diagnostics_block(books))
    if pre is not None:
        head = validate.headline(pre, grid)
        attempt(out, "tier_inputs", lambda: asdict(tier.from_results(
            pre, head, grid, benchmark=bench["net"], prior_confirmed=None,
            tradable_declared=None,
            factors=None if factors is None else factors.reindex(head.daily.index))))
        attempt(out, "confirmatory_p", lambda: confirm.confirmatory_p(
            pre, head, benchmark=bench["net"]))
        attempt(out, "min_detectable_sharpe",
             lambda: stats.min_detectable_sharpe(average["excess"], ppy=ppy, seed=SEED))
    return out


def summary_lines(name: str, out: dict) -> str:
    """A short print of the headline figures."""
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, {out['n']} "
             f"periods; failed blocks: {out['errors']}"]
    for key in ("headline_grid_average", "january_cell", "benchmark"):
        p = out[key]
        if "error" not in p:
            lines.append(f"{key:22s} excess Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to "
                         f"{p['hi']:.3f}), compound {p['cagr']:.2%}, largest loss "
                         f"{p['largest_loss']:.1%}")
    d = out["average_against_benchmark"]
    if "error" not in d:
        lines.append(f"average minus benchmark: Sharpe {d['sharpe_difference']:.3f} "
                     f"({d['lo']:.3f} to {d['hi']:.3f}), alpha {d['alpha_a_year']:.2%} "
                     f"(t {d['t_alpha']:.2f})")
    p = out.get("pairs", {"error": "not run"})
    if "error" not in p:
        lines.append(f"{p['pair']}: rank {p['rank_by_sharpe']} of {p['pairs']} by Sharpe, "
                     f"{p['rank_by_cagr']} by compound return")
    return "\n".join(lines)


# ------------------------------------------------------- made-up data (tests and --check runs)
def _made_up_returns(index: pd.DatetimeIndex, names: list[str], scale: float,
                     seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    market = rng.normal(0.03 * scale**2, scale, (len(index), 1))
    own = rng.normal(0.0, scale, (len(index), len(names)))
    return pd.DataFrame(0.7 * market + 0.7 * own, index=index, columns=names)


def made_up_daily(first: str = "1999-01-04", last: str = "2012-12-31",
                  eval_start: str | None = None, seed: int = 0):
    """``(panel, universe)`` with the shape of the fund panel: NYSE sessions, eleven funds (the
    shown one starts later), T-bill and six factors."""
    from bench.panel import synthetic_panel

    days = data.nyse_sessions(first, last)
    names = [f"SYN_{n}" for n in data.FUNDS]
    prices = 100.0 * (1.0 + _made_up_returns(days, names, 0.012, seed)).cumprod()
    prices.iloc[:50, -1] = np.nan
    factors = _made_up_returns(days, list(data.FACTORS), 0.006, seed + 1)
    panel = synthetic_panel(prices, pd.Series(0.00008, index=days), extra={"factors": factors},
                            eval_start=eval_start)
    uni = Universe(tuple(f"SYN_{n}" for n in rule.PAIR), tuple(f"SYN_{n}" for n in rule.SECTORS),
                   f"SYN_{rule.BENCHMARK}", f"SYN_{rule.SHOWN}")
    return panel, uni


def made_up_monthly(first: str = "1950-07-31", months: int = 240, seed: int = 0):
    """``(panel, universe)`` with the shape of the French set: month ends, twelve industries and
    the market, one row before the first return."""
    from bench.panel import synthetic_panel

    index = pd.date_range(first, periods=months, freq="ME")
    names = [f"SYN_{n}" for n in (*data.FRENCH["industries"], data.FRENCH["market"])]
    prices = data.french_levels(_made_up_returns(index, names, 0.05, seed))
    rf = pd.Series(0.003, index=prices.index)
    rf.iloc[0] = 0.0
    panel = synthetic_panel(prices, rf, eval_start=index[0], ppy=12)
    uni = Universe(tuple(f"SYN_{n}" for n in data.FRENCH["pair"]),
                   tuple(f"SYN_{n}" for n in data.FRENCH["industries"]),
                   f"SYN_{data.FRENCH['market']}")
    return panel, uni
