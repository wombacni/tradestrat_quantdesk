"""Probes, runs, saved paths and statistics of ndx_gold_mix, shared by run_dev.py, run_locked.py
and run_replication.py so that every stage produces the same numbers.

Books (registry hypothesis id):
    cells            H1                 the plain mix (1.0), one cell per rebalance_month
    cells_13         H2_levered         the 1.3 version, the same twelve months
    benchmark        C1_benchmark       the index (QQQ), bought on the first day and held
    second, gold     C1_second, C1_gold SPY and GLD, held
    matched_1x, _13  C2_matched         the index at weight k and T-bills, reset each January
    never_reset      C3_never_reset     the plain mix, bought once
    sixty_forty      C4_sixty_forty     60% SPY, 40% TLT, reset each January
    thirds           C5_thirds          XLK, XLE, GLD in thirds, reset each January
    (references)     C6_reference       stored paths of other tests, read on the common dates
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

from quantdesk.validation import json_safe

from . import data, rule

CANDIDATE = "ndx_gold_mix"
ROOT = Path(__file__).resolve().parents[3]
N_BOOT = 5000
SEED = 0
FROZEN_CODE = ("scripts/nl/tests_ndx_gold_mix", "config/research/ndx_gold_mix.yaml",
               "scripts/nl/bench")
PLAIN, LEVERED = "1x", "13"          # labels of the two exposures in every table
EXPOSURE = {PLAIN: rule.PLAIN, LEVERED: rule.LEVERED}
PROBE_K = (0.7, 1.2)                 # made-up weights for the probe of comparison 2


@dataclass(frozen=True)
class Universe:
    """The names of one data set."""

    mix: tuple[str, str]                    # (index, gold)
    second: str | None = None
    sixty_forty: tuple[tuple[str, float], ...] | None = None
    thirds: tuple[str, ...] | None = None

    @property
    def benchmark(self) -> str:
        return self.mix[0]

    @property
    def gold(self) -> str:
        return self.mix[1]


FUNDS = Universe(rule.MIX, rule.SECOND, tuple(rule.SIXTY_FORTY.items()), rule.THIRDS)
LONG = Universe((data.INDEX, data.GOLD))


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
def probe_signals(uni: Universe, grid: dict, lag: int = 1) -> list[tuple]:
    """``(book, signal, params)`` of everything that is run."""
    months = grid.get("rebalance_month", [rule.JANUARY])
    out = []
    for label, exposure in EXPOSURE.items():
        name = "cells" if label == PLAIN else "cells_13"
        out += [(name, partial(rule.signal, exposure=exposure, pair=uni.mix, lag=lag),
                 {"rebalance_month": m}) for m in months]
    out += [("benchmark", partial(rule.hold, name=uni.benchmark), {}),
            ("gold", partial(rule.hold, name=uni.gold), {}),
            ("never_reset", partial(rule.never_reset, pair=uni.mix), {})]
    out += [("matched", partial(_matched, name=uni.benchmark, lag=lag), {"k": k})
            for k in PROBE_K]
    if uni.second:
        out.append(("second", partial(rule.hold, name=uni.second), {}))
    if uni.sixty_forty:
        out.append(("sixty_forty", partial(rule.fixed, weights=dict(uni.sixty_forty), lag=lag),
                    {}))
    if uni.thirds:
        out.append(("thirds", partial(rule.fixed, weights=rule.thirds(uni.thirds), lag=lag), {}))
    return out


def _matched(panel, k: float, name: str, lag: int = 1) -> pd.DataFrame:
    return rule.fixed(panel, {name: k}, lag=lag)


def probe_all(panel, uni: Universe, grid: dict, lag: int = 1, cuts: int = 12) -> list[dict]:
    """The look-ahead probe on every book. Weights only, no performance. Every book of this test
    is fixed numbers on calendar dates: no price can move its weights, so the probe cannot show
    that they "react"; a book is ok when no past row changes and it is calendar-only."""
    out = []
    for name, signal, params in probe_signals(uni, grid, lag):
        got = probes.lookahead(signal, panel, params, cuts=cuts, seed=SEED)
        out.append({"book": name, "params": params, "passed": got.passed, "reacts": got.reacts,
                    "calendar_only": not got.reacts, "ok": bool(got.passed),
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
def run_books(panel, uni: Universe, *, grid: dict, costs: engine.Costs, cash: str, lag: int,
              team: str, purpose: str, other_purpose: str, k: dict | None = None,
              period_book: bool = False, other_note: str = "", on_result=None) -> dict:
    """Every book through the engine; a real panel writes one registry row per run.

    ``purpose``: of the twelve plain cells; ``other_purpose``: of the 1.3 family and of the
    comparison rows. ``k``: {"1x": weight, "13": weight} of comparison 2, frozen elsewhere;
    None: computed here from the two headline paths and the index of this panel (in sample).
    The weights used are returned under ``"k"``."""
    def info(hypothesis: str, params: dict, kind: str):
        if panel.kind == "synthetic":
            return None
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                              purpose=kind, params=params,
                              note="" if hypothesis == "H1" else other_note)

    def done(name: str, result):
        out[name] = result
        if on_result is not None:
            on_result(name, result)

    out: dict = {}
    run = partial(engine.run_weights, panel, costs=costs, cash=cash, lag=lag)
    whole, january = {"grid": dict(grid)}, {"rebalance_month": rule.JANUARY}
    for label, name, hypothesis, kind in ((PLAIN, "cells", "H1", purpose),
                                          (LEVERED, "cells_13", "H2_levered", other_purpose)):
        cell = partial(rule.signal, exposure=EXPOSURE[label], pair=uni.mix, lag=lag)
        params = {} if label == PLAIN else {"exposure": EXPOSURE[label]}
        done(name, engine.run_grid(panel, cell, grid, costs, cash=cash, lag=lag,
                                   info=info(hypothesis, params, kind)))
    singles = [("benchmark", "C1_benchmark", {"book": uni.benchmark, **whole},
                lambda: rule.hold(panel, uni.benchmark)),
               ("gold", "C1_gold", {"book": uni.gold, **whole},
                lambda: rule.hold(panel, uni.gold)),
               ("never_reset", "C3_never_reset", {"book": "never_reset", **whole},
                lambda: rule.never_reset(panel, uni.mix))]
    if uni.second:
        singles.append(("second", "C1_second", {"book": uni.second, **whole},
                        lambda: rule.hold(panel, uni.second)))
    if uni.sixty_forty:
        singles.append(("sixty_forty", "C4_sixty_forty", {"book": "sixty_forty", **january},
                        lambda: rule.fixed(panel, dict(uni.sixty_forty), lag=lag)))
    if uni.thirds:
        singles.append(("thirds", "C5_thirds", {"book": "thirds", **january},
                        lambda: rule.fixed(panel, rule.thirds(uni.thirds), lag=lag)))
    if period_book:
        singles.append(("never_reset_period", "C3_never_reset_period",
                        {"book": "never_reset_period", **whole},
                        lambda: rule.period_start(panel, rule.targets(uni.mix))))
    for name, hypothesis, params, weights in singles:
        done(name, run(weights(), info=info(hypothesis, params, other_purpose)))
    index = out["benchmark"].daily["net"]
    used = {}
    for label, name in ((PLAIN, "cells"), (LEVERED, "cells_13")):
        mix = held_days(out[name].average.daily)
        used[label] = float(k[label]) if k else rule.matched_weight(mix["net"],
                                                                    index.loc[mix.index])
        done(f"matched_{label}", run(
            _matched(panel, used[label], uni.benchmark, lag),
            info=info("C2_matched", {"book": "index_and_bills", "exposure": EXPOSURE[label],
                                     "k": used[label], **january}, other_purpose)))
    out["k"] = {**used, "source": "given (frozen)" if k else "this panel, in sample"}
    return out


def save_paths(folder: Path, label: str, name: str, result) -> None:
    """Daily columns and held weights of one book as parquet; a grid: every cell."""
    folder.mkdir(parents=True, exist_ok=True)
    if isinstance(result, engine.GridResult):
        paths = {engine.combo_key(c): r for c, r in zip(result.cells, result.results, strict=True)}
        paths["average"] = result.average
    else:
        paths = {name: result}
    pd.concat({key: r.daily for key, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_{name}_daily.parquet")
    pd.concat({key: r.held for key, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_{name}_held.parquet")


# ------------------------------------------------------------------------------- statistics
def cagr(returns: pd.Series, ppy: int) -> float:
    """Compound return a year of a path of simple returns."""
    return float(np.prod(1.0 + returns.to_numpy()) ** (ppy / len(returns)) - 1.0)


def held_days(daily: pd.DataFrame) -> pd.DataFrame:
    """``daily`` from the first period in which a position is held."""
    held = (daily["exposure"] > 0).to_numpy()
    if not held.any():
        raise ValueError("the book never holds a position")
    return daily.iloc[int(np.argmax(held)):]


def path_block(daily: pd.DataFrame, ppy: int, boot: bool = True) -> dict:
    """Excess Sharpe (with its bootstrap interval), compound returns, largest loss."""
    x = daily["excess"]
    fall = stats.drawdown(daily["net"])
    out = {"sharpe": stats.sharpe(x, ppy)["sharpe"]}
    if boot:
        got = stats.bootstrap_sharpe(x, n_boot=N_BOOT, seed=SEED, ppy=ppy)
        out |= {"lo": got["lo"], "hi": got["hi"], "block": got["block"]}
    return out | {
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
    the compound returns, Newey-West t of the mean return difference, alpha of y on x, and the
    two largest losses."""
    if not y.index.equals(x.index):
        raise ValueError("the two paths cover different days")
    gap = stats.bootstrap_sharpe_diff(y["excess"], x["excess"], n_boot=N_BOOT, seed=SEED, ppy=ppy)
    spread = y["net"] - x["net"]
    mean = stats.mean_t(spread, ppy=ppy)
    fit = stats.newey_west_alpha(y["excess"], x["excess"].rename(name), ppy=ppy)
    loss_y, loss_x = (stats.drawdown(d["net"])["depth"] for d in (y, x))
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
        "largest_loss": loss_y, "largest_loss_other": loss_x,
        "largest_loss_difference": loss_y - loss_x,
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


