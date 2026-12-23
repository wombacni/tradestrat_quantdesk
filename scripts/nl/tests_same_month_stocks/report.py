"""Probes, runs, saved paths and statistics of same_month_stocks, shared by run_dev.py,
run_locked.py and run_replication.py so that every stage produces the same numbers.

Books of the stock panel (registry hypothesis id):
    rule_a           H1_rule_a          the grid: 50 highest same-month signals, years 5 and 10
    rule_b           H2_rule_b          20 of the 40 momentum leaders by the same-month signal
    benchmark        C1_benchmark       SPY, bought at the first fill, no cost
    equal_weight     C2_equal_weight    all eligible stocks, reset at each fill, no cost
    momentum_50/_20  C3_momentum        plain 12-1 momentum with the names of rule A / rule B
    off_season       C4_off_season      50 highest off-season signals, both cells
    shortlist_rest   C5_shortlist       the 20 of the shortlist that rule B leaves out
    shortlist_all    C5_shortlist       all 40
Robustness runs: lag 0 (R_lag0), whole shares (R_whole_shares), with the delisted set (R_delisted).
Long history: L_osap, L_industries (and their robustness rows).
"""

from __future__ import annotations

import json
import subprocess
import sys
import traceback
from dataclasses import asdict
from functools import partial
from pathlib import Path

import numpy as np
import nyse_calendar
import pandas as pd
from bench import confirm, engine, probes, registry, shares, stats, tier, validate
from bench import series as bench_series

from quantdesk.validation import json_safe

from . import data, rule

CANDIDATE = "same_month_stocks"
ROOT = Path(__file__).resolve().parents[3]
CONFIG = rule.CONFIG
N_BOOT = 5000
SEED = 0
FROZEN_CODE = ("scripts/nl/tests_same_month_stocks", "config/research/same_month_stocks.yaml",
               "scripts/nl/bench", "scripts/nl/tests_mom_div/stockpanel.py",
               "scripts/nl/tests_mom_div/nyse_calendar.py")
#: a series that ends while held is sold at its last close; in the store panel that is what
#: "a missing price holds the position" comes to (return 0 until the next fill)
DELISTING = {"*": 0.0}
FREE = ("benchmark", "equal_weight")          # books run without trading costs
SINGLES = {   # name: (hypothesis, signal, parameters of the book)
    "rule_b": ("H2_rule_b", rule.rule_b, {}),
    "benchmark": ("C1_benchmark", rule.benchmark, {}),
    "equal_weight": ("C2_equal_weight", rule.equal_weight, {}),
    "momentum_50": ("C3_momentum", rule.momentum_book, {"n": CONFIG["rule_a"]["names"]}),
    "momentum_20": ("C3_momentum", rule.momentum_book, {"n": CONFIG["rule_b"]["names"]}),
    "shortlist_rest": ("C5_shortlist", rule.shortlist_rest, {}),
    "shortlist_all": ("C5_shortlist", rule.shortlist_all, {}),
}
GRIDS = {"rule_a": ("H1_rule_a", rule.rule_a), "off_season": ("C4_off_season",
                                                              rule.off_season_book)}
CALENDAR_ONLY = ("benchmark",)   # weights that no price can move: the probe must only pass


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


def attempt(out: dict, key: str, how) -> None:
    """A block that fails is recorded with its error; the others are still computed (a one-time
    read must not be lost to one statistic)."""
    try:
        out[key] = how()
    except Exception as exc:
        out[key] = {"error": f"{type(exc).__name__}: {exc}"}
        out.setdefault("errors", []).append(key)
        print(f"STATISTIC {key} FAILED:\n{traceback.format_exc()}", file=sys.stderr)


# ---------------------------------------------------------------------------------- probes
def probe_signals(grid: dict, books=None, first_fill=None,
                  delisted: bool = False) -> list[tuple]:
    """``(book, signal, params)`` of everything that is run on a stock panel."""
    out = []
    common = {"first_fill": first_fill, "delisted": delisted}
    for name, (_, signal) in GRIDS.items():
        if books is None or name in books:
            out += [(name, partial(signal, **common), {"years": y}) for y in grid["years"]]
    for name, (_, signal, params) in SINGLES.items():
        if books is not None and name not in books:
            continue
        out.append((name, partial(signal, **common), params))
    return out


def probe_all(panel, grid: dict, *, books=None, cuts: int = 12, first_fill=None,
              delisted: bool = False) -> list[dict]:
    """The look-ahead probe on every book. Weights only, no performance."""
    out = []
    for name, signal, params in probe_signals(grid, books, first_fill, delisted):
        got = probes.lookahead(signal, panel, params, cuts=cuts, seed=SEED)
        calendar = name in CALENDAR_ONLY
        out.append({"book": name, "params": params, "passed": got.passed, "reacts": got.reacts,
                    "calendar_only": calendar,
                    "ok": bool(got.passed and (got.reacts or calendar)),
                    "message": got.message(), "warnings": got.warnings,
                    "reacts_to": got.reacts_to, "errors": got.errors, "cuts": len(got.cuts)})
    return out


