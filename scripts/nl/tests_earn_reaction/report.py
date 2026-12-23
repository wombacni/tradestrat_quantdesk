"""Probes, runs, saved paths and statistics of earn_reaction, shared by run_dev.py and
run_locked.py so that every stage produces the same numbers.

Books (registry hypothesis id), each for every cell ``hold`` of the frozen grid:
    cells            H1                    the rule: bought at the close of day 1
    baseline         C1_baseline           equal weight of the universe at the book's exposure
    spy, iwm         C2_spy_at_exposure, C2_iwm_at_exposure   and, bought once, C2_spy, C2_iwm
    no_volume        C3_no_volume          the rule without the volume condition
    upper_bound      C4_upper_bound_lag0   bought at the close of day 0: nobody can trade it
    all_zero, all_haircut   R_delisting_*  every stop at 0%, every stop at -55%
    whole_shares     R_whole_shares        the rule in whole shares at USD 100,000
Per-event readings (registered without a Sharpe ratio): E1_events (the rule), E3_events_no_volume,
E4_events_upper_bound_lag0, E5_events_large_band.
"""

from __future__ import annotations

import json
import subprocess
import sys
import traceback
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
from bench import confirm, engine, events, probes, registry, series, stats, tier, validate
from bench.panel import synthetic_panel

from quantdesk.validation import json_safe

from . import data, rule

CANDIDATE = "earn_reaction"
ROOT = Path(__file__).resolve().parents[3]
N_BOOT = 5000
SEED = 0
FROZEN_CODE = ("scripts/nl/tests_earn_reaction", "config/research/earn_reaction.yaml",
               "scripts/nl/bench")
HORIZONS = tuple(rule.CONFIG["horizons"])
UPPER_BOUND_NOTE = ("UPPER BOUND, lag 0: bought at the close of day 0, whose return and volume "
                    "are the signal; signal_date is the session before only because the engine "
                    "refuses an entry on the signal day. Nobody can trade it")
PROBES = (("qualified", {"what": "qualified", "volume": True, "band": "mid"}),
          ("no_volume", {"what": "qualified", "volume": False, "band": "mid"}),
          ("z_of_eligible", {"what": "z", "volume": True, "band": "mid"}),
          ("v_of_eligible", {"what": "v", "volume": True, "band": "mid"}),
          ("z_large_band", {"what": "z", "volume": True, "band": "large"}))


# ----------------------------------------------------------------------------- places, files
def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def private_dir() -> Path:
    """Daily paths and event lists: in the store of the main checkout, never in git."""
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
def probe_all(panel, cuts: int = 12, which=PROBES) -> list[dict]:
    """The look-ahead probe on every form of the signal. Decisions only, no performance."""
    out = []
    for name, params in which:
        try:
            got = probes.lookahead(rule.signal, panel, params, cuts=cuts, seed=SEED)
        except Exception as exc:
            out.append({"signal": name, "params": params, "passed": False, "reacts": False,
                        "ok": False, "message": f"{type(exc).__name__}: {exc}", "warnings": [],
                        "errors": [], "cuts": 0, "reacts_to": {}})
            continue
        out.append({"signal": name, "params": params, "passed": got.passed, "reacts": got.reacts,
                    "ok": bool(got.ok), "message": got.message(), "warnings": got.warnings,
                    "errors": got.errors, "cuts": len(got.cuts), "reacts_to": got.reacts_to})
    return out


def probe_summary(rows: list[dict]) -> dict:
    return {"signals": len(rows), "all_ok": all(r["ok"] for r in rows),
            "passed": sum(r["passed"] for r in rows), "cuts": [r["cuts"] for r in rows],
            "reacts_to": {r["signal"]: r["reacts_to"] for r in rows},
            "warnings": sorted({w for r in rows for w in r["warnings"]}),
            "errors": sum(len(r["errors"]) for r in rows)}


# ------------------------------------------------------------------------------------ runs
def _light(result):
    """A result without the columns of ``held`` that were never held (memory)."""
    result.held = result.held.loc[:, (result.held != 0).any(axis=0)]
    return result