def cells_block(grid, days: pd.DatetimeIndex, ppy: int) -> list[dict]:
    out = []
    for cell, result in zip(grid.cells, grid.results, strict=True):
        daily = result.daily.loc[days]
        out.append({**cell, "sharpe": stats.sharpe(daily["excess"], ppy)["sharpe"],
                    "sharpe_double_cost": stats.sharpe(daily["excess_2x"], ppy)["sharpe"],
                    "cagr": cagr(daily["net"], ppy),
                    "largest_loss": stats.drawdown(daily["net"])["depth"],
                    "fills": int((daily["turnover"] > 0).sum()),
                    "turnover_a_year": float(daily["turnover"].mean() * ppy),
                    "cost_a_year": float(daily["cost"].mean() * ppy),
                    "financing_a_year": float(daily["financing"].mean() * ppy),
                    "highest_exposure": float(daily["exposure"].max()),
                    "lowest_exposure": float(daily["exposure"].min())})
    return out


def spread_block(cells: list[dict]) -> dict:
    def ends(key):
        return [min(c[key] for c in cells), max(c[key] for c in cells)]
    return {"sharpe": ends("sharpe"), "cagr": ends("cagr"), "largest_loss": ends("largest_loss"),
            "highest_exposure": max(c["highest_exposure"] for c in cells),
            "share_positive": validate.plateau_share([c["sharpe"] for c in cells])}