def probe_summary(rows: list[dict]) -> dict:
    return {"books": len(rows), "all_ok": all(r["ok"] for r in rows),
            "passed": sum(r["passed"] for r in rows),
            "react_to_prices": sorted({r["book"] for r in rows if r["reacts"]}),
            "calendar_only": sorted({r["book"] for r in rows if not r["reacts"]}),
            "warnings": sorted({w for r in rows for w in r["warnings"]}),
            "errors": sum(len(r["errors"]) for r in rows)}


# ------------------------------------------------------------------------------------ runs
def _info(panel, team: str, hypothesis: str, purpose: str, params: dict, note: str = ""):
    if panel.kind == "synthetic":
        return None
    return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                          purpose=purpose, params=params, note=note)


def _costs(costs: engine.Costs, name: str) -> engine.Costs:
    if name not in FREE:
        return costs
    return engine.Costs(bps=0.0, borrow_bps=costs.borrow_bps,
                        financing_spread=costs.financing_spread)


def run_books(panel, *, grid: dict, costs: engine.Costs, cash: str, lag: int, team: str,
              purpose: str, other_purpose: str, books=None, first_fill=None,
              delisted: bool = False, delisting=None, note: str = "", on_result=None) -> dict:
    """Every book of a stock panel through the engine; a real panel writes one registry row per
    run. ``purpose``: of rule A and rule B; ``other_purpose``: of the comparison books. Books
    without a grid of their own carry the whole grid in their parameters. ``delisted``: with
    the series of the delisted set (robustness run (b))."""
    out: dict = {}
    more = {} if first_fill is None else {"first_fill": str(pd.Timestamp(first_fill).date())}
    if delisted:
        more["delisted_set"] = True
    common = {"first_fill": first_fill, "delisted": delisted}
    settings = dict(cash=cash, lag=lag, missing="hold", delisting=delisting or DELISTING)
    whole = {"grid": {k: list(v) for k, v in grid.items()}}

    def done(name: str, result):
        out[name] = result
        if on_result is not None:
            on_result(name, result)

    for name, (hypothesis, signal) in GRIDS.items():
        if books is not None and name not in books:
            continue
        kind = purpose if hypothesis.startswith("H") else other_purpose
        done(name, engine.run_grid(
            panel, partial(signal, **common), grid, _costs(costs, name),
            info=_info(panel, team, hypothesis, kind, {"book": name, **more}, note),
            **settings))
    for name, (hypothesis, signal, params) in SINGLES.items():
        if books is not None and name not in books:
            continue
        kind = purpose if hypothesis.startswith("H") else other_purpose
        done(name, engine.run_weights(
            panel, signal(panel, **common, **params), _costs(costs, name),
            info=_info(panel, team, hypothesis, kind, {"book": name, **params, **whole, **more},
                       note), **settings))
    return out


def run_lag0(panel, *, grid: dict, costs: engine.Costs, cash: str, team: str, purpose: str,
             on_result=None) -> dict:
    """Robustness run (a): rule A and rule B filled at the close of the decision day."""
    note = "robustness (a): lag 0, labelled upper bound, no evidence"
    out = {"rule_a": engine.run_grid(
        panel, rule.rule_a, grid, costs, cash=cash, lag=0, missing="hold", delisting=DELISTING,
        info=_info(panel, team, "R_lag0", purpose, {"book": "rule_a", "lag": 0}, note))}
    out["rule_b"] = engine.run_weights(
        panel, rule.rule_b(panel), costs, cash=cash, lag=0, missing="hold", delisting=DELISTING,
        info=_info(panel, team, "R_lag0", purpose,
                   {"book": "rule_b", "lag": 0, "grid": {k: list(v) for k, v in grid.items()}},
                   note))
    if on_result is not None:
        for name, result in out.items():
            on_result(f"lag0_{name}", result)
    return out


def average_weights(frames: list[pd.DataFrame]) -> pd.DataFrame:
    first = frames[0]
    for other in frames[1:]:
        if not (other.index.equals(first.index) and other.columns.equals(first.columns)):
            raise ValueError("the cells decide on different days or instruments")
    return pd.DataFrame(sum(f.to_numpy() for f in frames) / len(frames), index=first.index,
                        columns=first.columns)


