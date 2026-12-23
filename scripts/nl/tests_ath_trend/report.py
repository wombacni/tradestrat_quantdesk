"""Probes, runs, saved paths and statistics of ath_trend, shared by run_dev.py, run_locked.py
and run_replication.py so that every stage produces the same numbers.

Books of the US panel (registry hypothesis id), the first for every cell ``stop_atr``:
    cells        H1                   the rule: 40 slots, bought and sold at the next close
    spy          C1_spy               SPY bought once
    spy_mix      C2_spy_at_exposure   SPY and T-bills at the book's mean exposure of the window
    equal        C3_equal_weight      all eligible members, monthly
    momentum     C4_momentum_12_1     the 40 eligible members with the highest 12-1 return
    tight        C5_tight_stop        the rule with a stop of 3 ranges
    placebo      C6_random_entry      ten draws a cell
    no_slots     C7_no_slots          the rule without slots, monthly, per cell
    open_fill    C8_next_open         the rule filled at the next open, per cell
    delisting_*  R_delisting          a held series that ends at 0% and at -100%, per cell
Foreign set: the same rule per country, pooled (one registry row per pooled book).
"""

from __future__ import annotations

import math
import subprocess
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
from bench import confirm, engine, events, probes, registry, series, stats, tier, validate
from bench.panel import synthetic_panel
from tests_earn_reaction.report import (  # noqa: F401  (shared helpers, imported not copied)
    against_rule,
    attempt,
    cagr,
    factor_block,
    path_block,
    rounded,
    versus,
    write_json,
)

from . import data, rule

CANDIDATE = "ath_trend"
ROOT = Path(__file__).resolve().parents[3]
SEED = 0
CFG = rule.CONFIG
SLOTS = rule.SLOTS
FROZEN_CODE = ("scripts/nl/tests_ath_trend", "config/research/ath_trend.yaml", "scripts/nl/bench")
PROBES = (("signal", {"what": "signal"}), ("priority", {"what": "priority"}),
          ("eligible", {"what": "eligible"}),
          ("stop_8", {"what": "stop", "stop_atr": 8}),
          ("stop_12", {"what": "stop", "stop_atr": 12}),
          ("stop_3", {"what": "stop", "stop_atr": 3}))
SURVIVORS = ("survivors only: before 2016 every series that can signal comes from the price "
             "store, which lacks the companies that later failed or were taken over")


# ----------------------------------------------------------------------------- places, files
def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def private_dir() -> Path:
    """Daily paths and trade lists: in the store of the main checkout, never in git."""
    return data.store_dir() / "nl_results" / CANDIDATE


def code_state() -> dict:
    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        if done.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout.strip()
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *FROZEN_CODE).splitlines()}


# ---------------------------------------------------------------------------------- probes
def probe_all(panel, cuts: int = 8, which=PROBES) -> list[dict]:
    """The look-ahead probe on every decision of the rule. Decisions only, no performance."""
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
    result.held = result.held.loc[:, (result.held != 0).any(axis=0)]
    return result


def stock_bps(pre) -> float:
    bps = pre.costs["bps"]
    return float(bps["*"] if isinstance(bps, dict) else bps)


