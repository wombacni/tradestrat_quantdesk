"""Runs, saved files and statistics of ``pairs_vecm``, shared by ``run_dev.py`` and
``run_locked.py``.

Saved files (parquet and JSON), one folder per period under
``<store>/nl_results/pairs_vecm/<dev|locked|replication/etf_pairs>/`` (never committed):

``daily/<path>.parquet``          engine columns per day (``net`` after 5 bp a side and borrow,
                                  ``excess`` = net - rf); ``spy`` has net, excess, rf only
``held/<path>.parquet``           weights at the start of each day, netted per instrument
``contributions/<path>.parquet``  per instrument, evaluation window
``trades/<path>.parquet``         one row per pair trade (``grid_average``: all cells, column
                                  ``cell``; its money columns are of one cell's account)
``tables/<name>.parquet``         ``pairs`` and ``funnel`` (per cohort), ``cointegration``
                                  (Q17), ``distance_pairs``, ``distance_funnel``
``shares/average_*.parquet``, ``shares/average.json``   the whole-share run
``counts.json``                   readings (literal ``half``, stop of a flat pair), forced
                                  closes, prices missed
``meta.json``, ``diagnostics.json``, ``stats.json``

Path names: ``cell_e<entry>_<exit>_<stop>`` (twelve), ``grid_average``, ``distance``, ``spy``.
Every path is the run of ``bench.events`` (the ledger agrees to 1e-9, see ``diagnostics.json``,
key ``pairs``).
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pandas as pd
from bench import confirm, engine, registry, shares, stats, tier, validate

from quantdesk.validation import combo_key, json_safe
from tests_pairs_vecm import data, distance, select_pairs, simulate, vecstats
from tests_pairs_vecm import rule as decide
from tests_pairs_vecm.rule import RULE

TEAM = "T7"
CANDIDATE = select_pairs.CANDIDATE
N_BOOT = 2000
LOW_COST = 0.4          # 2 bp of 5 bp (Q18: same trades, cost scaled)
AVERAGE = "grid_average"


def results_root() -> Path:
    return select_pairs.results_root()


def cell_name(params: dict) -> str:
    return f"cell_e{params['entry']}_{params['exit']}_{params['stop']}"


def run_info(hypothesis: str, purpose: str, params: dict, note: str = "",
             team: str = TEAM) -> engine.RunInfo:
    return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                          purpose=purpose, params=params, note=note)


# ------------------------------------------------------------------------------- the runs
def _path(result, trades: pd.DataFrame) -> dict:
    held = result.held
    used = held.columns[(held != 0).any()]
    return {"daily": result.daily.rename_axis("date"),
            "held": held[used].astype("float32").rename_axis("date"),
            "contributions": result.contributions.rename("contribution"),
            "diagnostics": {k: v for k, v in result.diagnostics.items() if k != "settings"},
            "settings": result.diagnostics["settings"], "trades": trades}


def spy_path(panel) -> dict:
    """SPY total return on the evaluation days, no costs."""
    start, end = simulate.rows_of(panel)
    close = panel.prices[data.BENCH]
    days = panel.prices.index[start : end + 1]
    net, rf = (close / close.shift(1) - 1.0).loc[days], panel.rf.loc[days]
    if net.isna().any():
        raise ValueError("SPY has no price on an evaluation day")
    return {"daily": pd.DataFrame({"net": net, "excess": net - rf, "rf": rf}).rename_axis("date")}


def run_period(panel, pre, *, rule: dict | None = None, team: str = TEAM,
               purposes: tuple = ("dev", "robustness"), distance_book: bool = True,
               whole_shares: bool = True, cache: Path | None = None, keep=None) -> dict:
    """All runs of one period from one panel: the twelve cells and their average, the distance
    method, the counts and tables, the whole-share book. ``purposes``: registry purpose of the
    main runs and of the extras. ``keep(run)`` is called after every block, so that a failure
    later on does not lose what was computed (locked data is read once)."""
    rule = rule or RULE
    main, extra = purposes
    costs = engine.Costs(**pre.costs)
    grid_param = {"grid": {k: list(v) for k, v in pre.grid.items()}}
    out: dict = {"paths": {}, "tables": {}, "counts": {}, "shares": {}}

    def done():
        if keep is not None:
            keep(out)

    s, rows, selections, cohorts = simulate.prepare(panel, rule, cache)
    pairs, funnel = select_pairs.tables(s, selections)
    out["tables"] = {"pairs": pairs, "funnel": funnel}
    out["paths"]["spy"] = spy_path(panel)
    done()

    cells = validate.grid_cells(pre.grid)
    results, ledgers = [], []
    for params in cells:
        ledger = simulate.book(panel, cohorts, simulate.cell_of(params, rule), costs,
                               cash=pre.cash, rule=rule)
        result = simulate.through_bench(panel, ledger, costs, cash=pre.cash,
                                        info=run_info("pairs_vecm_grid", main, params, team=team))
        results.append(result)
        ledgers.append(ledger)
        out["paths"][cell_name(params)] = _path(result, ledger.trades)
        done()
    grid = engine.collect(cells, results)
    together = pd.concat([ledger.trades.assign(cell=cell_name(c))
                          for c, ledger in zip(cells, ledgers, strict=True)], ignore_index=True)
    out["paths"][AVERAGE] = _path(grid.average, together)
    if panel.kind != "synthetic":       # the average is looked at, so it has its own row
        engine.register_run(
            run_info("pairs_vecm_grid_average", main, grid_param,
                     note="average of the twelve cells (twelve equal sub-accounts)", team=team),
            panel.dataset, grid.average.daily.index, grid.average.daily["excess"].to_numpy(),
            panel.ppy)
    done()

    price = panel.prices.to_numpy(float)
    out["counts"] = {**reading_counts(cohorts, cells, price, rule),
                     **forced_closes(out["paths"], cells),
                     "missing_price_cases": price_cases(cohorts, cells, price, rule,
                                                        panel.prices.index)}
    out["tables"]["cointegration"] = stays_cointegrated(s, rows, selections, rule)
    done()

    if distance_book:
        _, _, chosen, books = distance.prepare(panel, rule)
        ledger = simulate.book(panel, books, distance.cell(rule), costs, cash=pre.cash, rule=rule)
        result = simulate.through_bench(
            panel, ledger, costs, cash=pre.cash,
            info=run_info("distance_method", extra, {**grid_param, "book": "distance"},
                          team=team))
        out["paths"]["distance"] = _path(result, ledger.trades)
        out["tables"]["distance_pairs"], out["tables"]["distance_funnel"] = \
            select_pairs.tables(s, chosen)
        done()

    if whole_shares:
        out["shares"]["average"] = run_whole_shares(panel, pre, main, ledgers, team=team)
        done()
    return out


def run_whole_shares(panel, pre, purpose: str, ledgers: list, *, team: str = TEAM):
    """The average book of the twelve cells in whole shares: net positions per stock, prices as
    traded with splits and dividends (as ``tests_mom_div``). A row of weights on every day on
    which any cell trades: the book of all cells after that close, netted and averaged."""
    from tests_mom_div import books

    member = panel.extra["member"]
    names = [c for c in panel.prices.columns if c in member.columns]
    traded = panel.extra["close_raw"].reindex(index=panel.prices.index, columns=names)
    dividends, splits = books.derive_actions(panel.prices[names], traded)
    orders = pd.concat([ledger.orders for ledger in ledgers])
    days = panel.prices.index
    active = pd.DatetimeIndex(sorted(set(orders["entry_date"])
                                     | set(orders["exit_date"].dropna())))
    at = days.get_indexer(active)
    after = sum(ledger.after.iloc[at].reindex(columns=names, fill_value=0.0).to_numpy()
                for ledger in ledgers) / len(ledgers)
    book = pd.DataFrame(after, index=days[at - 1], columns=names)
    delisting: dict = {}
    for ledger in ledgers:
        delisting |= simulate.ended_series(panel.prices, ledger)[0]
    params = {"grid": {k: list(v) for k, v in pre.grid.items()}, "book": "average"}
    real = panel.kind != "synthetic"
    return shares.run_shares(
        traded, book, engine.Costs(**pre.costs), rf=panel.rf, cash=pre.cash,
        capital=float(RULE["whole_shares"]["capital"]), lag=1, dividends=dividends, splits=splits,
        missing="hold", delisting=delisting or None, panel=panel if real else None,
        info=run_info("whole_shares", purpose, params, team=team) if real else None)


# ------------------------------------------------------------------------------- counts
def _keys(sched) -> set:
    return {(t.cohort, t.pair, t.entry, t.side, tuple(leg.exit for leg in t.legs))
            for t in sched.trades}


def _differences(rule_keys: set, other: set) -> dict:
    entries = {k[:4] for k in rule_keys}, {k[:4] for k in other}
    return {"trades": len(rule_keys), "trades_other_reading": len(other),
            "trades_not_in_other": len(rule_keys - other),
            "trades_only_in_other": len(other - rule_keys),
            "entries_not_in_other": len(entries[0] - entries[1]),
            "entries_only_in_other": len(entries[1] - entries[0])}


def reading_counts(cohorts: list, cells: list, price: np.ndarray, rule: dict) -> dict:
    """Counts only, no result: how many trades differ under the literal reading of ``half``
    (ruling P1), and under the reading in which ``stop: four`` blocks only an open position."""
    out: dict = {"half_literal": {}, "stop_blocks_open_positions_only": {}}
    for params in cells:
        cell = simulate.cell_of(params, rule)
        base = _keys(simulate.schedule(cohorts, cell, price, rule))
        if params["exit"] == "half":
            other = simulate.schedule(cohorts, replace(cell, exit="half_literal"), price, rule)
            out["half_literal"][cell_name(params)] = _differences(base, _keys(other))
        if params["stop"] == "four":
            other = simulate.schedule(cohorts, replace(cell, stop_blocks_flat=False), price,
                                      rule)
            out["stop_blocks_open_positions_only"][cell_name(params)] = _differences(
                base, _keys(other))
    return out


def price_cases(cohorts: list, cells: list, price: np.ndarray, rule: dict,
                days: pd.DatetimeIndex) -> list[dict]:
    """Q11: every entry that was not made and every day an exit waited because a leg had no
    close, with the number of cells it happened in."""
    found: Counter = Counter()
    for params in cells:
        sched = simulate.schedule(cohorts, simulate.cell_of(params, rule), price, rule)
        here = {("entry not made", t, k, p) for t, k, p in sched.missed if t < len(days)}
        here |= {("exit waited", t, sched.trades[i].cohort, sched.trades[i].pair)
                 for t, i in sched.waited if t < len(days)}
        found.update(here)
    out = []
    for (kind, t, k, p), n in sorted(found.items()):
        info = cohorts[k].pairs[p].info
        out.append({"kind": kind, "date": str(days[t].date()), "x": info["x"], "y": info["y"],
                    "cells": n})
    return out


def forced_closes(paths: dict, cells: list) -> dict:
    """Q11: every trade closed because a price was missing, and the counts of the rest."""
    cases, per_cell = [], {}
    for params in cells:
        name = cell_name(params)
        trades = paths[name]["trades"]
        for row in trades[trades["reason"] == "no_price"].itertuples():
            cases.append({"cell": name, "x": row.x, "y": row.y,
                          "entry_date": str(row.entry_date.date()),
                          "exit_date": str(row.exit_date.date())})
        per_cell[name] = {k: paths[name]["diagnostics"]["pairs"][k] for k in (
            "n_forced_no_price", "entries_without_a_price", "days_an_exit_waited",
            "days_a_cohort_is_long_beyond_its_capital", "days_the_leftover_cash_is_negative",
            "max_gross")}
    return {"forced_closes": cases, "per_cell": per_cell}


def stays_cointegrated(s, rows: list, selections: dict, rule: dict) -> pd.DataFrame:
    """Q17: per selected pair of every cohort whose trading window is complete, ADF with constant
    on the spread (formation beta) over that window, and the trace test (rank exactly one) on
    the same window. ``p_adf``: lags as step 1; ``p_adf_printed``: the thesis's default."""
    ext = select_pairs.extended_days(s.days)
    at = {name: k for k, name in enumerate(s.names)}
    out = []
    for f, last in rows:
        if last is None or last >= len(s.days) or f >= len(s.days):
            continue
        for pair in selections[f][0]:
            cols = [at[pair["x"]], at[pair["y"]]]
            xy = np.log(s.close[f : last + 1][:, cols])
            row = {"cohort": ext[f], "x": pair["x"], "y": pair["y"], "sector": pair["sector"],
                   "complete": bool(np.isfinite(xy).all())}
            if row["complete"]:
                spread = xy[:, 0] - pair["beta"] * xy[:, 1]
                row["p_adf"] = float(vecstats.adf(spread, rule["adf_maxlag"])["pvalue"][0])
                row["p_adf_printed"] = float(vecstats.adf(spread, None)["pvalue"][0])
                order = vecstats.var_order(vecstats.var_bic(xy, [[0, 1]],
                                                            rule["var_max_order"]), 1)
                trace = vecstats.johansen_trace(xy, [[0, 1]], order - 1)
                row["rank_one"] = bool(decide.rank_exactly_one(trace, rule["trace_crit"])[0])
            out.append(row)
    return pd.DataFrame(out, columns=["cohort", "x", "y", "sector", "complete", "p_adf",
                                      "p_adf_printed", "rank_one"])