def run_books(panel, pre, *, team: str, purpose: str, other_purpose: str,
              on_result=None, extras: bool = True) -> dict:
    """Every book and reading of one evaluation window, each with its registry row.

    ``extras=False`` leaves out the delisting bounds and the whole-share run (made-up data).
    """
    index, cols = panel.prices.index, panel.prices.columns
    costs = engine.Costs(**pre.costs)
    gone = panel.extra["delisting"]
    by_rule = rule.delisting_map(gone)
    holds = list(pre.grid["hold"])
    whole = {"grid": dict(pre.grid)}
    window = (panel.eval_start, panel.eval_end)
    ohlc = {key: panel.prices for key in ("open", "high", "low", "close")}   # close fills only
    feat = rule.features(panel)
    qualified = {"rule": rule.qualify(feat, "mid", True),
                 "no_volume": rule.qualify(feat, "mid", False),
                 "large": rule.qualify(feat, "large", True)}
    base = {"mid": rule.universe(panel, "mid", by_rule),
            "large": rule.universe(panel, "large", by_rule)}
    out: dict = {"features": feat, "qualified": qualified, "universe": base, "offered": {},
                 "refused": {}, "events": {}}

    def info(hyp: str, params: dict, why: str, note: str = "") -> engine.RunInfo:
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hyp, purpose=why,
                              params=params, note=note)

    def book(name: str, hyp: str, table: pd.DataFrame, why: str, *, entry_day: int = 1,
             delisting: dict = by_rule, capital: float | None = None, note: str = ""):
        results = []
        for hold in holds:
            offered = rule.orders(table, index, hold, entry_day)
            taken, refused = rule.take(panel, offered, costs, cash=pre.cash, delisting=delisting,
                                       capital=capital)
            got = events.run_events(
                panel, taken, costs, cash=pre.cash, ohlc=ohlc, max_positions=rule.SLOTS,
                max_gross=rule.CONFIG["book"]["max_gross"], missing="hold", delisting=delisting,
                info=info(hyp, {"hold": hold, "book": name}, why, note))
            inside = pd.DatetimeIndex(offered["entry_date"]) >= panel.eval_start
            out["offered"][(name, hold)] = offered[inside].reset_index(drop=True)
            out["refused"][(name, hold)] = refused[
                pd.to_datetime(refused["entry_date"]) >= panel.eval_start].reset_index(drop=True)
            results.append(got)
        grid = engine.collect([{"hold": h} for h in holds], results,
                              info(hyp, {**whole, "book": name}, why, note))
        for one in (*results, grid.average):
            _light(one)
        out[name] = grid
        if on_result:
            on_result(name, grid)
        return grid

    def at_exposure(name: str, hyp: str, ret: pd.Series, grid, note: str):
        results = []
        for hold, cell in zip(holds, grid.results, strict=True):
            path = rule.at_exposure(ret, cell.daily["exposure"], panel.rf)
            results.append(series.run_series(
                panel, path, info=info(hyp, {"hold": hold, "book": name}, other_purpose),
                exposure=cell.daily["exposure"], lag=1, cash=pre.cash, basis="total", note=note))
        out[name] = engine.collect([{"hold": h} for h in holds], results,
                                   info(hyp, {**whole, "book": name}, other_purpose, note))
        if on_result:
            on_result(name, out[name])

    cells = book("cells", "H1", qualified["rule"], purpose)
    at_exposure("baseline", "C1_baseline", base["mid"]["ret"], cells,
                "equal weight of the universe at the book's start-of-day exposure, rest in "
                "T-bills; no cost charged")
    days = cells.average.daily.index
    for label, name in (("spy", rule.INDEX), ("iwm", rule.SHOWN)):
        ret = panel.prices[rule.fund(cols, name)].pct_change(fill_method=None)
        at_exposure(f"{label}_at_exposure", f"C2_{label}_at_exposure", ret, cells,
                    f"{name} at the book's start-of-day exposure, rest in T-bills; no cost")
        cost = pd.Series(0.0, index=days)
        cost.iloc[0] = 2e-4
        out[label] = series.run_series(
            panel, ret.reindex(days), cost=cost, lag=1, cash=pre.cash, basis="total",
            info=info(f"C2_{label}", {**whole, "book": label}, other_purpose),
            note=f"{name} bought once at 2 bp")
        if on_result:
            on_result(label, out[label])
    book("no_volume", "C3_no_volume", qualified["no_volume"], other_purpose)
    book("upper_bound", "C4_upper_bound_lag0", qualified["rule"], other_purpose, entry_day=0,
         note=UPPER_BOUND_NOTE)
    if extras:
        for bound in rule.CONFIG["delisting"]["bounds"]:
            book(bound, f"R_delisting_{bound}", qualified["rule"], other_purpose,
                 delisting=rule.delisting_map(gone, bound))
        book("whole_shares", "R_whole_shares", qualified["rule"], other_purpose,
             capital=float(rule.CONFIG["book"]["capital"]),
             note="whole shares at the raw close, account of USD 100,000")

    first = panel.eval_start
    readings = (("rule", "E1_events", "rule", "mid", 1, ""),
                ("no_volume", "E3_events_no_volume", "no_volume", "mid", 1, ""),
                ("upper_bound", "E4_events_upper_bound_lag0", "rule", "mid", 0, UPPER_BOUND_NOTE),
                ("large", "E5_events_large_band", "large", "large", 1, ""))
    for name, hyp, table, band, entry_day, note in readings:
        got = rule.event_returns(panel, qualified[table], base[band]["ret"], HORIZONS, by_rule,
                                 entry_day)
        out["events"][name] = got[(got["available"] >= first).to_numpy()].reset_index(drop=True)
        registry_note = "per-event reading, no book: mean return per event against the " \
                        "universe, no Sharpe ratio"
        if panel.kind != "synthetic":
            registry.record_run(info(hyp, {**whole, "reading": name}, other_purpose, note),
                                panel.dataset, window, None, registry_note)
    return out