def run_books(panel, pre, *, team: str, purpose: str, other_purpose: str, on_result=None,
              extras: bool = True, seeds: int | None = None) -> dict:
    """Every book of one evaluation window of the US panel, each with its registry row.
    ``extras=False`` leaves out the open-fill and delisting rows (quick runs on made-up data)."""
    index, cols = panel.prices.index, list(panel.prices.columns)
    market = rule.us_market(panel)
    prep = rule.prepare(market)
    costs = engine.Costs(**pre.costs)
    real = engine.costs_for(panel, costs)
    bps = real.array("bps", cols, np.ones(len(cols), dtype=bool))
    spread_day = real.financing_spread / panel.ppy
    start, end = engine.eval_window(index, panel.eval_start, panel.eval_end)
    days = index[start : end + 1]
    rf = panel.rf.to_numpy(float)
    bench = rule.fund(cols)
    stocks = [c for c in cols if c != bench]
    ohlc = {"close": panel.prices} | {
        k: panel.extra[k].reindex(index=index, columns=cols) for k in ("open", "high", "low")}
    cells = list(pre.grid["stop_atr"])
    whole = {"grid": dict(pre.grid)}
    head = float(CFG["delisting"]["headline"])
    seeds = int(CFG["comparisons"]["placebo_seeds"]) if seeds is None else seeds
    out: dict = {"prep": prep, "market": market, "days": days}

    def info(hyp: str, params: dict, why: str, note: str = "") -> engine.RunInfo:
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hyp, purpose=why,
                              params=params, note=note)

    def one(hyp: str, m: float, why: str, params: dict, *, mode: str = "rule", seed=None,
            quota=None, fill_open: bool = False, gone: float = head, note: str = ""):
        table = dict.fromkeys(stocks, gone)
        made = rule.walk(prep, m, rf=rf, bps=bps, start=start, end=end, mode=mode, seed=seed,
                         quota=quota, fill_open=fill_open, delisting=table,
                         spread_day=spread_day)
        got = events.run_events(
            panel, made.orders, costs, cash=pre.cash, ohlc=ohlc, max_positions=SLOTS,
            max_gross=CFG["book"]["max_gross"], missing="hold", delisting=table,
            info=info(hyp, params, why, note))
        got.walk = made
        gap = float(np.abs(got.daily["net"].to_numpy() - made.daily["net"].to_numpy()).max())
        got.walk_gap = {"largest_daily_difference": gap, "refused": len(got.rejected)}
        if len(got.rejected) or gap > 1e-9:      # recorded, not a stop: the row is written
            out.setdefault("walk_differs", []).append({"hypothesis": hyp, "params": params,
                                                       **got.walk_gap})
        return _light(got)

    def grid_of(name: str, hyp: str, why: str, note: str = "", **kw):
        results = [one(hyp, m, why, {"stop_atr": m, "book": name}, note=note, **kw)
                   for m in cells]
        grid = engine.collect([{"stop_atr": m} for m in cells], results,
                              info(hyp, {**whole, "book": name}, why, note))
        _light(grid.average)
        out[name] = grid
        if on_result:
            on_result(name, grid)
        return grid

    def as_series(name: str, hyp: str, frame: pd.DataFrame, params: dict, note: str):
        return series.run_series(
            panel, frame["pre"], cost=frame["cost"], exposure=frame["exposure"], lag=1,
            cash=pre.cash, basis="total", info=info(hyp, params, other_purpose), note=note)

    book = grid_of("cells", "H1", purpose)
    share = float(book.average.daily["exposure"].mean())
    fund = panel.prices[bench].pct_change(fill_method=None).reindex(days)
    first_cost = pd.Series(0.0, index=days)
    first_cost.iloc[0] = CFG["index_bps"] / 1e4
    out["spy"] = series.run_series(
        panel, fund, cost=first_cost, lag=1, cash=pre.cash, basis="total",
        info=info("C1_spy", {**whole, "book": "spy"}, other_purpose),
        note=f"{bench} bought once at {CFG['index_bps']} bp")
    out["spy_mix"] = series.run_series(
        panel, rule.at_exposure(fund, share, panel.rf.reindex(days)), lag=1, cash=pre.cash,
        basis="total", exposure=pd.Series(min(share, 1.0), index=days),
        info=info("C2_spy_at_exposure", {**whole, "book": "spy_mix"}, other_purpose),
        note=f"{bench} at the book's mean exposure of the window ({share:.4f}), rest in T-bills, "
             "reset daily, no cost; a yardstick known afterwards")
    rows = rule.month_end_rows(index, data.planned_calendar(index))
    gone = dict.fromkeys(stocks, head)
    comp = CFG["comparisons"]
    for name, hyp, targets in (
            ("equal", "C3_equal_weight", rule.equal_targets(prep, rows)),
            ("momentum", "C4_momentum_12_1",
             rule.momentum_targets(prep, rows, int(comp["momentum_names"])))):
        out[name] = _light(engine.run_weights(
            panel, rule.frame_of(targets, market), costs, cash=pre.cash, lag=1, missing="hold",
            delisting=gone, info=info(hyp, {**whole, "book": name}, other_purpose)))
        if on_result:
            on_result(name, out[name])
    tight = float(comp["tight_stop"])
    out["tight"] = one("C5_tight_stop", tight, other_purpose,
                       {**whole, "book": "tight", "stop": tight})
    if on_result:
        on_result("tight", out["tight"])
    out["placebo"] = {}
    for m, cell in zip(cells, book.results, strict=True):
        quota = cell.walk.candidates.to_numpy()
        draws = []
        for seed in range(seeds):
            got = one("C6_random_entry", m, other_purpose,
                      {"stop_atr": m, "book": "placebo", "seed": seed}, mode="placebo",
                      seed=seed, quota=quota)
            got.held = got.held.iloc[:, :0]
            draws.append(got)
        out["placebo"][m] = draws
    if on_result and seeds:
        on_result("placebo", out["placebo"])
    results = []
    for m in cells:
        targets, sells = rule.no_slot_targets(prep, m, rows, int(comp["no_slots_floor"]))
        frame = rule.simulate_targets(market, targets, rf=rf, bps=stock_bps(pre), start=start,
                                      end=end, sells=sells, delisting=head)
        got = as_series("no_slots", "C7_no_slots", frame, {"stop_atr": m, "book": "no_slots"},
                        "the rule without slots: every stock between a signal and its stop at "
                        "1/max(40, N), reset at month ends, stops sold daily; own day loop "
                        "(tests_ath_trend.rule.simulate_targets)")
        got.daily["turnover"] = frame["turnover"].to_numpy()
        got.daily["n_pos"] = frame["n_pos"].to_numpy()
        results.append(got)
    out["no_slots"] = engine.collect([{"stop_atr": m} for m in cells], results,
                                     info("C7_no_slots", {**whole, "book": "no_slots"},
                                          other_purpose))
    if on_result:
        on_result("no_slots", out["no_slots"])
    if extras:
        grid_of("open_fill", "C8_next_open", other_purpose, fill_open=True,
                note=f"bought and sold at the next open; reported from {comp['open_from']}")
        for value in CFG["delisting"]["beside"]:
            grid_of(f"delisting_{abs(int(round(value * 100)))}", "R_delisting", other_purpose,
                    gone=float(value), note=f"a held series that ends: {value:.0%}")
    return out