# ------------------------------------------------------------------------- save and load
def _write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(json_safe(obj), indent=1, default=str) + "\n")


def save(run: dict, folder: Path, meta: dict) -> None:
    for sub in ("daily", "held", "contributions", "trades", "tables", "shares"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    diagnostics, settings = {}, {}
    for name, path in run["paths"].items():
        path["daily"].to_parquet(folder / "daily" / f"{name}.parquet")
        if "held" in path:
            path["held"].to_parquet(folder / "held" / f"{name}.parquet")
            path["contributions"].to_frame().to_parquet(
                folder / "contributions" / f"{name}.parquet")
            path["trades"].to_parquet(folder / "trades" / f"{name}.parquet")
            diagnostics[name], settings[name] = path["diagnostics"], path["settings"]
    for name, table in run["tables"].items():
        table.to_parquet(folder / "tables" / f"{name}.parquet")
    for label, result in run.get("shares", {}).items():
        result.daily.to_parquet(folder / "shares" / f"{label}_daily.parquet")
        result.nav.to_frame().to_parquet(folder / "shares" / f"{label}_nav.parquet")
        used = result.shares.columns[(result.shares != 0).any()]
        result.shares[used].to_parquet(folder / "shares" / f"{label}_shares.parquet")
        _write_json(folder / "shares" / f"{label}.json",
                    {"comparison": result.comparison, "settings": result.diagnostics["settings"],
                     **{k: v for k, v in result.diagnostics.items() if k != "settings"}})
    _write_json(folder / "counts.json", run["counts"])
    _write_json(folder / "diagnostics.json", diagnostics)
    _write_json(folder / "meta.json",
                {**meta, "paths": sorted(run["paths"]), "tables": sorted(run["tables"]),
                 "settings": settings})


def load(folder: Path) -> dict:
    """The saved runs of one period, so that statistics can be recomputed without a new read."""
    meta = json.loads((folder / "meta.json").read_text())
    diagnostics = json.loads((folder / "diagnostics.json").read_text())
    paths = {}
    for name in meta["paths"]:
        one = {"daily": pd.read_parquet(folder / "daily" / f"{name}.parquet")}
        if (folder / "held" / f"{name}.parquet").exists():
            one["held"] = pd.read_parquet(folder / "held" / f"{name}.parquet")
            one["contributions"] = pd.read_parquet(
                folder / "contributions" / f"{name}.parquet")["contribution"]
            one["trades"] = pd.read_parquet(folder / "trades" / f"{name}.parquet")
            one["diagnostics"] = diagnostics[name]
            one["settings"] = meta["settings"][name]
        paths[name] = one
    books_ = {}
    for book in sorted((folder / "shares").glob("*.json")):
        saved = json.loads(book.read_text())
        books_[book.stem] = {
            "comparison": saved["comparison"], "settings": saved["settings"],
            "daily": pd.read_parquet(folder / "shares" / f"{book.stem}_daily.parquet")}
    return {"paths": paths, "shares_summary": books_,
            "counts": json.loads((folder / "counts.json").read_text()),
            "tables": {name: pd.read_parquet(folder / "tables" / f"{name}.parquet")
                       for name in meta["tables"]}}


# ------------------------------------------------------------------------------ statistics
def at_cost(daily: pd.DataFrame, mult: float) -> pd.Series:
    """Excess return with trading costs times ``mult``: the same trades (Result.at_cost)."""
    return daily["net"] + (1.0 - mult) * (daily["pre"] - daily["net"]) - daily["rf"]


def describe(daily: pd.DataFrame, *, bootstrap: bool = True, ppy: int = 252,
             cost_bps: float = 5.0) -> dict:
    """The figures of one path: excess Sharpe with its bootstrap interval, double cost and 2 bp,
    drawdown, turnover."""
    excess, net = daily["excess"], daily["net"]
    growth = float(np.prod(1.0 + net.to_numpy()))
    moves = bool(np.ptp(excess.to_numpy()) > 0)
    out = {
        "first": str(daily.index[0].date()), "last": str(daily.index[-1].date()),
        "n_days": int(len(daily)),
        "sharpe": stats.sharpe(excess, ppy)["sharpe"] if moves else None,
        "mean_excess_ann": float(excess.mean() * ppy),
        "vol_ann": float(excess.std(ddof=1) * np.sqrt(ppy)),
        "cagr_net": growth ** (ppy / len(daily)) - 1.0 if growth > 0 else -1.0,
        "drawdown_net": stats.drawdown(net, ppy),
    }
    if bootstrap and moves:
        out["bootstrap"] = stats.bootstrap_sharpe(excess, n_boot=N_BOOT, seed=0, ppy=ppy)
    if "excess_2x" in daily and moves:
        out["sharpe_2x"] = stats.sharpe(daily["excess_2x"], ppy)["sharpe"]
        out["sharpe_2bp"] = stats.sharpe(at_cost(daily, LOW_COST), ppy)["sharpe"]
        out["mean_excess_ann_2x"] = float(daily["excess_2x"].mean() * ppy)
        out["turnover"] = stats.turnover_year(daily, ppy)
        out["n_legs_mean"] = float(daily["n_pos"].mean())
        out["highest_gross"] = float(daily["exposure"].max())
        out["cost_break_even"] = stats.cost_break_even(daily, cost_bps=cost_bps, ppy=ppy)
    return out


def french_factors(days: pd.DatetimeIndex, names: list[str]) -> pd.DataFrame:
    import loaders_factors

    table = loaders_factors.french_us_factors("daily", "all").loc[: days[-1]]
    return table.reindex(days)[list(names)].dropna()


def _alpha(excess: pd.Series, spy: pd.Series, factors: pd.DataFrame | None) -> dict:
    out = {"spy": stats.newey_west_alpha(excess, spy.rename("spy")), "factors": None}
    if factors is not None:
        both = factors.reindex(excess.index).dropna()
        out["factors"] = {**stats.newey_west_alpha(excess.loc[both.index], both),
                          "first": str(both.index[0].date()), "last": str(both.index[-1].date())}
    return out


def trade_figures(trades: pd.DataFrame, first: pd.Timestamp, cells: int = 1) -> dict:
    """Per reason: how many trades, their mean result per dollar of gross; per sector: trades and
    contribution to the account (of the average over ``cells``). Trades that were closed before
    ``first``, the first reported day, are left out."""
    trades = trades[trades["exit_date"].isna() | (trades["exit_date"] >= first)]
    closed = trades[trades["reason"] != "open"]
    return {
        "trades": int(len(trades)), "open_at_the_end": int(len(trades) - len(closed)),
        "by_reason": {str(k): {"trades": int(len(g)), "share": float(len(g) / len(closed)),
                               "mean_return_on_gross": float(g["ret"].mean())}
                      for k, g in closed.groupby("reason")},
        "mean_sessions": float(closed["sessions"].mean()) if len(closed) else None,
        "by_sector": {str(k): {"trades": int(len(g)),
                               "contribution": float(g["contribution"].sum() / cells),
                               "price": float(g["price"].sum() / cells),
                               "cost": float(g["cost"].sum() / cells),
                               "borrow": float(g["borrow"].sum() / cells)}
                      for k, g in trades.groupby("sector")}}


def table_figures(tables: dict) -> dict:
    """Pairs per month, funnel by year, sector split, same-company pairs, cointegration."""
    out: dict = {}
    funnel = tables["funnel"]
    pairs = tables["pairs"]
    counts = [c for c in funnel.columns if c != "cohort"]
    out["funnel_by_year"] = {
        str(year): {k: round(float(v), 1) for k, v in row.items()}
        for year, row in funnel.groupby(funnel["cohort"].dt.year)[counts].mean().iterrows()}
    out["pairs_per_month"] = {str(c.date()): int(n) for c, n in
                              zip(funnel["cohort"], funnel["selected"], strict=True)}
    out["selected_by_sector"] = {str(k): int(v)
                                 for k, v in pairs["sector"].value_counts().items()} \
        if len(pairs) else {}
    names = data.company_names() if len(pairs) else pd.Series(dtype=str)
    twins = [f"{p.x}/{p.y}" for p in pairs.itertuples() if data.same_company(p.x, p.y, names)]
    out["same_company_cohort_pairs"] = {"n": len(twins),
                                        "which": dict(pd.Series(twins).value_counts())
                                        if twins else {}}
    table = tables.get("cointegration")
    if table is not None and len(table):
        done = table[table["complete"]]
        year = done["cohort"].dt.year

        def shares_of(part: pd.DataFrame) -> dict:
            return {"pairs": int(len(part)),
                    "adf_below_5pct": float((part["p_adf"] < 0.05).mean()),
                    "adf_below_5pct_printed_lags": float((part["p_adf_printed"] < 0.05).mean()),
                    "rank_one": float(part["rank_one"].astype(bool).mean())}

        out["stays_cointegrated"] = {
            **shares_of(done), "windows_with_a_missing_price": int((~table["complete"]).sum()),
            "by_year": {str(y): shares_of(part) for y, part in done.groupby(year)}}
    return out


def statistics(run: dict, pre, *, kind: str, factors: pd.DataFrame | None,
               registry_figures: bool = True) -> dict:
    """Section 4 of the protocol and the registered extras. ``kind``: "dev", "locked" or
    "replication". ``factors``: daily factor returns with the pre-registered columns (None: skip
    the regressions). On development also the tier inputs and the confirmatory p-value of
    amendment A9."""
    paths = run["paths"]
    cost_bps = float(pre.costs["bps"])
    cells = [cell_name(c) for c in validate.grid_cells(pre.grid)]
    spy = paths["spy"]["daily"]["excess"]
    head = paths[AVERAGE]
    daily, excess = head["daily"], head["daily"]["excess"]
    out: dict = {"kind": kind, "candidate": CANDIDATE, "paths": {
        name: describe(path["daily"], cost_bps=cost_bps) for name, path in paths.items()}}
    sharpes = [out["paths"][n]["sharpe"] for n in cells]
    out["grid"] = {n: {k: out["paths"][n].get(k) for k in ("sharpe", "sharpe_2x", "sharpe_2bp")}
                   for n in cells}
    out["plateau_share"] = validate.plateau_share(sharpes)
    out["headline"] = {
        "power": stats.min_detectable_sharpe(excess, n_boot=N_BOOT),
        "year_share": stats.year_share(excess),
        "best_10_days_excess": stats.drop_best_days(excess, 10),
        "best_10_days_net": stats.drop_best_days(daily["net"], 10),
        "top_5_names": stats.top_names_share(head["contributions"], 5),
        "highest_gross_of_a_cell": max(out["paths"][n]["highest_gross"] for n in cells),
    }
    books_ = [n for n in (AVERAGE, *cells, "distance") if n in paths]
    out["alpha"] = {n: _alpha(paths[n]["daily"]["excess"], spy, factors) for n in books_}
    out["years"] = {n: stats.year_table(paths[n]["daily"]["excess"], paths[n]["daily"]["rf"])
                    for n in (AVERAGE, "distance", "spy") if n in paths}
    out["correlations"] = pd.DataFrame(
        {n: paths[n]["daily"]["excess"] for n in (AVERAGE, "distance", "spy")
         if n in paths}).corr().to_dict()
    if "distance" in paths:
        out["grid_minus_distance"] = stats.bootstrap_sharpe_diff(
            excess, paths["distance"]["daily"]["excess"], n_boot=N_BOOT, seed=0)
    out["trades"] = {n: trade_figures(paths[n]["trades"], daily.index[0],
                                     len(cells) if n == AVERAGE else 1) for n in books_}
    out["selection"] = table_figures(run["tables"])
    out["counts"] = run["counts"]
    out["bench_against_ledger"] = max(
        paths[n]["diagnostics"]["pairs"]["largest_difference_to_the_ledger"] for n in cells)

    if kind == "dev":
        out["subperiods"] = {}
        for first, last in RULE["development_subperiods"]:
            if len(excess.loc[first:last]) < 60:
                continue
            block = {name: describe(paths[name]["daily"].loc[first:last], bootstrap=False,
                                    cost_bps=cost_bps)
                     for name in (AVERAGE, "distance", "spy") if name in paths}
            block["alpha"] = _alpha(excess.loc[first:last], spy.loc[first:last], factors)
            out["subperiods"][f"{first[:4]}-{last[:4]}"] = block
        table = pd.DataFrame({n: paths[n]["daily"]["excess"] for n in cells})
        out["pbo_reported_not_a_gate"] = stats.cscv_pbo(table)
        if registry_figures:
            out["deflated_sharpe"] = deflated(excess, sharpes)
    books = _share_books(run)
    if books:
        out["whole_shares"] = {
            label: {"comparison": one["comparison"], **describe(one["daily"], bootstrap=False)}
            for label, one in books.items()}
    if kind == "dev" and registry_figures:
        out["tier"] = tier_inputs(paths, books.get("average"), pre, factors)
    return out


def _share_books(run: dict) -> dict:
    """The whole-share books, saved ones and those just run, in one form."""
    fresh = {label: {"comparison": r.comparison, "daily": r.daily,
                     "settings": r.diagnostics["settings"]}
             for label, r in run.get("shares", {}).items()}
    return {**run.get("shares_summary", {}), **fresh}


# ------------------------------------------------------------------------------ the bar
def _grid_of(paths: dict, pre) -> engine.GridResult:
    """The grid in the bench's form, from the (saved) paths."""
    cells = validate.grid_cells(pre.grid)

    def result(path: dict) -> engine.Result:
        return engine.Result(
            daily=path["daily"], held=path["held"], contributions=path["contributions"],
            diagnostics={**path["diagnostics"], "settings": path["settings"]},
            info=run_info("pairs_vecm_grid", "dev", {}, note="read back for the bar"),
            dataset=pre.dataset, ppy=path["settings"]["ppy"])

    results = [result(paths[cell_name(c)]) for c in cells]

    def table(column: str) -> pd.DataFrame:
        return pd.DataFrame({combo_key(c): r.daily[column]
                             for c, r in zip(cells, results, strict=True)})

    return engine.GridResult(cells=cells, results=results, net=table("net"),
                             excess=table("excess"), excess_2x=table("excess_2x"),
                             average=result(paths[AVERAGE]))


class SharesPath:
    """A saved whole-share run in the shape ``bench.tier`` reads."""

    def __init__(self, book: dict, pre):
        self.comparison, self.daily = book["comparison"], book["daily"]
        self.diagnostics = {"settings": book["settings"]}
        self.dataset, self.ppy, self.held = pre.dataset, book["settings"]["ppy"], None
        self.info = run_info("whole_shares", "dev", {}, note="read back for the bar")


def tier_inputs(paths: dict, share_book: dict | None, pre,
                factors: pd.DataFrame | None) -> dict:
    """``bench.tier`` and ``bench.confirm`` on development. The judgements of a person, the
    locked read, the replication and the re-implementation are not in it."""
    grid = _grid_of(paths, pre)
    head = validate.headline(pre, grid)
    spy = paths["spy"]["daily"]["net"]
    days = head.daily.index
    given = None if factors is None else factors.reindex(days)[list(pre.factors)]
    inputs = tier.from_results(
        pre, head, grid, benchmark=spy, prior_confirmed=None, tradable_declared=None,
        factors=None if given is None or given.isna().any().any() else given,
        shares=None if share_book is None else SharesPath(share_book, pre))
    return {"inputs": asdict(inputs), "check": tier.check(inputs),
            "confirmatory_p": confirm.confirmatory_p(pre, head, benchmark=spy)}


def deflated(excess: pd.Series, cell_sharpes: list[float]) -> dict:
    """Deflated Sharpe on the registry's own trials (the distance method and the average
    included, as the registry counts them), on the grid alone, and on all trials of the
    programme."""
    own, own_sharpes = registry.own_trials(CANDIDATE), registry.own_trial_sharpes(CANDIDATE)
    every, total = registry.trial_sharpes(), registry.count_trials()
    out = {"grid_only": stats.dsr(excess, trial_sharpes=cell_sharpes, n_trials=len(cell_sharpes))}
    if own and len(own_sharpes) > 1:
        out["own_registry"] = stats.dsr(excess, trial_sharpes=own_sharpes, n_trials=own)
    if total and len(every) > 1:
        out["programme"] = stats.dsr(excess, trial_sharpes=every, n_trials=total)
    return out


def write_stats(folder: Path, numbers: dict) -> None:
    _write_json(folder / "stats.json", numbers)