def january_cell(grid):
    """The result of the cell ``rebalance_month: 1``."""
    for cell, result in zip(grid.cells, grid.results, strict=True):
        if cell.get("rebalance_month") == rule.JANUARY:
            return result
    raise ValueError("the grid has no January cell")


def stress_block(bench: pd.DataFrame, paths: dict[str, pd.DataFrame]) -> dict:
    """The net return of every path over the dates of the index's largest drawdown (after its
    peak to its trough)."""
    fall = stats.drawdown(bench["net"])
    if fall["trough"] is None:
        return {"error": "the index never falls below its start"}
    days = bench.index[bench.index <= fall["trough"]]
    if fall["peak"] is not None:
        days = days[days > fall["peak"]]
    return {"peak": fall["peak"], "trough": fall["trough"], "periods": len(days),
            "return": {name: float(np.prod(1.0 + d.loc[days, "net"].to_numpy()) - 1.0)
                       for name, d in paths.items()}}


def monthly(returns: pd.Series, ppy: int) -> pd.Series:
    """Returns by calendar month (daily data: compounded), indexed by month."""
    if ppy == 12:
        return pd.Series(returns.to_numpy(), index=returns.index.to_period("M"))
    return (1.0 + returns).groupby(returns.index.to_period("M")).prod() - 1.0