def save_paths(folder: Path, label: str, name: str, result) -> None:
    """Daily columns of one book as parquet (a grid: every cell and the average); for books
    of orders also the trades."""
    folder.mkdir(parents=True, exist_ok=True)
    if isinstance(result, engine.GridResult):
        paths = {engine.combo_key(c): r for c, r in zip(result.cells, result.results, strict=True)}
        paths["average"] = result.average
    else:
        paths = {name: result}
    pd.concat({k: r.daily for k, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_{name}_daily.parquet")
    trades = {k: r.trades for k, r in paths.items() if hasattr(r, "trades")}
    if trades:
        pd.concat(trades, names=["cell"]).reset_index(level=0).to_parquet(
            folder / f"{label}_{name}_trades.parquet")


def save_lists(folder: Path, label: str, books: dict) -> None:
    """The event lists and the universe path (private)."""
    folder.mkdir(parents=True, exist_ok=True)
    books["features"].to_parquet(folder / f"{label}_features.parquet")
    for name, table in books["events"].items():
        table.to_parquet(folder / f"{label}_events_{name}.parquet")
    for band, table in books["universe"].items():
        table.to_parquet(folder / f"{label}_universe_{band}.parquet")
    refused = pd.concat({f"{n}|{h}": t for (n, h), t in books["refused"].items()},
                        names=["book"]).reset_index(level=0)
    refused.to_parquet(folder / f"{label}_refused.parquet")


# ------------------------------------------------------------------------------- statistics
def cagr(returns: pd.Series, ppy: int) -> float:
    """Compound return a year of a path of simple returns."""
    return float(np.prod(1.0 + returns.to_numpy()) ** (ppy / len(returns)) - 1.0)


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
        "mean_exposure": float(daily["exposure"].mean()),
        "first": daily.index[0], "last": daily.index[-1], "n": len(daily),
    }


def at_double_cost(daily: pd.DataFrame) -> pd.DataFrame:
    return daily.assign(net=daily["net_2x"], excess=daily["excess_2x"])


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
        "share_of_draws_not_above": gap["p_le_zero"],
        "cagr_difference": cagr(y["net"], ppy) - cagr(x["net"], ppy),
        "mean_return_difference_a_year": mean["mean_ann"], "t_mean_difference": mean["t"],
        "tracking_error": float(spread.std(ddof=1) * np.sqrt(ppy)),
        "correlation": float(np.corrcoef(y["net"], x["net"])[0, 1]),
        "alpha_a_year": fit["alpha_ann"], "t_alpha": fit["t_alpha"], "p_alpha": fit["p_alpha"],
        "beta": fit["betas"][name], "r2": fit["r2"],
    }


def against_rule(daily: pd.DataFrame, average: pd.DataFrame, ppy: int) -> dict:
    """A variant against the rule's grid average; "identical" where nothing differs."""
    if np.allclose(daily["net"].to_numpy(), average["net"].to_numpy(), rtol=0, atol=1e-14):
        return {"identical_to_the_rule": True}
    return versus(daily, average, "rule", ppy)