def run_whole_shares(panel, *, grid: dict, costs: engine.Costs, cash: str, lag: int, team: str,
                     purpose: str, on_result=None) -> dict:
    """Criterion 8: the average book of rule A's cells and rule B in whole shares."""
    m = rule.prepared(panel)
    names = list(m.names)
    traded = panel.extra["close_raw"].reindex(index=panel.prices.index, columns=names)
    traded = traded.where(panel.prices[names].notna() & (traded > 0))
    dividends, splits = data.derive_actions(panel.prices[names], traded)
    whole = {"grid": {k: list(v) for k, v in grid.items()}}
    books = {"rule_a": average_weights([rule.rule_a(panel, y) for y in grid["years"]]),
             "rule_b": rule.rule_b(panel)}
    out = {}
    for name, book in books.items():
        out[name] = shares.run_shares(
            traded, book[names], costs, rf=panel.rf, cash=cash,
            capital=float(CONFIG["whole_shares"]["capital"]), lag=lag, dividends=dividends,
            splits=splits, missing="hold", delisting=DELISTING,
            panel=None if panel.kind == "synthetic" else panel,
            info=_info(panel, team, "R_whole_shares", purpose, {"book": name, **whole},
                       "criterion 8"))
        if on_result is not None:
            on_result(f"shares_{name}", out[name])
    return out


def run_delisted(panel, *, grid: dict, costs: engine.Costs, cash: str, lag: int, team: str,
                 purpose: str, on_result=None) -> dict:
    """Robustness run (b), with the series of the delisted set: rule A, the equal weight and
    the off-season book from the fill of the pre-registration; rule A also with the second
    delisting return."""
    first = CONFIG["delisted_run"]["first_fill"]
    counted, beside = CONFIG["delisted_run"]["delisting_returns"]
    note = ("robustness (b): with ext/us_stocks_delisted; in T-bills before the first fill: the "
            "Sharpe of this row includes those days")
    out = run_books(panel, grid=grid, costs=costs, cash=cash, lag=lag, team=team,
                    purpose=purpose, other_purpose=purpose,
                    books=("rule_a", "off_season", "equal_weight"), first_fill=first,
                    delisted=True, delisting={"*": counted}, note=note,
                    on_result=None if on_result is None
                    else lambda name, got: on_result(f"delisted_{name}", got))
    out["rule_a_harsh"] = engine.run_grid(
        panel, partial(rule.rule_a, first_fill=first, delisted=True), grid, costs, cash=cash,
        lag=lag, missing="hold", delisting={"*": beside},
        info=_info(panel, team, "H1_rule_a", purpose,
                   {"book": "rule_a", "first_fill": str(first), "delisted_set": True,
                    "delisting_return": beside},
                   note + f"; a series that ends while held loses {-beside:.0%}"))
    if on_result is not None:
        on_result("delisted_rule_a_harsh", out["rule_a_harsh"])
    return out