def five_year_windows(months: pd.PeriodIndex) -> np.ndarray:
    """Block number of each month: five calendar years each, counted from the first calendar
    year that starts in January; earlier months join the first block."""
    first_full = months[0].year + (0 if months[0].month == 1 else 1)
    return np.maximum(months.year.to_numpy() - first_full, 0) // 5


def correlation_block(part_a: pd.DataFrame, part_b: pd.DataFrame, ppy: int) -> dict:
    """Correlation of the two parts' monthly returns, whole window and by five-year window."""
    a, b = monthly(part_a["gross"], ppy), monthly(part_b["gross"], ppy)
    block = five_year_windows(a.index)
    out = {"whole": float(np.corrcoef(a, b)[0, 1]), "months": len(a), "windows": {}}
    for number in np.unique(block):
        inside = block == number
        years = a.index[inside].year
        out["windows"][f"{years.min()}-{years.max()}"] = {
            "correlation": float(np.corrcoef(a[inside], b[inside])[0, 1]),
            "months": int(inside.sum())}
    return out


def rebalancing_block(january: pd.DataFrame, average: pd.DataFrame, never: pd.DataFrame,
                      part_a: pd.DataFrame, part_b: pd.DataFrame, held_last: dict,
                      ppy: int) -> dict:
    """The gain from the yearly reset, all on the days from the never-reset book's first holding.

    ``gain_*_against_never_reset``: compound return after costs of the January cell, and of the
    average of the twelve cells, minus that of the mix bought once (the average is the
    pre-registered falsifier in the long set). ``diversification_return``: the January cell's
    compound return minus the mean of the two parts' compound returns, before costs (Booth and
    Fama's quantity; it cannot be negative over whole reset years, so it is a size, not a test),
    with its approximation: half of (mean variance of the parts minus variance of the mix)."""
    days = held_days(never).index
    january, average, never, part_a, part_b = (
        d.loc[days] for d in (january, average, never, part_a, part_b))
    var_a, var_b = (float(d["gross"].var(ddof=1) * ppy) for d in (part_a, part_b))
    var_mix = float(january["gross"].var(ddof=1) * ppy)
    parts = [cagr(part_a["gross"], ppy), cagr(part_b["gross"], ppy)]
    return {
        "first": days[0], "last": days[-1],
        "cagr_reset_each_january": cagr(january["net"], ppy),
        "cagr_average_of_cells": cagr(average["net"], ppy),
        "cagr_never_reset": cagr(never["net"], ppy),
        "gain_january_against_never_reset": cagr(january["net"], ppy) - cagr(never["net"], ppy),
        "gain_average_against_never_reset": cagr(average["net"], ppy) - cagr(never["net"], ppy),
        "sharpe_never_reset": stats.sharpe(never["excess"], ppy)["sharpe"],
        "largest_loss_never_reset": stats.drawdown(never["net"])["depth"],
        "never_reset_last_weights": held_last,
        "cagr_parts_before_costs": parts,
        "diversification_return": cagr(january["gross"], ppy) - float(np.mean(parts)),
        "booth_fama_approximation": 0.5 * ((var_a + var_b) / 2.0 - var_mix),
        "volatility_parts": [float(np.sqrt(var_a)), float(np.sqrt(var_b))],
        "volatility_mix": float(np.sqrt(var_mix)),
        "correlation_parts": float(np.corrcoef(part_a["gross"], part_b["gross"])[0, 1]),
    }