def factor_block(daily: pd.DataFrame, factors: pd.DataFrame | None, ppy: int) -> dict:
    """Newey-West alpha against the pre-registered factors, on the days that have them."""
    if factors is None or factors.empty:
        return {"error": "no factor data"}
    x = factors.reindex(daily.index).dropna()
    fit = stats.newey_west_alpha(daily["excess"].loc[x.index], x, ppy=ppy)
    return {"alpha_a_year": fit["alpha_ann"], "t_alpha": fit["t_alpha"], "p_alpha": fit["p_alpha"],
            "betas": fit["betas"], "r2": fit["r2"], "n": fit["n_obs"],
            "days_without_factors": int(len(daily) - len(x))}


def events_block(table: pd.DataFrame) -> dict:
    """Mean return per event over each horizon, the universe's and the difference with a
    t-statistic clustered by the week of day 0."""
    by_year = table.groupby(pd.DatetimeIndex(table["available"]).year).size()
    out = {"events": len(table), "events_a_year": {int(y): int(n) for y, n in by_year.items()}}
    for h in HORIZONS:
        got = rule.cluster_mean(table[f"x{h}"], table["week"])
        out[f"sessions_{h}"] = {
            "mean_over_universe": got["mean"], "t_clustered": got["t"], "se": got["se"],
            "n": got["n"], "weeks": got["clusters"], "median": got.get("median"),
            "share_positive": got.get("share_positive"),
            "mean_event_return": float(table[f"r{h}"].mean()),
            "mean_universe_return": float(table.loc[table[f"x{h}"].notna(), f"b{h}"].mean())}
    out["horizons_with_a_positive_mean"] = sum(
        out[f"sessions_{h}"]["mean_over_universe"] > 0 for h in HORIZONS)
    return out


def trades_block(grid, books: dict, name: str, ppy: int) -> list[dict]:
    """Per cell: orders offered, taken and refused, slots filled, turnover, and how much of the
    sum of the trade returns the best ten trades supply."""
    out = []
    for cell, result in zip(grid.cells, grid.results, strict=True):
        hold = cell["hold"]
        trades, daily = result.trades, result.daily
        refused = books["refused"][(name, hold)]
        years = len(daily) / ppy
        ret = trades["ret"].sort_values(ascending=False)
        total = float(ret.sum())
        out.append({
            "hold": hold, "sharpe": stats.sharpe(daily["excess"], ppy)["sharpe"],
            "sharpe_double_cost": stats.sharpe(daily["excess_2x"], ppy)["sharpe"],
            "cagr": cagr(daily["net"], ppy),
            "orders_offered": len(books["offered"][(name, hold)]),
            "refused": refused["reason"].value_counts().to_dict(),
            "trades": len(trades), "trades_a_year": len(trades) / years,
            "mean_slots_filled": float(daily["n_pos"].mean()),
            "share_of_days_full": float((daily["n_pos"] >= rule.SLOTS).mean()),
            "mean_exposure": float(daily["exposure"].mean()),
            "turnover_a_year": float(daily["turnover"].sum() / years),
            "cost_a_year": float(daily["cost"].sum() / years),
            "mean_trade_return": float(ret.mean()) if len(ret) else None,
            "share_of_trades_positive": float((ret > 0).mean()) if len(ret) else None,
            "sum_of_trade_returns": total,
            "best_ten_share_of_sum": float(ret.head(10).sum() / total) if total else None,
            "mean_trade_return_without_best_ten": float(ret.iloc[10:].mean())
            if len(ret) > 10 else None,
            "stopped": int((trades["exit_reason"] == "delisted").sum()),
            "stops_per_position": float((trades["exit_reason"] == "delisted").mean())
            if len(trades) else None,
            "engine_refused": result.diagnostics.get("n_rejected_orders", 0),
            "missing_price_days": result.diagnostics.get("n_missing_prices", 0),
            "delayed_exits": result.diagnostics.get("n_delayed_exits", 0),
        })
    return out


def cost_block(grid, baseline, ppy: int) -> dict:
    """The grid average at 5, 15 and 30 bp a side against the baseline (which pays no cost)."""
    out = {}
    base = baseline.average.daily["net"]
    for label, mult in (("5bp", 1 / 3), ("15bp", 1.0), ("30bp", 2.0)):
        net = sum(r.at_cost(mult) for r in grid.results) / len(grid.results)
        gap = stats.mean_t(net - base, ppy=ppy)
        out[label] = {"cagr": cagr(net, ppy), "cagr_baseline": cagr(base, ppy),
                      "mean_return_over_baseline_a_year": gap["mean_ann"], "t": gap["t"]}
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