def save_paths(folder: Path, label: str, name: str, result) -> None:
    """Daily columns and held weights of one book as parquet; a grid: every cell."""
    folder.mkdir(parents=True, exist_ok=True)
    if isinstance(result, engine.GridResult):
        paths = {engine.combo_key(c): r for c, r in zip(result.cells, result.results, strict=True)}
        paths["average"] = result.average
    else:
        paths = {name: result}
    pd.concat({k: r.daily for k, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_{name}_daily.parquet")
    held = {k: r.held.loc[:, (r.held != 0).any(axis=0)] for k, r in paths.items()
            if r.held.shape[1]}
    if held:
        pd.concat(held, axis=1).to_parquet(folder / f"{label}_{name}_held.parquet")


# ------------------------------------------------------------------------------- statistics
def cagr(returns: pd.Series, ppy: int) -> float:
    return float(np.prod(1.0 + returns.to_numpy()) ** (ppy / len(returns)) - 1.0)


def invested(daily: pd.DataFrame) -> pd.DataFrame:
    """``daily`` from the first day a position is held."""
    held = (daily["exposure"] > 0).to_numpy()
    if not held.any():
        raise ValueError("the book never holds a position")
    return daily.iloc[int(np.argmax(held)):]


def path_block(daily: pd.DataFrame, ppy: int) -> dict:
    """Excess Sharpe with its bootstrap interval, compound returns, largest loss, turnover."""
    x = daily["excess"]
    boot = stats.bootstrap_sharpe(x, n_boot=N_BOOT, seed=SEED, ppy=ppy)
    fall = stats.drawdown(daily["net"])
    turnover = float(daily["turnover"].mean() * ppy)
    return {
        "sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"], "block": boot["block"],
        "sharpe_double_cost": stats.sharpe(daily["excess_2x"], ppy)["sharpe"],
        "cagr": cagr(daily["net"], ppy), "cagr_double_cost": cagr(daily["net_2x"], ppy),
        "cagr_before_costs": cagr(daily["pre"], ppy),
        "mean_excess_a_year": float(x.mean() * ppy),
        "volatility": float(x.std(ddof=1) * np.sqrt(ppy)),
        "largest_loss": fall["depth"], "peak": fall["peak"], "trough": fall["trough"],
        "recovery": fall["recovery"], "share_under_water": fall["share_underwater"],
        "turnover_a_year_buys_plus_sells": turnover,
        "share_of_book_traded_a_month_one_way": turnover / 24.0,
        "cost_a_year": float(daily["cost"].mean() * ppy),
        "cost_a_year_double": float(2.0 * daily["cost"].mean() * ppy),
        "mean_positions": float(daily["n_pos"].mean()),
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
        "cagr_difference_double_cost": cagr(y["net_2x"], ppy) - cagr(x["net_2x"], ppy),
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


def complete_months(index: pd.DatetimeIndex) -> np.ndarray:
    """True for the days of the calendar months that lie wholly inside ``index`` (by the planned
    calendar: the month's first and last planned session are both there)."""
    period = index.to_period("M")
    keep = np.zeros(len(index), dtype=bool)
    for one in period.unique():
        days = index[period == one]
        planned = nyse_calendar.planned_sessions(one.start_time, one.end_time.normalize())
        if days[0] <= planned[0] and days[-1] >= planned[-1]:
            keep |= np.asarray(period == one)
    return keep


def monthly(returns: pd.Series) -> pd.Series:
    """Compound return of each complete calendar month, indexed by the month."""
    inside = returns[complete_months(returns.index)]
    return (1.0 + inside).groupby(inside.index.to_period("M")).prod() - 1.0


def _mean_test(x: pd.Series) -> dict:
    """Mean with the plain t over the observations and the Newey-West t beside it."""
    v = x.dropna()
    if len(v) < 3 or v.std(ddof=1) == 0:
        return {"mean": float(v.mean()) if len(v) else None, "n": len(v)}
    return {"mean": float(v.mean()), "sd": float(v.std(ddof=1)),
            "t": float(v.mean() / v.std(ddof=1) * np.sqrt(len(v))),
            "t_newey_west": stats.mean_t(v.to_numpy(), ppy=12)["t"],
            "share_positive": float((v > 0).mean()), "n": len(v)}


def monthly_difference(y: pd.DataFrame, x: pd.DataFrame) -> dict:
    """Mean net monthly returns of two paths and their paired difference over complete months."""
    a, b = monthly(y["net"]), monthly(x["net"])
    return {"mean_month": float(a.mean()), "mean_month_other": float(b.mean()),
            "difference": _mean_test(a - b),
            "difference_double_cost": _mean_test(monthly(y["net_2x"]) - monthly(x["net_2x"]))}


def calendar_month_block(y: pd.DataFrame, x: pd.DataFrame) -> dict:
    """The monthly net return difference by calendar month, and January against the rest."""
    gap = monthly(y["net"]) - monthly(x["net"])
    month = gap.index.month
    table = {str(k): _mean_test(gap[month == k]) for k in range(1, 13)}
    return {"by_month": table, "january": _mean_test(gap[month == 1]),
            "other_months": _mean_test(gap[month != 1]),
            "months_with_a_positive_mean": int(sum((t.get("mean") or 0) > 0
                                                   for t in table.values()))}


def rank_block(table: pd.DataFrame, since: str = "2011-01-01") -> dict:
    """The monthly rank correlations: mean, t over the non-overlapping months, Newey-West t."""
    def block(t: pd.DataFrame) -> dict:
        both = t[[f"same_{n}" for n in rule.YEARS]].mean(axis=1, skipna=False)
        off = t[[f"off_{n}" for n in rule.YEARS]].mean(axis=1, skipna=False)
        out = {"same_month_average": _mean_test(both), "off_season_average": _mean_test(off),
               "same_minus_off": _mean_test(both - off)}
        out |= {c: _mean_test(t[c]) for c in t.columns if c not in ("month", "n")}
        return out

    if not len(table):
        return {"error": "no month with a next fill day"}
    out = {"months": len(table), "first": table.index[0], "last": table.index[-1],
           "stocks_median": float(table["n"].median()), **block(table)}
    late = ranks_in(table, since)
    if 3 <= len(late) < len(table):
        out[f"from_{since[:4]}"] = {"months": len(late), **block(late)}
    mean = out["same_month_average"].get("mean")
    out["falsifier_not_above_zero"] = None if mean is None else not mean > 0
    return out


def cells_block(grid, ppy: int) -> list[dict]:
    out = []
    for cell, result in zip(grid.cells, grid.results, strict=True):
        daily = result.daily
        out.append({**cell, "sharpe": stats.sharpe(daily["excess"], ppy)["sharpe"],
                    "sharpe_double_cost": stats.sharpe(daily["excess_2x"], ppy)["sharpe"],
                    "cagr": cagr(daily["net"], ppy),
                    "largest_loss": stats.drawdown(daily["net"])["depth"],
                    "turnover_a_year_buys_plus_sells": float(daily["turnover"].mean() * ppy),
                    "cost_a_year": float(daily["cost"].mean() * ppy)})
    return out


def diagnostics_block(books: dict) -> dict:
    keys = ("n_missing_prices", "n_skipped_orders", "n_unfilled", "n_delistings")
    out = {}
    for name, book in books.items():
        results = book.results if isinstance(book, engine.GridResult) else [book]
        found = {k: int(sum(r.diagnostics.get(k, 0) for r in results)) for k in keys}
        if any(found.values()):
            out[name] = {k: v for k, v in found.items() if v}
    return out


def year_block(paths: dict[str, pd.DataFrame], ppy: int) -> dict:
    tables = {name: stats.year_table(d["excess"], d["rf"], ppy=ppy) for name, d in paths.items()}
    years = sorted({y for t in tables.values() for y in t})
    return {y: {name: t[y]["return"] for name, t in tables.items() if y in t} for y in years}


def daily_of(book) -> pd.DataFrame:
    return book.average.daily if isinstance(book, engine.GridResult) else book.daily


def ranks_in(ranks: pd.DataFrame, first, last=None) -> pd.DataFrame:
    """The rank correlations whose holding month lies in the months of ``first`` to ``last``."""
    month = ranks["month"].astype(str)
    keep = month >= str(pd.Timestamp(first).to_period("M"))
    if last is not None:
        keep &= month <= str(pd.Timestamp(last).to_period("M"))
    return ranks[keep]


def statistics(books: dict, *, ppy: int, ranks: pd.DataFrame | None = None,
               factors: pd.DataFrame | None = None, pre=None, window=None) -> dict:
    """All numbers of one evaluation window of the stock books. ``window``: (first, last) to
    judge a part of the paths (the run with the delisted set, the years from 2011); ``last``
    may be None. ``pre``: the pre-registration, where the tier inputs of the bench are wanted."""
    paths = {name: daily_of(book) for name, book in books.items()}
    if window is not None:
        paths = {name: d.loc[window[0]:window[1]] for name, d in paths.items()}
    a, b = paths["rule_a"], paths.get("rule_b")
    out: dict = {"window": [a.index[0], a.index[-1]], "n": len(a), "ppy": ppy, "errors": []}
    labels = {"benchmark": "C1 SPY", "equal_weight": "C2 equal weight of the eligible stocks",
              "momentum_50": "C3 plain momentum, 50 names",
              "momentum_20": "C3 plain momentum, 20 names",
              "off_season": "C4 off-season book", "shortlist_rest": "C5 rest of the shortlist",
              "shortlist_all": "C5 whole shortlist"}
    attempt(out, "rule_a_grid_average", lambda: path_block(a, ppy))
    if isinstance(books["rule_a"], engine.GridResult) and window is None:
        attempt(out, "rule_a_cells", lambda: cells_block(books["rule_a"], ppy))
    if b is not None:
        attempt(out, "rule_b", lambda: path_block(b, ppy))
    for name, label in labels.items():
        if name in paths:
            attempt(out, name, lambda n=name, t=label: {"book": t, **path_block(paths[n], ppy)})
    for name in ("benchmark", "equal_weight", "momentum_50", "off_season"):
        if name in paths:
            attempt(out, f"rule_a_against_{name}",
                    lambda n=name: versus(a, paths[n], n, ppy))
    for name in ("benchmark", "equal_weight", "momentum_20", "shortlist_rest", "shortlist_all"):
        if b is not None and name in paths:
            attempt(out, f"rule_b_against_{name}",
                    lambda n=name: versus(b, paths[n], n, ppy))
    if {"benchmark", "equal_weight"} <= set(paths):
        attempt(out, "criterion_3_lower_alpha_t", lambda: min(
            out[f"rule_a_against_{n}"]["t_alpha"] for n in ("benchmark", "equal_weight")))
    if ranks is not None:
        attempt(out, "rank_correlation", lambda: rank_block(
            ranks_in(ranks, a.index[0], a.index[-1])))
    if "off_season" in paths:
        attempt(out, "rule_a_minus_off_season_monthly",
                lambda: monthly_difference(a, paths["off_season"]))
        attempt(out, "falsifier_rule_a_not_above_off_season", lambda: not out[
            "rule_a_minus_off_season_monthly"]["difference"]["mean"] > 0)
    if b is not None and "momentum_20" in paths:
        attempt(out, "falsifier_rule_b_not_above_momentum_20",
                lambda: not out["rule_b_against_momentum_20"]["sharpe_difference"] > 0)
    if "equal_weight" in paths:
        attempt(out, "rule_a_minus_equal_weight_by_calendar_month",
                lambda: calendar_month_block(a, paths["equal_weight"]))
    attempt(out, "alpha_factors_rule_a", lambda: factor_block(a, factors, ppy))
    if b is not None:
        attempt(out, "alpha_factors_rule_b", lambda: factor_block(b, factors, ppy))
    attempt(out, "years", lambda: year_block(
        {n: paths[n] for n in ("rule_a", "rule_b", "benchmark", "equal_weight") if n in paths},
        ppy))
    attempt(out, "concentration_rule_a", lambda: {
        "without_best_10_days": stats.drop_best_days(a["excess"], 10, ppy=ppy),
        "largest_year_share": stats.year_share(a["net"], ppy=ppy),
        "top_5_names": stats.top_names_share(daily_contributions(books["rule_a"]), 5)})
    attempt(out, "diagnostics", lambda: diagnostics_block(books))
    if pre is not None and window is None:
        grid = books["rule_a"]
        head = validate.headline(pre, grid)
        several = {n: paths[n]["net"] for n in ("benchmark", "equal_weight") if n in paths}
        attempt(out, "tier_inputs", lambda: asdict(tier.from_results(
            pre, head, grid, benchmark=several, prior_confirmed=None, tradable_declared=None,
            factors=None if factors is None else factors.reindex(head.daily.index))))
        attempt(out, "confirmatory_p", lambda: confirm.confirmatory_p(
            pre, head, benchmark=several))
        attempt(out, "min_detectable_sharpe",
                lambda: stats.min_detectable_sharpe(a["excess"], ppy=ppy, seed=SEED))
    return out


def daily_contributions(book) -> pd.Series:
    return book.average.contributions if isinstance(book, engine.GridResult) \
        else book.contributions


def shares_block(results: dict, fractional: dict, ppy: int) -> dict:
    """The whole-share books: their own Sharpe, the gap to fractional weights, names that a slot
    could not buy."""
    out = {}
    for name, got in results.items():
        daily = got.daily
        out[name] = {"sharpe": stats.sharpe(daily["excess"], ppy)["sharpe"],
                     "cagr": cagr(daily["net"], ppy),
                     "sharpe_fractional": stats.sharpe(fractional[name]["excess"], ppy)["sharpe"],
                     "mean_exposure": float(daily["exposure"].mean()),
                     "mean_positions": float(daily["n_pos"].mean()), **got.comparison}
    return out


def summary_lines(name: str, out: dict) -> str:
    """A short print of the headline figures."""
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, {out['n']} "
             f"days; failed blocks: {out['errors']}"]
    for key in ("rule_a_grid_average", "rule_b", "benchmark", "equal_weight", "momentum_50",
                "momentum_20", "off_season", "shortlist_rest", "shortlist_all"):
        p = out.get(key, {"error": "not run"})
        if "error" not in p:
            lines.append(f"{key:20s} excess Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to "
                         f"{p['hi']:.3f}), compound {p['cagr']:.2%}, largest loss "
                         f"{p['largest_loss']:.1%}, cost {p['cost_a_year']:.2%} a year")
    r = out.get("rank_correlation", {"error": "not run"})
    if "error" not in r:
        s = r["same_month_average"]
        lines.append(f"rank correlation, same month: mean {s['mean']:.4f}, t {s['t']:.2f} "
                     f"(Newey-West {s['t_newey_west']:.2f}), {s['n']} months")
    return "\n".join(lines)


# ----------------------------------------------------------------------------- long history
def osap_series(panel) -> pd.DataFrame:
    """Before costs, per month: ``main`` = mean over the three signals of (top decile minus the
    mean of the deciles), value-weighted, NaN before all three exist; ``signal:<name>`` each
    alone; ``equal_weighted`` the same mean on the equal-weighted deciles."""
    cfg = CONFIG["long_history"]["osap"]
    returns = data.monthly_returns(panel)

    def spread(variant: str, signal: str) -> pd.Series:
        # the mean of the deciles that have a return (one decile is empty in June 1933)
        ports = returns[[data.osap_column(variant, signal, p) for p in cfg["deciles"]]]
        return ports[data.osap_column(variant, signal, cfg["top"])] - ports.mean(axis=1)

    own = {f"signal:{s}": spread(cfg["variant"], s) for s in cfg["signals"]}
    out = pd.DataFrame(own)
    out.insert(0, "main", out.mean(axis=1, skipna=False))
    out["equal_weighted"] = pd.DataFrame({s: spread(cfg["robustness_variant"], s)
                                          for s in cfg["signals"]}).mean(axis=1, skipna=False)
    return out


def industry_series(panel, grid: dict) -> dict[str, pd.DataFrame]:
    """Before costs, per month: ``same`` and ``off``: date x cell (rule A's and the off-season
    sort's top six minus the equal weight of the eligible industries); ``paper``: the paper's
    own long-short sort on the 17 industries; ``eligible``: their number per cell."""
    cfg = CONFIG["long_history"]
    returns = data.monthly_returns(panel)
    main = returns[[c for c in returns.columns if not str(c).startswith(data.PAPER_PREFIX)]]
    paper = returns[[c for c in returns.columns if str(c).startswith(data.PAPER_PREFIX)]]
    out = {"same": {}, "off": {}, "eligible": {}}
    for years in grid["years"]:
        key = engine.combo_key({"years": years})
        for kind in ("same", "off"):
            got = rule.month_sort(main, years, cfg["industries"]["top"], kind=kind)
            out[kind][key] = got["top"] - got["all"]
            if kind == "same":
                out["eligible"][key] = got["n"]
    frames = {k: pd.DataFrame(v) for k, v in out.items()}
    if paper.shape[1]:
        p = cfg["paper_sort"]
        got = rule.month_sort(paper, p["years"], p["top"], bottom=p["bottom"])
        frames["paper"] = (got["top"] - got["bottom"]).to_frame("paper")
    return frames


def series_block(daily: pd.DataFrame, ppy: int = 12) -> dict:
    """A monthly difference series after the stated cost: mean, Newey-West t, Sharpe."""
    x = daily["excess"]
    mean = stats.mean_t(x, ppy=ppy)
    boot = stats.bootstrap_sharpe(x, n_boot=N_BOOT, seed=SEED, ppy=ppy)
    before = daily["pre"] - daily["rf"]
    return {"mean_a_month": float(x.mean()), "mean_a_month_before_cost": float(before.mean()),
            "t_newey_west": mean["t"], "t_plain": float(x.mean() / x.std(ddof=1)
                                                        * np.sqrt(len(x))),
            "sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"],
            "share_positive": float((x > 0).mean()), "first": x.index[0], "last": x.index[-1],
            "months": len(x)}