def save_paths(folder: Path, label: str, name: str, result) -> None:
    """Daily columns of one book as parquet (a grid: every cell and the average); for books of
    orders also the trades with the first stop and the entry price."""
    folder.mkdir(parents=True, exist_ok=True)
    if isinstance(result, dict):          # the placebo: {stop: [draws]}
        paths = {f"stop_atr={m}|seed={k}": r for m, draws in result.items()
                 for k, r in enumerate(draws)}
    elif isinstance(result, engine.GridResult):
        paths = {engine.combo_key(c): r for c, r in zip(result.cells, result.results, strict=True)}
        paths["average"] = result.average
    else:
        paths = {name: result}
    pd.concat({k: r.daily for k, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_{name}_daily.parquet")
    trades = {k: trade_table(r) for k, r in paths.items() if hasattr(r, "trades")}
    if trades:
        pd.concat(trades, names=["cell"]).reset_index(level=0).to_parquet(
            folder / f"{label}_{name}_trades.parquet")


# ------------------------------------------------------------------------------- statistics
def trade_table(result) -> pd.DataFrame:
    """The round trips with the first stop, the entry price and the result over initial risk."""
    table = result.trades.copy()
    made = getattr(result, "walk", None)
    if made is not None and len(table):
        table = table.merge(made.detail.drop(columns=["symbol", "entry_date"]), on="id",
                            how="left")
        with np.errstate(invalid="ignore", divide="ignore"):
            risk = 1.0 - table["first_stop"] / table["entry_price"]
            table["initial_risk"] = risk.where(risk > 0)
            table["result_over_risk"] = table["ret"] / table["initial_risk"]
    table["calendar_days"] = (pd.to_datetime(table["exit_date"])
                              - pd.to_datetime(table["entry_date"])).dt.days
    return table


def trade_block(result, ppy: int) -> dict:
    """Trades, holding period, winners, gain over loss, result over initial risk, the share of
    the sum of trade returns from the best 5% of trades, turnover and cost."""
    table, daily = trade_table(result), result.daily
    years = len(daily) / ppy
    ret = table["ret"].astype(float)
    if not len(ret):
        return {"trades": 0}
    win, loss = ret[ret > 0], ret[ret <= 0]
    best = ret.sort_values(ascending=False)
    k = max(1, math.ceil(0.05 * len(ret)))
    total = float(ret.sum())
    made = getattr(result, "walk", None)
    out = {
        "trades": len(ret), "trades_a_year": len(ret) / years,
        "still_open": int((table["exit_reason"] == "open").sum()),
        "ended_with_the_series": int((table["exit_reason"] == "delisted").sum()),
        "mean_calendar_days": float(table["calendar_days"].mean()),
        "median_calendar_days": float(table["calendar_days"].median()),
        "mean_calendar_days_winners": float(table.loc[ret > 0, "calendar_days"].mean()),
        "share_held_over_a_year": float((table["calendar_days"] > 365).mean()),
        "share_of_winners": float((ret > 0).mean()),
        "mean_trade_return": float(ret.mean()), "median_trade_return": float(ret.median()),
        "mean_gain": float(win.mean()) if len(win) else None,
        "mean_loss": float(loss.mean()) if len(loss) else None,
        "gain_over_loss": float(win.mean() / abs(loss.mean()))
        if len(win) and len(loss) and loss.mean() < 0 else None,
        "best_trade": float(ret.max()), "worst_trade": float(ret.min()),
        "best_5_percent_trades": k, "sum_of_trade_returns": total,
        "best_5_percent_share_of_sum": float(best.head(k).sum() / total) if total else None,
        "sum_without_best_5_percent": float(best.iloc[k:].sum()),
        "share_gaining_50_percent_or_more": float((ret >= 0.5).mean()),
        "mean_slots_filled": float(daily["n_pos"].mean()),
        "share_of_days_full": float((daily["n_pos"] >= SLOTS).mean()),
        "mean_exposure": float(daily["exposure"].mean()),
        "turnover_a_year": float(daily["turnover"].sum() / years),
        "cost_a_year": float(daily["cost"].sum() / years),
        "sharpe": stats.sharpe(daily["excess"], ppy)["sharpe"], "cagr": cagr(daily["net"], ppy),
    }
    if "result_over_risk" in table:
        r = table["result_over_risk"].dropna()
        out |= {"mean_result_over_risk": float(r.mean()) if len(r) else None,
                "mean_result_over_risk_winners": float(r[r > 0].mean()) if (r > 0).any() else None,
                "mean_result_over_risk_losers": float(r[r <= 0].mean()) if (r <= 0).any() else None,
                "share_losing_more_than_the_risk": float((r < -1).mean()) if len(r) else None,
                "mean_initial_risk": float(table["initial_risk"].mean()),
                "entries_at_or_below_the_first_stop": int(table["initial_risk"].isna().sum())}
    if made is not None:
        inside = made.detail[pd.to_datetime(made.detail["entry_date"]) >= daily.index[0]]
        slot = CFG["book"]["capital"] / SLOTS
        out |= {"signals_of_names_not_held": int(made.candidates.reindex(daily.index).sum()),
                "signals_without_a_slot": made.lapsed,
                "refused_by_the_engine": made.rejected["reason"].value_counts().to_dict(),
                "entries": len(inside),
                "entries_whose_slot_buys_no_whole_share": int(
                    (inside["raw_at_signal"] > slot).sum())}
    return out


def window_block(daily: pd.DataFrame, others: dict[str, pd.DataFrame], year: int) -> dict | None:
    """Compound return of one calendar year: the book, its mean exposure, and the comparisons."""
    days = daily.index[daily.index.year == year]
    if len(days) < 200:
        return None
    total = lambda d: float(np.prod(1.0 + d.loc[days, "net"].to_numpy()) - 1.0)  # noqa: E731
    out = {"book": total(daily), "mean_exposure": float(daily.loc[days, "exposure"].mean()),
           "largest_loss_in_year": stats.drawdown(daily.loc[days, "net"])["depth"]}
    return out | {name: total(d) for name, d in others.items()}


def placebo_block(book, placebo: dict, ppy: int) -> dict:
    """Per cell: the cell's excess Sharpe and compound return against its random-entry draws
    (each draw by itself: pooling draws would flatter the placebo's Sharpe)."""
    rows, gaps = [], []
    for cell, result in zip(book.cells, book.results, strict=True):
        draws = placebo.get(cell["stop_atr"], [])
        if not draws:
            continue
        own = stats.sharpe(result.daily["excess"], ppy)["sharpe"]
        each = [stats.sharpe(d.daily["excess"], ppy)["sharpe"] for d in draws]
        growth = [cagr(d.daily["net"], ppy) for d in draws]
        gaps.append(own - float(np.mean(each)))
        rows.append({"stop_atr": cell["stop_atr"], "sharpe": own, "draw_sharpes": each,
                     "mean_draw_sharpe": float(np.mean(each)), "difference": gaps[-1],
                     "draws_beaten": int(sum(own > s for s in each)), "draws": len(each),
                     "cagr": cagr(result.daily["net"], ppy),
                     "mean_draw_cagr": float(np.mean(growth)),
                     "mean_draw_exposure": float(np.mean([d.daily["exposure"].mean()
                                                          for d in draws])),
                     "mean_draw_trades": float(np.mean([len(d.trades) for d in draws]))})
    if not rows:
        return {"cells": []}
    pooled = sum(d.daily[["net", "excess"]] for draws in placebo.values() for d in draws) \
        / sum(len(draws) for draws in placebo.values())
    paired = stats.bootstrap_sharpe_diff(book.average.daily["excess"], pooled["excess"],
                                         n_boot=5000, seed=SEED, ppy=ppy)
    return {"cells": rows, "mean_difference": float(np.mean(gaps)),
            "falsifier_3_not_positive": not float(np.mean(gaps)) > 0,
            "against_all_draws_pooled": {
                "note": "the pooled draws are one diversified account: its Sharpe is flattered",
                "sharpe_difference": paired["diff"], "lo": paired["lo"], "hi": paired["hi"],
                "cagr_difference": cagr(book.average.daily["net"], ppy) - cagr(pooled["net"], ppy)}}


def statistics(books: dict, panel, pre=None) -> dict:
    """All numbers of one evaluation window. ``pre``: the pre-registration, where the tier inputs
    of the bench are wanted (development)."""
    ppy = panel.ppy
    grid = books["cells"]
    average = grid.average.daily
    spy, mix = books["spy"].daily, books["spy_mix"].daily
    factors = panel.extra.get("factors")
    out: dict = {"window": [average.index[0], average.index[-1]], "n": len(average), "ppy": ppy,
                 "settings": grid.results[0].diagnostics["settings"], "errors": [],
                 "engine_runs_that_differ_from_the_walk": books.get("walk_differs", [])}
    attempt(out, "headline_grid_average", lambda: path_block(average, ppy))
    split = pd.Timestamp(CFG["development_split"])
    if average.index[0] < split < average.index[-1]:
        attempt(out, "headline_before_2016_survivors_only", lambda: path_block(
            average[average.index < split], ppy) | {"note": SURVIVORS})
        attempt(out, "headline_from_2016", lambda: path_block(
            average[average.index >= split], ppy))
        for key, d in (("spy_before_2016", spy[spy.index < split]),
                       ("spy_from_2016", spy[spy.index >= split])):
            attempt(out, key, lambda d=d: path_block(d, ppy))
    attempt(out, "time_invested", lambda: {
        "mean_exposure": float(average["exposure"].mean()),
        "share_of_days_above_half": float((average["exposure"] > 0.5).mean()),
        "share_of_days_below_a_fifth": float((average["exposure"] < 0.2).mean()),
        "mean_positions": float(average["n_pos"].mean()),
        "turnover_a_year": float(average["turnover"].sum() * ppy / len(average)),
        "cost_a_year": float(average["cost"].sum() * ppy / len(average))})
    attempt(out, "spy", lambda: path_block(spy, ppy))
    attempt(out, "against_spy", lambda: versus(average, spy, "SPY", ppy))
    attempt(out, "spy_at_exposure", lambda: path_block(mix, ppy))
    attempt(out, "against_spy_at_exposure", lambda: versus(average, mix, "SPY", ppy))
    attempt(out, "falsifier_1", lambda: {
        "cagr_minus_spy_at_exposure": out["against_spy_at_exposure"]["cagr_difference"],
        "sharpe_minus_spy": out["against_spy"]["sharpe_difference"],
        "met_not_above": not (out["against_spy_at_exposure"]["cagr_difference"] > 0
                              and out["against_spy"]["sharpe_difference"] > 0)})
    for name in ("equal", "momentum", "tight"):
        attempt(out, name, lambda n=name: path_block(books[n].daily, ppy))
        attempt(out, f"against_{name}", lambda n=name: versus(average, books[n].daily, n, ppy))
    attempt(out, "cells", lambda: [{"stop_atr": c["stop_atr"]} | trade_block(r, ppy)
                                   for c, r in zip(grid.cells, grid.results, strict=True)])
    attempt(out, "tight_trades", lambda: trade_block(books["tight"], ppy))
    attempt(out, "falsifier_2", lambda: (lambda own, other: {
        "mean_cell_sharpe": own, "tight_stop_sharpe": other, "difference": own - other,
        "met_not_above": not own > other})(
        float(np.mean([c["sharpe"] for c in out["cells"]])), out["tight"]["sharpe"]))
    attempt(out, "random_entry", lambda: placebo_block(grid, books.get("placebo", {}), ppy))
    attempt(out, "no_slots", lambda: {
        "average": path_block(books["no_slots"].average.daily, ppy),
        "against_the_rule": versus(books["no_slots"].average.daily, average, "rule", ppy),
        "against_spy": versus(books["no_slots"].average.daily, spy, "SPY", ppy),
        "mean_positions": float(books["no_slots"].average.daily["n_pos"].mean()),
        "turnover_a_year": float(books["no_slots"].average.daily["turnover"].sum()
                                 * ppy / len(average)),
        "cells": [{"stop_atr": c["stop_atr"],
                   "sharpe": stats.sharpe(r.daily["excess"], ppy)["sharpe"],
                   "cagr": cagr(r.daily["net"], ppy),
                   "mean_exposure": float(r.daily["exposure"].mean())}
                  for c, r in zip(books["no_slots"].cells, books["no_slots"].results,
                                  strict=True)]})
    if "open_fill" in books:
        since = pd.Timestamp(CFG["comparisons"]["open_from"])
        late = books["open_fill"].average.daily
        late, same = late[late.index >= since], average[average.index >= since]
        if len(late) > 60:
            attempt(out, "next_open_fills", lambda: {
                "from": late.index[0], "average": path_block(late, ppy),
                "rule_same_days": path_block(same, ppy),
                "against_the_rule": versus(late, same, "rule", ppy)})
    for name in [k for k in books if k.startswith("delisting_")]:
        attempt(out, name, lambda n=name: {
            "average": path_block(books[n].average.daily, ppy),
            "against_the_rule": against_rule(books[n].average.daily, average, ppy)})
    attempt(out, "cells_positive_share", lambda: validate.plateau_share(
        [c["sharpe"] for c in out["cells"]]))
    attempt(out, "alpha_factors", lambda: factor_block(average, factors, ppy))
    others = {"spy": spy, "spy_at_exposure": mix, "equal": books["equal"].daily,
              "momentum": books["momentum"].daily, "tight": books["tight"].daily,
              "no_slots": books["no_slots"].average.daily}
    def shown(year: int):
        got = window_block(average, others, year)
        if got is None:
            return "not in the window"
        return got | ({"note": SURVIVORS} if year < split.year else {})
    attempt(out, "years_shown", lambda: {str(y): shown(y) for y in CFG["years_shown"]})
    attempt(out, "years", lambda: {"rule": stats.year_table(average["excess"], ppy=ppy),
                                   "spy": stats.year_table(spy["excess"], ppy=ppy)})
    attempt(out, "without_best_10_days", lambda: stats.drop_best_days(average["excess"], ppy=ppy))
    attempt(out, "year_share", lambda: stats.year_share(average["excess"], ppy=ppy))
    attempt(out, "min_detectable_sharpe",
            lambda: stats.min_detectable_sharpe(average["excess"], ppy=ppy, seed=SEED))
    if pre is not None:
        bench = books["spy"].daily["net"]
        attempt(out, "tier_inputs", lambda: asdict(tier.from_results(
            pre, validate.headline(pre, grid), grid, benchmark=bench, prior_confirmed=None,
            tradable_declared=None,
            factors=None if factors is None else factors.reindex(average.index))))
        attempt(out, "confirmatory_p", lambda: confirm.confirmatory_p(
            pre, validate.headline(pre, grid), benchmark=bench))
    return out


def summary_lines(name: str, out: dict) -> str:
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, {out['n']} "
             f"days; failed blocks: {out['errors']}"]
    for key in ("headline_grid_average", "headline_before_2016_survivors_only",
                "headline_from_2016", "spy", "spy_at_exposure", "equal", "momentum", "tight"):
        p = out.get(key)
        if isinstance(p, dict) and "error" not in p:
            lines.append(f"{key:38s} Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to {p['hi']:.3f}), "
                         f"compound {p['cagr']:.2%}, largest loss {p['largest_loss']:.1%}, "
                         f"exposure {p['mean_exposure']:.2f}")
    for key in ("against_spy", "against_spy_at_exposure", "against_momentum", "against_tight"):
        d = out.get(key)
        if isinstance(d, dict) and "error" not in d:
            lines.append(f"{key}: Sharpe {d['sharpe_difference']:+.3f} ({d['lo']:.3f} to "
                         f"{d['hi']:.3f}), compound {d['cagr_difference']:+.2%}")
    for c in out.get("cells", []) if isinstance(out.get("cells"), list) else []:
        if c.get("trades"):
            lines.append(
                f"stop {c['stop_atr']}: Sharpe {c['sharpe']:.3f}, {c['trades']} trades, "
                f"{c['mean_calendar_days']:.0f} days, winners {c['share_of_winners']:.1%}, gain/"
                f"loss {c['gain_over_loss']}, best 5% share {c['best_5_percent_share_of_sum']}")
    for key in ("falsifier_1", "falsifier_2"):
        lines.append(f"{key}: {out.get(key)}")
    r = out.get("random_entry", {})
    lines.append(f"random entry: mean difference {r.get('mean_difference')}, "
                 f"falsifier 3 met {r.get('falsifier_3_not_positive')}")
    return "\n".join(lines)


# ------------------------------------------------------------------------- the foreign set
def country_market(panel, code: str) -> tuple[rule.Market, np.ndarray, np.ndarray]:
    """(the country's market on its own sessions, its cash return per session, the rows that
    are month ends)."""
    country = panel.extra["country"]
    cols = [c for c in panel.prices.columns if country.get(c) == code]
    own = panel.extra["session"][code].reindex(panel.prices.index).fillna(False).to_numpy(bool)
    days = panel.prices.index[own]
    frame = lambda t: t.reindex(index=days, columns=cols)  # noqa: E731
    market = rule.Market(
        days=days, names=cols, close=frame(panel.prices).to_numpy(float),
        high=frame(panel.extra["high"]).to_numpy(float),
        low=frame(panel.extra["low"]).to_numpy(float),
        open=frame(panel.extra["open"]).to_numpy(float), raw=None,
        member=frame(panel.extra["member"]).fillna(False).to_numpy(bool),
        carried=np.zeros(len(cols), dtype=bool))
    cash = panel.extra["cash"][code].reindex(days).fillna(0.0).to_numpy(float)
    ends = np.flatnonzero(panel.extra["month_end"][code].reindex(days).fillna(False)
                          .to_numpy(bool))
    return market, cash, ends


def pool(parts: dict[str, pd.DataFrame], days: pd.DatetimeIndex) -> pd.DataFrame:
    """The mean over countries of the daily returns above the local cash rate; a closed market
    returns 0 and keeps its exposure."""
    cols = {}
    for key in ("pre", "cost", "turnover", "exposure", "n_pos"):
        wide = {}
        for code, d in parts.items():
            value = d["pre"] - d["rf"] if key == "pre" else d[key]
            value = value.reindex(days)
            wide[code] = value.ffill().fillna(0.0) if key in ("exposure", "n_pos") \
                else value.fillna(0.0)
        table = pd.DataFrame(wide)
        cols[key] = table.sum(axis=1) if key == "n_pos" else table.mean(axis=1)
    return pd.DataFrame(cols, index=days)


def run_foreign(panel, pre, *, team: str, purpose: str, seeds: int | None = None) -> dict:
    """The foreign set: per country the same rule on its own sessions (8 slots, no price floor,
    10 bp a side, local call money), pooled as the mean of the five daily excess returns. One
    registry row per pooled book (the country parts are saved beside it, not registered)."""
    fgn = CFG["foreign"]
    cells = list(panel.grid["stop_atr"]) if panel.grid else list(pre.grid["stop_atr"])
    whole = {"grid": {"stop_atr": cells}}
    days = panel.prices.index[panel.prices.index >= panel.eval_start]
    seeds = int(CFG["comparisons"]["placebo_seeds"]) if seeds is None else seeds
    slots, bps, gone = int(fgn["slots"]), float(fgn["bps"]), float(fgn["delisting"])
    setup = {}
    for code in fgn["countries"]:
        market, cash, ends = country_market(panel, code)
        if not len(market.names):
            continue
        prep = rule.prepare(market, min_raw=None)
        start = int(market.days.searchsorted(panel.eval_start))
        setup[code] = (market, prep, cash, ends, start, len(market.days) - 1)
    out: dict = {"parts": {}, "trades": {}, "days": days}

    def info(hyp: str, params: dict) -> engine.RunInfo:
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hyp, purpose=purpose,
                              params=params)

    def register(name: str, hyp: str, parts: dict, params: dict, note: str):
        frame = pool(parts, days)
        got = series.run_series(panel, frame["pre"], cost=frame["cost"],
                                exposure=frame["exposure"], lag=1, cash="tbill", basis="excess",
                                info=info(hyp, params), note=note)
        got.daily["turnover"], got.daily["n_pos"] = frame["turnover"], frame["n_pos"]
        out["parts"][name] = parts
        return got

    def slot_book(name: str, hyp: str, m: float, params: dict, mode: str = "rule", seed=None,
                  quotas: dict | None = None):
        parts, trades, quota = {}, [], {}
        for code, (market, prep, cash, _, start, end) in setup.items():
            made = rule.walk(prep, m, rf=cash, bps=bps, start=start, end=end, slots=slots,
                             mode=mode, seed=seed, delisting=dict.fromkeys(market.names, gone),
                             quota=None if quotas is None else quotas[code])
            parts[code], quota[code] = made.daily, made.candidates.to_numpy()
            result = type("Part", (), {"trades": made.trades, "walk": made, "daily": made.daily})
            trades.append(trade_table(result).assign(country=code))
        got = register(name, hyp, parts, params,
                       "mean over five countries of the rule's daily return above local call "
                       "money (own day loop of bench.events per country; closed market 0)")
        got.trades = pd.concat(trades, ignore_index=True)
        got.quota = quota
        return got

    def monthly(name: str, hyp: str, kind: str):
        parts = {}
        for code, (market, prep, cash, ends, start, end) in setup.items():
            targets = rule.equal_targets(prep, ends) if kind == "equal" \
                else rule.momentum_targets(prep, ends, int(fgn["momentum_names"]))
            parts[code] = rule.simulate_targets(market, targets, rf=cash, bps=bps, start=start,
                                                end=end, delisting=gone)
        return register(name, hyp, parts, {**whole, "book": name},
                        f"{kind} book per country, monthly, pooled as the rule")

    results = [slot_book(f"cells_{m}", "H1", m, {"stop_atr": m, "book": "cells"}) for m in cells]
    out["cells"] = engine.collect([{"stop_atr": m} for m in cells], results,
                                  info("H1", {**whole, "book": "cells"}))
    out["equal"] = monthly("equal", "C3_equal_weight", "equal")
    out["momentum"] = monthly("momentum", "C4_momentum_12_1", "momentum")
    tight = float(CFG["comparisons"]["tight_stop"])
    out["tight"] = slot_book("tight", "C5_tight_stop", tight,
                             {**whole, "book": "tight", "stop": tight})
    out["placebo"] = {
        m: [slot_book(f"placebo_{m}_{seed}", "C6_random_entry", m,
                      {"stop_atr": m, "book": "placebo", "seed": seed}, mode="placebo",
                      seed=seed, quotas=cell.quota) for seed in range(seeds)]
        for m, cell in zip(cells, results, strict=True)}
    return out