def statistics(books: dict, panel, pre=None) -> dict:
    """All numbers of one evaluation window. ``pre``: the pre-registration, where the tier inputs
    of the bench are wanted (development)."""
    ppy = panel.ppy
    grid, baseline = books["cells"], books["baseline"]
    average, base = grid.average.daily, baseline.average.daily
    factors = panel.extra.get("factors")
    out: dict = {"window": [average.index[0], average.index[-1]], "n": len(average), "ppy": ppy,
                 "settings": grid.results[0].diagnostics["settings"], "errors": []}
    attempt(out, "headline_grid_average", lambda: path_block(average, ppy))
    attempt(out, "baseline_grid_average", lambda: path_block(base, ppy))
    attempt(out, "average_against_baseline", lambda: versus(average, base, "baseline", ppy))
    attempt(out, "average_against_baseline_double_cost",
            lambda: versus(at_double_cost(average), base, "baseline", ppy))
    attempt(out, "costs", lambda: cost_block(grid, baseline, ppy))
    attempt(out, "falsifier_2_not_above_baseline_at_double_cost",
            lambda: not out["costs"]["30bp"]["mean_return_over_baseline_a_year"] > 0)
    for name in ("spy", "iwm"):
        attempt(out, f"average_against_{name}_at_exposure", lambda n=name: versus(
            average, books[f"{n}_at_exposure"].average.daily, n, ppy))
        attempt(out, name, lambda n=name: path_block(books[n].daily, ppy))
        attempt(out, f"average_against_{name}", lambda n=name: versus(
            average, books[n].daily, n, ppy))
    attempt(out, "alpha_factors", lambda: factor_block(average, factors, ppy))
    attempt(out, "cells", lambda: trades_block(grid, books, "cells", ppy))
    attempt(out, "cells_positive_share", lambda: validate.plateau_share(
        [c["sharpe"] for c in out["cells"]]))
    attempt(out, "events", lambda: {k: events_block(v) for k, v in books["events"].items()})
    attempt(out, "falsifier_1_fewer_than_two_horizons_positive",
            lambda: out["events"]["rule"]["horizons_with_a_positive_mean"] < 2)
    for name in ("no_volume", "upper_bound", "all_zero", "all_haircut", "whole_shares"):
        if name not in books:
            continue
        attempt(out, name, lambda n=name: {
            "average": path_block(books[n].average.daily, ppy),
            "against_the_rule": against_rule(books[n].average.daily, average, ppy),
            "cells": trades_block(books[n], books, n, ppy)})
    attempt(out, "universe", lambda: {
        band: {"mean_members": float(t.loc[average.index, "n"].mean()),
               "min_members": int(t.loc[average.index, "n"].min()),
               "cagr": cagr(t.loc[average.index, "ret"], ppy)}
        for band, t in books["universe"].items()})
    attempt(out, "qualifying_events_a_year", lambda: {
        name: {int(y): int(n) for y, n in table[table["qualifies"].to_numpy()].groupby(
            pd.DatetimeIndex(table.loc[table["qualifies"].to_numpy(), "available"]).year).size()
            .items()} for name, table in books["qualified"].items()})
    attempt(out, "years", lambda: {
        "rule": stats.year_table(average["excess"], ppy=ppy),
        "baseline": stats.year_table(base["excess"], ppy=ppy)})
    attempt(out, "without_best_10_days", lambda: stats.drop_best_days(average["excess"], ppy=ppy))
    attempt(out, "year_share", lambda: stats.year_share(average["excess"], ppy=ppy))
    attempt(out, "min_detectable_sharpe",
            lambda: stats.min_detectable_sharpe(average["excess"], ppy=ppy, seed=SEED))
    if pre is not None:
        bench = {"baseline": base["net"], "SPY": books["spy"].daily["net"]}
        attempt(out, "tier_inputs", lambda: asdict(tier.from_results(
            pre, validate.headline(pre, grid), grid, benchmark=bench, prior_confirmed=None,
            tradable_declared=None,
            factors=None if factors is None else factors.reindex(average.index))))
        attempt(out, "confirmatory_p", lambda: confirm.confirmatory_p(
            pre, validate.headline(pre, grid), benchmark=bench))
    return out