def year_block(paths: dict[str, pd.DataFrame], ppy: int) -> dict:
    """Net total return of each calendar year, per path."""
    tables = {name: stats.year_table(d["excess"], d["rf"], ppy=ppy) for name, d in paths.items()}
    years = sorted({y for t in tables.values() for y in t})
    return {y: {name: t[y]["return"] for name, t in tables.items() if y in t} for y in years}


def sub_period_block(paths: dict[str, pd.DataFrame], periods, ppy: int) -> dict:
    """Sharpe, compound return and largest loss of every path inside each of ``periods``."""
    out = {}
    for first, last in periods:
        rows = {}
        for name, daily in paths.items():
            part = daily.loc[pd.Timestamp(first):pd.Timestamp(last)]
            if len(part) < 12:
                rows[name] = {"error": f"{len(part)} periods"}
                continue
            rows[name] = {"sharpe": stats.sharpe(part["excess"], ppy)["sharpe"],
                          "cagr": cagr(part["net"], ppy),
                          "largest_loss": stats.drawdown(part["net"])["depth"], "n": len(part)}
        out[f"{pd.Timestamp(first).date()} to {pd.Timestamp(last).date()}"] = rows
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
    """All numbers of one evaluation window, on the periods from the first one in which the mix
    is held. ``pre``: the pre-registration, where the tier inputs of the bench are wanted
    (development; they are computed on the whole window and on the plain grid)."""
    grids = {PLAIN: books["cells"], LEVERED: books["cells_13"]}
    days = held_days(grids[PLAIN].average.daily).index

    def cut(result):
        return result.daily.loc[days]

    average = {label: cut(g.average) for label, g in grids.items()}
    january = {label: cut(january_cell(g)) for label, g in grids.items()}
    bench, gold = cut(books["benchmark"]), cut(books["gold"])
    others = {name: cut(books[name]) for name in ("second", "sixty_forty", "thirds",
                                                  f"matched_{PLAIN}", f"matched_{LEVERED}")
              if name in books}
    out: dict = {"window": [days[0], days[-1]], "n": len(days), "ppy": ppy,
                 "settings": grids[PLAIN].results[0].diagnostics["settings"],
                 "k": books.get("k"), "errors": []}
    for label in grids:
        attempt(out, f"headline_{label}", lambda la=label: path_block(average[la], ppy))
        attempt(out, f"january_{label}", lambda la=label: path_block(january[la], ppy))
    attempt(out, "benchmark", lambda: {"name": uni.benchmark, **path_block(bench, ppy)})
    attempt(out, "gold", lambda: {"name": uni.gold, **path_block(gold, ppy)})
    for name, daily in others.items():
        attempt(out, name, lambda d=daily: path_block(d, ppy))
    rivals = {"benchmark": (bench, uni.benchmark)}
    rivals |= {name: (d, name) for name, d in others.items() if not name.startswith("matched")}
    for label in grids:
        own = dict(rivals)
        if f"matched_{label}" in others:
            own["matched"] = (others[f"matched_{label}"], "index and T-bills")
        for name, (daily, said) in own.items():
            attempt(out, f"{label}_against_{name}",
                    lambda la=label, d=daily, s=said: versus(average[la], d, s, ppy))
        attempt(out, f"alpha_factors_{label}",
                lambda la=label: factor_block(average[la], factors, ppy))
        attempt(out, f"cells_{label}", lambda la=label: cells_block(grids[la], days, ppy))
        attempt(out, f"cell_spread_{label}", lambda la=label: spread_block(out[f"cells_{la}"]))
    paths = {"mix_1x": average[PLAIN], "mix_13": average[LEVERED], "january_1x": january[PLAIN],
             "benchmark": bench, "gold": gold, **others}
    attempt(out, "index_largest_drawdown", lambda: stress_block(bench, paths))
    attempt(out, "correlation_of_the_parts", lambda: correlation_block(bench, gold, ppy))
    for name in ("never_reset", "never_reset_period"):
        if name in books:
            attempt(out, f"rebalancing_{name}", lambda n=name: rebalancing_block(
                january[PLAIN], average[PLAIN], books[n].daily.loc[days], bench, gold,
                {key: float(v) for key, v in books[n].held.iloc[-1].items() if v}, ppy))
    attempt(out, "falsifiers", lambda: {
        "sharpe_difference_1x_to_index": out[f"{PLAIN}_against_benchmark"]["sharpe_difference"],
        "sharpe_1x_not_above_index":
            not out[f"{PLAIN}_against_benchmark"]["sharpe_difference"] > 0,
        "largest_loss_13": out[f"headline_{LEVERED}"]["largest_loss"],
        "largest_loss_index": out["benchmark"]["largest_loss"],
        "loss_13_larger_than_index":
            bool(out[f"headline_{LEVERED}"]["largest_loss"] < out["benchmark"]["largest_loss"]),
        "gain_average_against_never_reset":
            out["rebalancing_never_reset"]["gain_average_against_never_reset"],
        "reset_not_above_never_reset":
            not out["rebalancing_never_reset"]["gain_average_against_never_reset"] > 0})
    attempt(out, "years", lambda: year_block(paths, ppy))
    attempt(out, "diagnostics", lambda: {
        key: int(sum(r.diagnostics.get(key, 0) for g in grids.values() for r in g.results))
        for key in ("n_missing_prices", "n_skipped_orders", "n_unfilled", "n_delistings")})
    if pre is not None:
        grid = grids[PLAIN]
        head = validate.headline(pre, grid)
        total = books["benchmark"].daily["net"]
        attempt(out, "tier_inputs", lambda: asdict(tier.from_results(
            pre, head, grid, benchmark=total, prior_confirmed=None, tradable_declared=None,
            factors=None if factors is None else factors.reindex(head.daily.index))))
        attempt(out, "confirmatory_p", lambda: confirm.confirmatory_p(pre, head, benchmark=total))
        attempt(out, "min_detectable_sharpe",
                lambda: stats.min_detectable_sharpe(average[PLAIN]["excess"], ppy=ppy, seed=SEED))
    return out