def foreign_trades(result, ppy: int) -> dict:
    """The trade readings of a pooled foreign book (per-country trades put together)."""
    stand_in = type("Pooled", (), {"trades": result.trades.drop(
        columns=[c for c in ("first_stop", "entry_price", "breach_date", "raw_at_signal",
                             "signal_date", "initial_risk", "result_over_risk", "calendar_days",
                             "country") if c in result.trades]), "daily": result.daily})
    out = trade_block(stand_in, ppy)
    if "result_over_risk" in result.trades and len(result.trades):
        out["mean_result_over_risk"] = float(result.trades["result_over_risk"].mean())
    for key in ("mean_slots_filled", "share_of_days_full"):
        out.pop(key, None)
    return out


def foreign_statistics(books: dict, panel) -> dict:
    """The numbers of the foreign set and its falsifier (the fourth of the pre-registration)."""
    ppy = panel.ppy
    grid = books["cells"]
    average = grid.average.daily
    out: dict = {"window": [average.index[0], average.index[-1]], "n": len(average), "ppy": ppy,
                 "errors": [], "note": "a panel of survivors: it can falsify, it cannot confirm"}
    attempt(out, "headline_grid_average", lambda: path_block(average, ppy))
    share = float(average["exposure"].mean())
    equal = books["equal"].daily
    held = equal.copy()
    for key in ("net", "net_2x"):
        held[key] = min(share, 1.0) * (equal[key] - equal["rf"]) + equal["rf"]
    held["excess"], held["excess_2x"] = held["net"] - held["rf"], held["net_2x"] - held["rf"]
    held["exposure"] = min(share, 1.0)
    for name in ("equal", "momentum", "tight"):
        attempt(out, name, lambda n=name: path_block(books[n].daily, ppy))
        attempt(out, f"against_{name}", lambda n=name: versus(average, books[n].daily, n, ppy))
    attempt(out, "equal_at_exposure", lambda: path_block(held, ppy))
    attempt(out, "against_equal_at_exposure", lambda: versus(average, held, "equal", ppy))
    attempt(out, "cells", lambda: [{"stop_atr": c["stop_atr"]} | foreign_trades(r, ppy)
                                   for c, r in zip(grid.cells, grid.results, strict=True)])
    attempt(out, "tight_trades", lambda: foreign_trades(books["tight"], ppy))
    attempt(out, "second_comparison", lambda: (lambda own, other: {
        "mean_cell_sharpe": own, "tight_stop_sharpe": other, "difference": own - other,
        "fails": not own > other})(
        float(np.mean([c["sharpe"] for c in out["cells"]])), out["tight"]["sharpe"]))
    attempt(out, "random_entry", lambda: placebo_block(grid, books["placebo"], ppy))
    attempt(out, "falsifier_4", lambda: {
        "cagr_minus_equal_at_exposure": out["against_equal_at_exposure"]["cagr_difference"],
        "second_comparison_fails": out["second_comparison"]["fails"],
        "third_comparison_fails": out["random_entry"]["falsifier_3_not_positive"],
        "met": bool(not out["against_equal_at_exposure"]["cagr_difference"] > 0
                    or out["second_comparison"]["fails"]
                    or out["random_entry"]["falsifier_3_not_positive"])})
    attempt(out, "countries", lambda: {
        code: {"cagr": cagr(d["net"], ppy), "mean_exposure": float(d["exposure"].mean()),
               "sharpe": stats.sharpe(d["excess"], ppy)["sharpe"], "sessions": len(d)}
        for code, d in books["parts"][f"cells_{grid.cells[1]['stop_atr']}"].items()})
    attempt(out, "years", lambda: stats.year_table(average["excess"], ppy=ppy))
    return out