def summary_lines(name: str, out: dict) -> str:
    """A short print of the headline figures."""
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, {out['n']} "
             f"days; failed blocks: {out['errors']}"]
    for key in ("headline_grid_average", "baseline_grid_average", "spy"):
        p = out[key]
        if "error" not in p:
            lines.append(f"{key:22s} excess Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to "
                         f"{p['hi']:.3f}), double cost {p['sharpe_double_cost']:.3f}, compound "
                         f"{p['cagr']:.2%}, exposure {p['mean_exposure']:.2f}")
    for key in ("average_against_baseline", "average_against_baseline_double_cost"):
        d = out[key]
        if "error" not in d:
            lines.append(f"{key}: Sharpe {d['sharpe_difference']:.3f} ({d['lo']:.3f} to "
                         f"{d['hi']:.3f}), return {d['mean_return_difference_a_year']:.2%} a "
                         f"year (t {d['t_mean_difference']:.2f})")
    e = out.get("events", {}).get("rule", {})
    for h in HORIZONS:
        if f"sessions_{h}" in e:
            s = e[f"sessions_{h}"]
            lines.append(f"per event, {h} sessions: {s['mean_over_universe']:.2%} over the "
                         f"universe (t {s['t_clustered']:.2f}, n {s['n']})")
    for c in out.get("cells", []) if isinstance(out.get("cells"), list) else []:
        lines.append(f"hold {c['hold']}: Sharpe {c['sharpe']:.3f}, {c['trades_a_year']:.0f} "
                     f"trades a year, {c['mean_slots_filled']:.1f} slots filled, best ten "
                     f"{c['best_ten_share_of_sum']}")
    return "\n".join(lines)


# ------------------------------------------------------- made-up data (tests and --check runs)
def made_up_panel(n_stocks: int = 160, first: str = "2014-01-02", sessions: int = 900,
                  eval_after: int = 420, seed: int = 0, drift: float = 0.0):
    """A synthetic panel in the shape of :func:`data.build`: stocks ``SYN000``.. with quarterly
    releases, the index funds ``SYNSPY`` and ``SYNIWM``, one stock that stops (delisted). A
    positive ``drift`` adds that return a day for 20 sessions after a strong reaction."""
    rng = np.random.default_rng(seed)
    index = pd.bdate_range(first, periods=sessions)
    names = [f"SYN{k:03d}" for k in range(n_stocks)]
    market = rng.normal(0.0004, 0.008, sessions)
    ret = 0.9 * market[:, None] + rng.normal(0.0, 0.02, (sessions, n_stocks))
    volume = rng.lognormal(13.0, 0.3, (sessions, n_stocks))
    rows = []
    for j, name in enumerate(names):
        for day in range(40 + (j * 7) % 60, sessions - 2, 63):
            shock = rng.normal(0.0, 0.06)
            ret[day, j] += shock
            volume[day, j] *= 1.5 + 4.0 * rng.random()
            if drift and shock > 0.05:
                ret[day + 2:day + 22, j] += drift
            rows.append({"available": index[day], "cik": f"{j:010d}", "ticker": name,
                         "session": ["after_close", "pre_market", "market_hours"][day % 3],
                         "form": "8-K", "accession": f"A-{j}-{day}"})
    level = 20.0 * np.cumprod(1.0 + ret, axis=0)
    stopped = names[-1]
    level[sessions - 200:, -1] = np.nan
    volume[np.isnan(level)] = np.nan
    funds = np.column_stack([100.0 * np.cumprod(1.0 + market),
                             50.0 * np.cumprod(1.0 + 1.1 * market)])
    prices = pd.DataFrame(np.column_stack([funds, level]), index=index,
                          columns=["SYNSPY", "SYNIWM", *names])
    prices.index.name = "date"
    stock = pd.DataFrame(level, index=index, columns=names)
    stock.index.name = "date"
    rf = pd.Series(0.0001, index=index, name="rf")
    extra = {
        "raw": stock.copy(), "volume": pd.DataFrame(volume, index=index, columns=names),
        "dollar": stock * volume, "events": pd.DataFrame(rows),
        "mismatch": pd.DataFrame({"date": pd.Series([], dtype="datetime64[ns]"),
                                  "symbol": pd.Series([], dtype=object)}),
        "delisting": pd.DataFrame({"date": [index[sessions - 201]], "symbol": [stopped],
                                   "ret": [-0.55], "reason": ["other"]}),
    }
    for key in ("volume", "dollar"):
        extra[key].index.name = "date"
    return synthetic_panel(prices, rf, extra, eval_start=index[eval_after])