def run_long(panel, kind: str, *, grid: dict, team: str, purpose: str, paper: bool = False,
             on_result=None) -> dict:
    """The long-history rows of one panel (``kind``: "osap" or "industries") through
    ``bench.series``, each with its registry row and the stated cost of 0.10% a month.
    ``paper``: also the paper's own sort on the 17 industries, before costs (side read)."""
    cost = float(CONFIG["long_history"]["cost_a_month"])
    days = panel.prices.index[(panel.prices.index >= panel.eval_start)
                              & (panel.prices.index <= panel.eval_end)]
    out: dict = {}

    def one(name: str, hypothesis: str, before: pd.Series, params: dict, note: str,
            paid: float = cost):
        before = before.reindex(days)
        if before.isna().any():
            raise ValueError(f"{name}: {int(before.isna().sum())} months without a value, first "
                             f"{before.index[before.isna()][0].date()}")
        out[name] = bench_series.run_series(
            panel, before, cost=pd.Series(paid, index=days), lag=0, cash="zero",
            basis="excess", note=note, info=_info(panel, team, hypothesis, purpose, params, note),
            register=panel.kind != "synthetic")
        if on_result is not None:
            on_result(name, out[name])

    whole = {"grid": {k: list(v) for k, v in grid.items()}} if grid else {}
    if kind == "osap":
        table = osap_series(panel)
        note = ("OSAP deciles, top decile minus the mean of the ten, mean of three signals, "
                "less 0.10% a month; lag 0 (amendment A5)")
        one("main", "L_osap", table["main"], {"series": "main", **whole}, note)
        for column in table.columns[1:]:
            one(column, "L_osap_robustness", table[column], {"series": column, **whole},
                "robustness row of the pre-registration; " + note)
    elif kind == "industries":
        frames = industry_series(panel, grid)
        note = ("French 49 industries, six highest same-month signals minus the equal weight "
                "of the eligible industries, less 0.10% a month; lag 0 (amendment A5)")
        for key in frames["same"].columns:
            cell = json.loads(key)
            one(f"same {key}", "L_industries", frames["same"][key],
                {"series": "same", **cell}, note)
        for key in frames["off"].columns:
            one(f"off {key}", "L_industries_robustness", frames["off"][key],
                {"series": "off_season", **json.loads(key)},
                "robustness row of the pre-registration: the off-season sort; " + note)
        out["same average"] = _collected(out, "same ")
        out["off average"] = _collected(out, "off ")
        if paper:
            one("paper sort", "L_paper_sort", frames["paper"]["paper"],
                {"series": "paper_sort", "years": CONFIG["long_history"]["paper_sort"]["years"],
                 **whole},
                "check of a published number: Keloharju et al., Table 1, 17 industries, 20 "
                "years, top two minus bottom two, before costs; lag 0", paid=0.0)
    else:
        raise ValueError('kind is "osap" or "industries"')
    return out