# ----------------------------------------------------------- comparison 6: stored paths
def stored_path(folder: Path, stage: str, spec: dict) -> pd.DataFrame:
    """The daily columns of another test's stored headline path."""
    table = pd.read_parquet(folder / spec["file"].format(stage=stage))
    if spec["layout"] == "wide":
        return table[spec["path"]]
    one = table[(table["book"] == spec["book"]) & (table["cell"] == spec["cell"])]
    return one.assign(date=pd.to_datetime(one["date"])).set_index("date").sort_index()


def reference_block(stage: str, mix: pd.DataFrame, ppy: int, *, store: Path | None = None,
                    team: str = "", purpose: str = "robustness", register: bool = True) -> dict:
    """The stored headline paths of ``tech_energy_barbell`` and ``rb_core`` for ``stage`` ("dev"
    or "locked") on the dates they share with the plain mix. Read, not rerun. A path that is not
    there is reported as missing and left for the reader. Each read gets a registry row."""
    out = {}
    for name, spec in rule.CONFIG["references"].items():
        folder = (store or data.store_dir()) / "nl_results" / name
        try:
            other = stored_path(folder, stage, spec)
            days = mix.index.intersection(other.index)
            if len(days) < 250:
                raise ValueError(f"only {len(days)} common days")
            there, here = other.loc[days], mix.loc[days]
            gap = stats.bootstrap_sharpe_diff(here["excess"], there["excess"], n_boot=N_BOOT,
                                              seed=SEED, ppy=ppy)
            row = {"first": days[0], "last": days[-1], "n": len(days),
                   "reference": path_block(there, ppy, boot=False),
                   "mix_1x_same_days": path_block(here, ppy, boot=False),
                   "sharpe_difference_mix_minus_reference": gap["diff"],
                   "lo": gap["lo"], "hi": gap["hi"],
                   "correlation": float(np.corrcoef(here["net"], there["net"])[0, 1])}
            if register:
                registry.record_run(
                    engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="C6_reference",
                                   purpose=purpose,
                                   params={"book": name, "path": "stored grid average",
                                           "rebalance_month": rule.JANUARY},
                                   note="stored path of another test, read on the common dates"),
                    f"data/store/nl_results/{name}", (days[0], days[-1]),
                    row["reference"]["sharpe"])
            out[name] = row
        except Exception as exc:
            out[name] = {"error": f"{type(exc).__name__}: {exc}",
                         "note": "not read: left for the reader"}
    return out