# ------------------------------------------------------- made-up data (tests and --check runs)
def made_up_panel(n_stocks: int = 60, first: str = "2010-01-04", sessions: int = 1900,
                  eval_after: int = 1300, seed: int = 0, trend: float = 0.0):
    """A synthetic panel in the shape of :func:`data.fetch`: stocks ``SYN000``.. with bars, the
    index fund ``SYNSPY``, one stock that stops while it may be held. ``trend`` adds that daily
    return to every tenth stock (they make new highs and keep them)."""
    rng = np.random.default_rng(seed)
    index = pd.bdate_range(first, periods=sessions, name="date")
    names = [f"SYN{k:03d}" for k in range(n_stocks)]
    market = rng.normal(0.0004, 0.008, sessions)
    ret = 0.9 * market[:, None] + rng.normal(0.0, 0.015, (sessions, n_stocks))
    ret[:, ::10] += trend
    close = 30.0 * np.cumprod(1.0 + ret, axis=0)
    close[sessions - 150:, 0] = np.nan            # SYN000 stops (it trends: held when it ends)
    spread = np.abs(rng.normal(0.0, 0.008, (2, sessions, n_stocks)))
    start = close * (1.0 + rng.normal(0.0, 0.004, close.shape))
    high = np.maximum(close, start) * (1.0 + spread[0])
    low = np.minimum(close, start) * (1.0 - spread[1])
    frame = lambda t: pd.DataFrame(t, index=index, columns=names)  # noqa: E731
    prices = frame(close)
    prices["SYNSPY"] = 100.0 * np.cumprod(1.0 + market)
    member = frame(np.ones(close.shape, dtype=bool))
    member.iloc[:, -1] = False                     # one stock is never a member
    rf = pd.Series(0.0001, index=index, name="rf")
    extra = {"member": member, "close_raw": frame(close), "open": frame(start),
             "high": frame(high), "low": frame(low)}
    return synthetic_panel(prices, rf, extra, eval_start=index[eval_after])


