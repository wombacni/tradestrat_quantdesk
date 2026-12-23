"""Probe, books, readings and statistics of pre_announce, shared by run_dev.py, run_locked.py and
run_replication.py so that every stage produces the same numbers.

Books (registry hypothesis id), each for every cell ``conc_years`` of the frozen grid:
    cells          H1                     the book
    baseline       C1_baseline            equal weight of all members at D, at the book's exposure
    spy, iwm       C2_spy, C2_iwm         bought once; C2_*_at_exposure at the book's exposure
    all_expected   C3_all_expected        all expected announcers at the book's target exposure
    control        C4_control             as many non-announcers of the top fifth
    all_zero, all_haircut  R_delisting_*  every stop at 0%, every stop at -55%
    whole_shares   R_whole_shares         the book in whole shares at USD 100,000
    readings       E1_readings            stock-month readings, registered without a Sharpe ratio
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from bench import engine, probes, registry, series, stats
from tests_earn_reaction import report as base_report
from tests_earn_reaction import rule as base

from . import data, rule

CANDIDATE = "pre_announce"
ROOT = Path(__file__).resolve().parents[3]
FROZEN_CODE = ("scripts/nl/tests_pre_announce", "scripts/nl/tests_earn_reaction",
               "config/research/pre_announce.yaml", "config/research/earn_reaction.yaml",
               "scripts/nl/bench")
COSTS = (("5bp", 5.0), ("15bp", 15.0), ("30bp", 30.0))

write_json = base_report.write_json
save_paths = base_report.save_paths
path_block = base_report.path_block
factor_block = base_report.factor_block
versus = base_report.versus
cagr = base_report.cagr


def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def private_dir() -> Path:
    return data.store_dir() / "nl_results" / CANDIDATE


def code_state() -> dict:
    import subprocess

    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        if done.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout.strip()
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *FROZEN_CODE).splitlines()}


def probe(panel, cuts: int = 12, band: str = "mid") -> dict:
    """The look-ahead probe on every decision of the rule. No performance."""
    got = probes.lookahead(rule.signal, panel, {"band": band}, cuts=cuts, seed=0)
    return {"ok": bool(got.ok), "passed": got.passed, "reacts": got.reacts,
            "message": got.message(), "cuts": len(got.cuts), "reacts_to": got.reacts_to,
            "warnings": got.warnings, "errors": len(got.errors)}


# ------------------------------------------------------------------------------------ runs
def run_books(panel, pre, sched: pd.DataFrame, costs: dict, *, team: str, purpose: str,
              other_purpose: str, on_result=None, extras: bool = True) -> dict:
    """Every book and reading of one evaluation window, each with its registry row."""
    index, cols = panel.prices.index, panel.prices.columns
    costs = engine.Costs(**costs)
    gone = panel.extra["delisting"]
    by_rule = base.delisting_map(gone)
    cells = list(pre.grid["conc_years"])
    whole = {"grid": dict(pre.grid)}
    out: dict = {"schedule": sched, "weights": {}}

    def info(hyp, params, why, note=""):
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hyp, purpose=why,
                              params=params, note=note)

    def collect(name, hyp, results, why, note=""):
        grid = engine.collect([{"conc_years": c} for c in cells], results,
                              info(hyp, {**whole, "book": name}, why, note))
        for one in (*results, grid.average):
            base_report._light(one)
        out[name] = grid
        if on_result:
            on_result(name, grid)
        return grid

    def book(name, hyp, frames: dict, why, *, delisting=by_rule, note=""):
        results = []
        for cell in cells:
            out["weights"][(name, cell)] = frames[cell]
            results.append(engine.run_weights(
                panel, frames[cell], costs, cash=pre.cash, lag=1, missing="hold",
                delisting=delisting, info=info(hyp, {"conc_years": cell, "book": name}, why,
                                               note)))
        return collect(name, hyp, results, why, note)

    def scaled(name, hyp, ret, grid, note):
        results = []
        for cell, got in zip(cells, grid.results, strict=True):
            path = base.at_exposure(ret, got.daily["exposure"], panel.rf)
            results.append(series.run_series(
                panel, path, info=info(hyp, {"conc_years": cell, "book": name}, other_purpose),
                exposure=got.daily["exposure"], lag=1, cash=pre.cash, basis="total", note=note))
        collect(name, hyp, results, other_purpose, note)

    wanted = {c: rule.weights(sched, index, c, "book") for c in cells}
    main = book("cells", "H1", wanted, purpose)
    out["universe"] = rule.baseline(panel, sched, by_rule)
    scaled("baseline", "C1_baseline", out["universe"]["ret"], main,
           "equal weight of all members at D at the book's start-of-day exposure, rest in "
           "T-bills; no cost")
    days = main.average.daily.index
    for label, name in (("spy", "SPY"), ("iwm", "IWM")):
        ret = panel.prices[base.fund(cols, name)].pct_change(fill_method=None)
        scaled(f"{label}_at_exposure", f"C2_{label}_at_exposure", ret, main,
               f"{name} at the book's start-of-day exposure, rest in T-bills; no cost")
        cost = pd.Series(0.0, index=days)
        cost.iloc[0] = 2e-4
        out[label] = series.run_series(
            panel, ret.reindex(days), cost=cost, lag=1, cash=pre.cash, basis="total",
            info=info(f"C2_{label}", {**whole, "book": label}, other_purpose),
            note=f"{name} bought once at 2 bp")
        if on_result:
            on_result(label, out[label])
    for name, hyp, what in (("all_expected", "C3_all_expected", "expected"),
                            ("control", "C4_control", "control")):
        book(name, hyp, {c: rule.weights(sched, index, c, what) for c in cells}, other_purpose)
    if extras:
        for bound in base.CONFIG["delisting"]["bounds"]:
            book(bound, f"R_delisting_{bound}", wanted, other_purpose,
                 delisting=base.delisting_map(gone, bound))
        capital = float(rule.CONFIG["book"]["capital"])
        frames = {}
        for cell, got in zip(cells, main.results, strict=True):
            nav = (1.0 + got.daily["net"]).cumprod()
            frames[cell] = rule.whole_share_weights(wanted[cell], panel.extra["raw"], nav,
                                                    capital)
        book("whole_shares", "R_whole_shares", frames, other_purpose,
             note="whole shares at the raw close of D, account of USD 100,000")

    out["stock_months"] = rule.stock_months(panel, sched, by_rule)
    if panel.kind != "synthetic":
        window = (panel.eval_start, panel.eval_end)
        for cell in cells:
            registry.record_run(
                info("E1_readings", {"conc_years": cell, "reading": "stock_months"},
                     other_purpose),
                panel.dataset, window, None,
                "stock-month readings (expected minus non-announcers), no Sharpe ratio")
    return out


# ------------------------------------------------------------------------------- statistics
def at_cost(grid, mult: float, rf: pd.Series) -> pd.DataFrame:
    net = sum(r.at_cost(mult) for r in grid.results) / len(grid.results)
    return pd.DataFrame({"net": net, "excess": net - rf.reindex(net.index)})


def cost_block(grid, baseline, rf, ppy: int, base_bps: float) -> dict:
    """The grid average at 5, 15 and 30 bp a side (same trades) against the baseline (no cost)."""
    against = baseline.average.daily
    out = {}
    for label, bps in COSTS:
        y = at_cost(grid, bps / base_bps, rf)
        got = versus(y, against, "baseline", ppy)
        out[label] = {"cagr": cagr(y["net"], ppy), "cagr_baseline": cagr(against["net"], ppy),
                      **{k: got[k] for k in (
                          "sharpe_difference", "lo", "hi", "mean_return_difference_a_year",
                          "t_mean_difference", "cagr_difference")}}
    return out


def book_block(grid, sched: pd.DataFrame, weights: dict, ppy: int, window) -> list[dict]:
    """Per cell: Sharpe, names held, turnover, cost, the share of the best ten names."""
    out = []
    for cell, result in zip(grid.cells, grid.results, strict=True):
        conc = cell["conc_years"]
        daily = result.daily
        years = len(daily) / ppy
        frame = weights[conc]
        counts = (frame > 0).sum(axis=1)
        counts = counts[(counts.index >= window[0] - pd.Timedelta(days=10))
                        & (counts.index < window[1] - pd.Timedelta(days=5))]
        total = result.contributions.sum()
        best = result.contributions.sort_values(ascending=False).head(10).sum()
        out.append({
            "conc_years": conc, "sharpe": stats.sharpe(daily["excess"], ppy)["sharpe"],
            "cagr": cagr(daily["net"], ppy),
            "names_mean": float(counts.mean()), "names_min": int(counts.min()),
            "names_max": int(counts.max()),
            "share_of_months_below_40": float((counts < rule.SLOTS).mean()),
            "mean_exposure": float(daily["exposure"].mean()),
            "turnover_a_year": float(daily["turnover"].sum() / years),
            "cost_a_year": float(daily["cost"].sum() / years),
            "best_ten_share_of_contributions": float(best / total) if total else None,
            "contributions": float(total), "best_ten": float(best),
            "largest_loss": stats.drawdown(daily["net"])["depth"],
            "delistings_held": result.diagnostics.get("n_delistings", 0),
            "missing_price_days": result.diagnostics.get("n_missing_prices", 0),
            "skipped_orders": result.diagnostics.get("n_skipped_orders", 0),
        })
    return out


def readings_block(panel, books: dict, cells: list[int]) -> dict:
    months = books["stock_months"]
    out: dict = {"all_regular": rule.versus_non(months)}
    for which in ("top", "bottom"):
        for cell in cells:
            mask = rule.fifth_mask(months, cell, which) & months["regular"].to_numpy(bool)
            out[f"{which}_fifth_conc_{cell}"] = rule.versus_non(months, mask)
        out[f"{which}_fifth_mean_of_cells"] = float(np.mean(
            [out[f"{which}_fifth_conc_{c}"]["pooled_mean"] for c in cells]))
    return out


def hindsight_block(panel, books: dict, cells: list[int]) -> dict:
    """Readings (d) and (e): use releases after D; descriptions only."""
    months = books["stock_months"]
    sched = books["schedule"]
    rel = rule.releases(panel.extra["events"])
    by_rule = base.delisting_map(panel.extra["delisting"])
    last = panel.prices.index[-1].to_period("M")
    table = sched[sched["priced"] & (sched["month"] <= last)]
    hit = rule.hits(table, rel)
    out: dict = {"share_of_expected_with_a_release_in_m":
                 float(hit[table["expected"].to_numpy(bool)].mean()),
                 "share_of_non_announcers_with_a_release_in_m":
                 float(hit[(table["regular"] & ~table["expected"]).to_numpy(bool)].mean())}
    for cell in cells:
        keys = set()
        top_q, all_q = [], []
        for d, one in months.groupby("d"):
            keys.update((d, c) for c in rule.picks(one, cell)["book"])
            top = rule.fifth(one, cell)
            top_q.extend(one.loc[top, "quarterly"])
            all_q.extend(one.loc[one["regular"] & one[f"c{cell}"].notna(), "quarterly"])
        book = months[[(d, c) in keys for d, c in zip(months["d"], months["col"], strict=True)]]
        in_book = rule.hits(book, rel)
        parts = rule.around_report(panel, book, by_rule)
        out[f"conc_{cell}"] = {
            "book_name_months": len(book),
            "share_of_book_names_with_a_release_in_m": float(in_book.mean()),
            "reported_in_m": len(parts),
            "mean_return_to_close_of_day_minus_2": float(parts["before"].mean()),
            "mean_return_days_minus_1_to_plus_1": float(parts["window"].mean()),
            "mean_return_after_day_plus_1": float(parts["after"].mean()),
            "top_fifth_share_releasing_in_mar_jun_sep_dec": float(np.mean(top_q)),
            "all_with_c_share_releasing_in_mar_jun_sep_dec": float(np.mean(all_q)),
        }
    return out


def statistics(books: dict, panel, pre, base_bps: float) -> dict:
    """All numbers of one evaluation window."""
    ppy, rf = panel.ppy, panel.rf
    grid, baseline = books["cells"], books["baseline"]
    cells = [c["conc_years"] for c in grid.cells]
    average, base_daily = grid.average.daily, baseline.average.daily
    factors = panel.extra.get("factors")
    window = (average.index[0], average.index[-1])
    out: dict = {"window": list(window), "n": len(average), "ppy": ppy, "errors": [],
                 "settings": grid.results[0].diagnostics["settings"]}

    def attempt(key, how):
        base_report.attempt(out, key, how)

    attempt("headline_grid_average", lambda: path_block(average, ppy))
    attempt("baseline_grid_average", lambda: path_block(base_daily, ppy))
    attempt("costs", lambda: cost_block(grid, baseline, rf, ppy, base_bps))
    attempt("average_against_baseline", lambda: versus(average, base_daily, "baseline", ppy))
    for name in ("spy", "iwm"):
        attempt(name, lambda n=name: path_block(books[n].daily, ppy))
        attempt(f"average_against_{name}", lambda n=name: versus(
            average, books[n].daily, n, ppy))
        attempt(f"average_against_{name}_at_exposure", lambda n=name: versus(
            average, books[f"{n}_at_exposure"].average.daily, n, ppy))
    attempt("alpha_factors", lambda: factor_block(average, factors, ppy))
    for name in ("cells", "all_expected", "control", "all_zero", "all_haircut", "whole_shares"):
        if name not in books:
            continue
        frames = {c: books["weights"][(name, c)] for c in cells}
        attempt(name, lambda n=name, f=frames: {
            "average": path_block(books[n].average.daily, ppy),
            "against_the_book": base_report.against_rule(books[n].average.daily, average, ppy)
            if n != "cells" else {"identical_to_the_rule": True},
            "cells": book_block(books[n], books["schedule"], f, ppy, window)})
    attempt("years", lambda: {"book": stats.year_table(average["excess"], ppy=ppy),
                              "baseline": stats.year_table(base_daily["excess"], ppy=ppy)})
    attempt("universe", lambda: {
        "mean_members": float(books["universe"].loc[average.index, "n"].mean()),
        "min_members": int(books["universe"].loc[average.index, "n"].min()),
        "cagr": cagr(books["universe"].loc[average.index, "ret"], ppy)})
    attempt("counts_per_month", lambda: counts_block(books["schedule"], cells))
    attempt("readings", lambda: readings_block(panel, books, cells))
    attempt("hindsight", lambda: hindsight_block(panel, books, cells))
    attempt("calendar_report", lambda: rule.unrowed_report(panel, books["schedule"]))
    attempt("without_best_10_days", lambda: stats.drop_best_days(average["excess"], ppy=ppy))
    attempt("min_detectable_sharpe",
            lambda: stats.min_detectable_sharpe(average["excess"], ppy=ppy, seed=0))
    attempt("falsifiers", lambda: falsifiers(out))
    return out


def counts_block(sched: pd.DataFrame, cells: list[int]) -> dict:
    by = sched.groupby("month")
    out = {"members": float(by.size().mean()), "regular": float(by["regular"].sum().mean()),
           "expected": float(by["expected"].sum().mean())}
    for cell in cells:
        top = np.concatenate([one.index[rule.fifth(one, cell)].to_numpy()
                              for _, one in by])
        out[f"expected_in_top_fifth_conc_{cell}"] = float(
            sched.loc[top, "expected"].sum() / sched["month"].nunique())
    return out


def falsifiers(out: dict) -> dict:
    """The state of the pre-registered falsifiers in this window (the locked period decides)."""
    r = out["readings"]
    gap = out["costs"]["15bp"]["mean_return_difference_a_year"]
    return {
        "1_pooled_difference_all_regular": r["all_regular"]["pooled_mean"],
        "1_would_be_falsified": not r["all_regular"]["pooled_mean"] > 0,
        "2_book_minus_baseline_mean_a_year_15bp": gap,
        "2_would_be_falsified": not gap > 0,
        "3_top_fifth_difference_mean_of_cells": r["top_fifth_mean_of_cells"],
        "3_would_be_falsified": not r["top_fifth_mean_of_cells"] > r["all_regular"]["pooled_mean"],
    }


def save_lists(folder: Path, label: str, books: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("schedule", "stock_months"):
        books[name].assign(month=books[name]["month"].astype(str)).to_parquet(
            folder / f"{label}_{name}.parquet")
    books["universe"].to_parquet(folder / f"{label}_universe.parquet")


def summary_lines(name: str, out: dict) -> str:
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, {out['n']} "
             f"days; failed blocks: {out['errors']}"]
    for key in ("headline_grid_average", "baseline_grid_average", "spy"):
        p = out.get(key, {})
        if "sharpe" in p:
            lines.append(f"{key:22s} excess Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to "
                         f"{p['hi']:.3f}), compound {p['cagr']:.2%}, exposure "
                         f"{p['mean_exposure']:.2f}")
    for label, d in out.get("costs", {}).items():
        if isinstance(d, dict):
            lines.append(f"{label}: book minus baseline {d['mean_return_difference_a_year']:.2%}"
                         f" a year (t {d['t_mean_difference']:.2f}), Sharpe "
                         f"{d['sharpe_difference']:.3f} ({d['lo']:.3f} to {d['hi']:.3f})")
    for key, r in out.get("readings", {}).items():
        if isinstance(r, dict) and "pooled_mean" in r:
            lines.append(f"{key}: {r['pooled_mean']:.3%} a month (t {r['pooled_t']:.2f}, n "
                         f"{r['n']})")
    h = out.get("hindsight", {})
    if "share_of_expected_with_a_release_in_m" in h:
        lines.append(f"hit rate {h['share_of_expected_with_a_release_in_m']:.1%}")
    return "\n".join(lines)


# ------------------------------------------------------- made-up data (tests and --check runs)
def made_up_panel(n_stocks: int = 60, first: str = "2011-01-03", sessions: int = 1500,
                  eval_after: int = 1150, seed: int = 0, premium: float = 0.0, scale: float = 1.0):
    """A synthetic panel in the shape of the fetch: stocks ``SYN000``.. with releases every 91
    days whose volume bunches in the release months, ``SYNSPY``, ``SYNIWM``, one stock that
    stops. A positive ``premium`` adds that daily return in the months a release is due; ``scale``
    multiplies share volume (40 puts the stocks in the band of USD 100M and more)."""
    from bench.panel import synthetic_panel
    rng = np.random.default_rng(seed)
    index = pd.bdate_range(first, periods=sessions)
    names = [f"SYN{k:03d}" for k in range(n_stocks)]
    market = rng.normal(0.0004, 0.008, sessions)
    ret = 0.9 * market[:, None] + rng.normal(0.0, 0.015, (sessions, n_stocks))
    volume = scale * rng.lognormal(13.0, 0.2, (sessions, n_stocks))
    month = index.to_period("M")
    rows = []
    for j, name in enumerate(names):
        day = index[0] + pd.Timedelta(days=(j * 11) % 90)
        boost = 1.0 + 2.0 * rng.random()
        k = 0
        while day <= index[-1]:
            pos = int(index.searchsorted(day))
            if pos >= sessions:
                break
            rows.append({"available": index[pos], "cik": f"{j:010d}", "ticker": name,
                         "session": "after_close", "form": "8-K", "accession": f"A-{j}-{k}"})
            inside = month == month[pos]
            volume[inside, j] *= boost
            ret[inside, j] += premium
            day, k = day + pd.Timedelta(days=91), k + 1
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
    events = pd.DataFrame(rows).sort_values(["available", "cik"]).reset_index(drop=True)
    extra = {
        "raw": stock.copy(), "volume": pd.DataFrame(volume, index=index, columns=names),
        "dollar": stock * volume, "events": events,
        "mismatch": pd.DataFrame({"date": pd.Series([], dtype="datetime64[ns]"),
                                  "symbol": pd.Series([], dtype=object)}),
        "delisting": pd.DataFrame({"date": [index[sessions - 201]], "symbol": [stopped],
                                   "ret": [-0.55], "reason": ["other"]}),
        "unrowed": events[["available", "cik"]].rename(columns={"available": "date"}).iloc[::9]
        .reset_index(drop=True),
    }
    for key in ("volume", "dollar"):
        extra[key].index.name = "date"
    rf = pd.Series(0.0001, index=index, name="rf")
    return synthetic_panel(prices, rf, extra, eval_start=index[eval_after])