def summary_lines(name: str, out: dict) -> str:
    """A short print of the headline figures."""
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, {out['n']} "
             f"periods; failed blocks: {out['errors']}; k {out['k']}"]
    for key in (f"headline_{PLAIN}", f"headline_{LEVERED}", f"january_{PLAIN}", "benchmark",
                "gold", "second", "sixty_forty", "thirds", f"matched_{PLAIN}",
                f"matched_{LEVERED}"):
        p = out.get(key, {"error": "not run"})
        if "error" not in p:
            span = f" ({p['lo']:.3f} to {p['hi']:.3f})" if "lo" in p else ""
            lines.append(f"{key:14s} excess Sharpe {p['sharpe']:.3f}{span}, compound "
                         f"{p['cagr']:.2%}, volatility {p['volatility']:.1%}, largest loss "
                         f"{p['largest_loss']:.1%}")
    for key in (f"{PLAIN}_against_benchmark", f"{PLAIN}_against_second",
                f"{LEVERED}_against_benchmark", f"{LEVERED}_against_matched"):
        d = out.get(key, {"error": "not run"})
        if "error" not in d:
            lines.append(f"{key}: Sharpe {d['sharpe_difference']:+.3f} ({d['lo']:.3f} to "
                         f"{d['hi']:.3f}), compound {d['cagr_difference']:+.2%}, alpha "
                         f"{d['alpha_a_year']:.2%} (t {d['t_alpha']:.2f})")
    r = out.get("rebalancing_never_reset", {"error": "not run"})
    if "error" not in r:
        lines.append(f"reset gain: January {r['gain_january_against_never_reset']:+.2%}, average "
                     f"{r['gain_average_against_never_reset']:+.2%} a year against never reset; "
                     f"diversification return {r['diversification_return']:+.2%} "
                     f"(approximation {r['booth_fama_approximation']:+.2%})")
    return "\n".join(lines)


# ------------------------------------------------------- made-up data (tests and --check runs)
def _made_up_returns(index: pd.DatetimeIndex, names: list[str], scale: float,
                     seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    market = rng.normal(0.03 * scale**2, scale, (len(index), 1))
    own = rng.normal(0.0, scale, (len(index), len(names)))
    return pd.DataFrame(0.5 * market + 0.8 * own, index=index, columns=names)


def made_up_daily(first: str = "2004-11-18", last: str = "2014-12-31",
                  eval_start: str | None = None, seed: int = 0):
    """``(panel, universe)`` with the shape of the fund panel: NYSE sessions, six funds, T-bill
    and six factors."""
    from bench.panel import synthetic_panel

    days = data.nyse_sessions(first, last)
    names = [f"SYN_{n}" for n in data.FUNDS]
    prices = 100.0 * (1.0 + _made_up_returns(days, names, 0.012, seed)).cumprod()
    factors = _made_up_returns(days, list(data.FACTORS), 0.006, seed + 1)
    panel = synthetic_panel(prices, pd.Series(0.00008, index=days), extra={"factors": factors},
                            eval_start=eval_start)

    def syn(n):
        return f"SYN_{n}"
    uni = Universe(tuple(syn(n) for n in rule.MIX), syn(rule.SECOND),
                   tuple((syn(n), w) for n, w in rule.SIXTY_FORTY.items()),
                   tuple(syn(n) for n in rule.THIRDS))
    return panel, uni


def made_up_monthly(months: int = 240, seed: int = 0):
    """``(panel, universe)`` with the shape of the two long sets: month ends from the set's
    first, an index and gold."""
    from bench.panel import synthetic_panel

    index = pd.date_range(data.LONG_START, periods=months, freq="ME")
    names = [f"SYN_{data.INDEX}", f"SYN_{data.GOLD}"]
    growth = _made_up_returns(index, names, 0.05, seed)
    growth.iloc[0] = 0.0
    panel = synthetic_panel(100.0 * (1.0 + growth).cumprod(), pd.Series(0.004, index=index),
                            ppy=12)
    return panel, Universe((names[0], names[1]))