def made_up_foreign(n_stocks: int = 14, sessions: int = 1900, eval_after: int = 1300,
                    seed: int = 1):
    """A synthetic panel in the shape of :func:`data.fetch_intl`: five countries with their own
    holidays, instruments ``SYN<country>:<k>``."""
    rng = np.random.default_rng(seed)
    index = pd.bdate_range("2010-01-04", periods=sessions, name="date")
    tables = {k: {} for k in ("close", "open", "high", "low", "member")}
    session, month_end, cash, country = {}, {}, {}, {}
    for n, code in enumerate(CFG["foreign"]["countries"]):
        open_ = np.ones(sessions, dtype=bool)
        open_[rng.choice(sessions, 40, replace=False)] = False
        own = index[open_]
        market = rng.normal(0.0004, 0.008, len(own))
        ret = 0.9 * market[:, None] + rng.normal(0.0, 0.015, (len(own), n_stocks))
        ret[:, ::5] += 0.0006
        close = 30.0 * np.cumprod(1.0 + ret, axis=0)
        first = close * (1.0 + rng.normal(0.0, 0.004, close.shape))
        gap = np.abs(rng.normal(0.0, 0.008, (2, *close.shape)))
        bars = {"close": close, "open": first, "high": np.maximum(close, first) * (1 + gap[0]),
                "low": np.minimum(close, first) * (1 - gap[1]),
                "member": np.ones(close.shape, dtype=bool)}
        for k in range(n_stocks):
            label = f"SYN{code}{data.SEP}{k}"
            country[label] = code
            for key, table in bars.items():
                fill = {"fill_value": False} if key == "member" else {}
                tables[key][label] = pd.Series(table[:, k], index=own).reindex(index, **fill)
        session[code] = pd.Series(open_, index=index)
        ends = rule.month_end_rows(index, own.append(pd.bdate_range(own[-1], periods=30)[1:]))
        month_end[code] = pd.Series(np.isin(np.arange(sessions), ends), index=index)
        cash[code] = pd.Series(0.00005 * (n + 1), index=index).where(open_)
    wide = {k: pd.DataFrame(v, index=index) for k, v in tables.items()}
    money = pd.DataFrame(cash, index=index)
    extra = {"open": wide["open"], "high": wide["high"], "low": wide["low"],
             "member": wide["member"], "session": pd.DataFrame(session, index=index),
             "month_end": pd.DataFrame(month_end, index=index), "cash": money,
             "country": pd.Series(country, name="country")}
    panel = synthetic_panel(wide["close"], money.mean(axis=1).fillna(0.0).rename("rf"), extra,
                            eval_start=index[eval_after])
    return panel