def _collected(out: dict, prefix: str):
    """The average of the cells whose names start with ``prefix`` (N equal sub-accounts)."""
    names = [n for n in out if n.startswith(prefix) and n[len(prefix):].startswith("{")]
    cells = [json.loads(n[len(prefix):]) for n in names]
    return engine.collect(cells, [out[n] for n in names]).average


def long_statistics(results: dict, windows: dict | None = None) -> dict:
    """The numbers of every long-history row; ``windows``: {label: (first, last)}: parts of the
    months shown beside the whole."""
    out: dict = {"errors": []}
    for name, result in results.items():
        def block(r=result):
            whole = series_block(r.daily)
            for label, (first, last) in (windows or {}).items():
                part = r.daily.loc[pd.Timestamp(first):None if last is None
                                   else pd.Timestamp(last)]
                if len(part) >= 12:
                    whole[label] = series_block(part)
            return whole
        attempt(out, name, block)
    return out


# ------------------------------------------------------- made-up data (tests and --check runs)
def made_up_stocks(n: int = 90, first: str = "1999-06-01", last: str = "2008-12-31",
                   eval_start: str = "2005-01-31", seed: int = 0, delisted: int = 0):
    """A panel with the shape of the stock panel: planned NYSE sessions, ``n`` stocks named
    SYN_000.., a benchmark SYN_SPY, the extras of the rule and six factors. Every stock gets a
    calendar-month pattern of its own, so that the same-month signal has something to find.
    ``delisted``: that many stocks are named SYN_DL:<number> (series of the delisted set), stop
    in the last third of the data, and ``bad_move`` is added. Returns ``(panel, benchmark)``."""
    from bench.panel import synthetic_panel

    rng = np.random.default_rng(seed)
    days = nyse_calendar.planned_sessions(first, last)
    days.name = "date"
    names = [f"SYN_{i:03d}" for i in range(n)]
    for k in range(delisted):
        names[10 + k] = f"SYN_{rule.DELISTED_PREFIX}{k:03d}"
    market = rng.normal(0.0003, 0.008, (len(days), 1))
    season = rng.normal(0.0, 0.0006, (12, n))[days.month.to_numpy() - 1]
    own = rng.normal(0.0, 0.012, (len(days), n))
    returns = market + season + own
    prices = pd.DataFrame(50.0 * np.cumprod(1.0 + returns, axis=0), index=days, columns=names)
    late = prices.index[int(len(days) * 0.3)]
    prices.loc[:late, names[-3:]] = np.nan                 # three stocks start later
    prices.iloc[int(len(days) * 0.72), 5] = np.nan         # a hole inside a series
    ends = {}
    for k in range(delisted):
        stop = days[int(len(days) * (0.7 + 0.25 * k / max(delisted, 1)))]
        prices.loc[prices.index > stop, names[10 + k]] = np.nan
        ends[names[10 + k]] = stop
    member = pd.DataFrame(True, index=days, columns=names)
    member.loc[days[int(len(days) * 0.75)]:, names[0]] = False   # one stock leaves the index
    raw = prices * 0.8
    raw[names[1]] = 3.0                                     # one stock below the price floor
    dollar = pd.DataFrame(5e7, index=days, columns=names).where(prices.notna())
    dollar[names[2]] = 1e6                                  # one stock too thin
    bench = pd.Series(100.0 * np.cumprod(1.0 + market[:, 0]), index=days, name="SYN_SPY")
    factors = pd.DataFrame(rng.normal(0.0, 0.006, (len(days), len(data.FACTORS))), index=days,
                           columns=list(data.FACTORS))
    extra = {"member": member, "close_raw": raw, "dollar_volume_traded": dollar,
             "factors": factors}
    if delisted:
        extra["bad_move"] = pd.DataFrame(False, index=days, columns=names[10:10 + delisted])
    panel = synthetic_panel(pd.concat([prices, bench], axis=1),
                            pd.Series(0.00008, index=days), extra=extra, eval_start=eval_start)
    return panel, "SYN_SPY"


def made_up_monthly(kind: str, first: str = "1926-07-31", months: int = 480,
                    eval_start: str = "1932-01-31", seed: int = 0):
    """A monthly panel with the columns of the OSAP panel or of the industry panel."""
    from bench.panel import synthetic_panel

    rng = np.random.default_rng(seed)
    index = pd.date_range(first, periods=months, freq="ME")
    if kind == "osap":
        cfg = CONFIG["long_history"]["osap"]
        names = [data.osap_column(v, s, p) for v in (cfg["variant"], cfg["robustness_variant"])
                 for s in cfg["signals"] for p in cfg["deciles"]]
    else:
        names = [f"Ind{i:02d}" for i in range(49)] + [f"{data.PAPER_PREFIX}P{i:02d}"
                                                      for i in range(17)]
    season = rng.normal(0.0, 0.01, (12, len(names)))[index.month.to_numpy() - 1]
    returns = pd.DataFrame(rng.normal(0.008, 0.05, (months, len(names))) + season, index=index,
                           columns=[f"SYN_{n}" for n in names])
    returns.iloc[83, 4] = np.nan            # an empty decile, as in the OSAP file
    returns.iloc[204:216, 7] = np.nan       # a year without an industry, as in the French file
    parts = data.long_panel(returns, pd.Series(0.003, index=index))
    return synthetic_panel(parts["prices"], parts["rf"], extra=parts["extra"],
                           eval_start=eval_start, ppy=12)
