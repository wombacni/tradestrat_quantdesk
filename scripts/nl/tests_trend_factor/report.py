"""Numbers of trend_factor, shared by the three runners: the look-ahead probe, the readings in
their pre-registered order (rank correlations first, books last), the books through the bench
engine with their registry rows, and made-up data. Statistics come from
``tests_learned_weights.report``.
"""

from __future__ import annotations

import subprocess
from dataclasses import replace
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from bench import engine, probes, registry, stats
from tests_learned_weights import report as base
from tests_learned_weights import rule as parent

from . import data, rule

CANDIDATE = "trend_factor"
ROOT = Path(__file__).resolve().parents[3]
FROZEN_CODE = ("scripts/nl/tests_trend_factor", "config/research/trend_factor.yaml",
               "scripts/nl/tests_learned_weights", "scripts/nl/tests_learned_weights_v2",
               "config/research/learned_weights.yaml", "config/research/learned_weights_v2.yaml",
               "scripts/nl/bench", "scripts/nl/tests_ndx_leaders/stock_join.py",
               "scripts/nl/tests_ndx_leaders/intl_loader.py", "config/research/ndx_leaders.yaml",
               "scripts/nl/tests_mom_div/stockpanel.py",
               "scripts/nl/tests_mom_div/nyse_calendar.py")
MADE_UP_BENCH = base.MADE_UP_BENCH
COMPARISONS = {rule.MOM: "C1_mom_alone", rule.EQUAL: "C2_equal_weight",
               rule.INDEX: "C3_index_fund"}
(write_json, rounded, day_text, mean_block, path_block, versus, attempt, factor_block,
 save_paths, foreign_delisting, later_period, made_up_us) = (
    base.write_json, base.rounded, base.day_text, base.mean_block, base.path_block, base.versus,
    base.attempt, base.factor_block, base.save_paths, base.foreign_delisting, base.later_period,
    base.made_up_us)


def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def private_dir() -> Path:
    return data.store_dir() / "nl_results" / CANDIDATE


def code_state() -> dict:
    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        if done.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout.strip()
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *FROZEN_CODE).splitlines()}


def probe(panel, bench: str = rule.BENCH, cuts: int = 8) -> dict:
    got = probes.lookahead(partial(rule.probe_signal, bench=bench), panel, {}, cuts=cuts)
    return {"ok": bool(got.ok), "passed": bool(got.passed), "reacts": bool(got.reacts),
            "message": got.message(), "cuts": got.cuts, "differences": got.differences,
            "errors": got.errors, "reacts_to": got.reacts_to, "not_probed": got.not_probed,
            "warnings": got.warnings}


# ------------------------------------------------------------------------ readings 1 and 2
def months_of(panel, market, scored) -> np.ndarray:
    ends = parent.return_days(market, scored)
    return np.array([d is not None and panel.eval_start <= d <= panel.eval_end for d in ends],
                    dtype=bool)


def one_month(scores: dict, ret: np.ndarray) -> dict:
    """The row of one month: rank correlations with the return (forecasts, momentum), the same
    after the regression of each forecast's ranks on momentum's ranks, and between forecasts."""
    have = np.isfinite(ret)
    row = {"n": int(have.sum())}
    mom = parent.unit_rank(scores[rule.MOM][:, None])[:, 0]
    for name in (*rule.CELLS, rule.MOM):
        row[name] = parent.spearman(scores[name], ret)
    for name in rule.CELLS:
        z = parent.unit_rank(scores[name][:, None])[:, 0]
        row[f"{name}_ex_mom"] = parent.spearman(parent.without(z, mom), ret)
        row[f"{name}_with_mom"] = parent.spearman(scores[name], scores[rule.MOM])
    row["cells_with_each_other"] = parent.spearman(scores[rule.OLS], scores[rule.RIDGE])
    row["forecast"] = float(np.mean([row[n] for n in rule.CELLS]))
    row["forecast_ex_mom"] = float(np.mean([row[f"{n}_ex_mom"] for n in rule.CELLS]))
    return row


def rank_table(panel, model: dict) -> pd.DataFrame:
    """Monthly, indexed by the day the return ends (fill close to the next fill close)."""
    market, scored = model["market"], model["scored"]
    rows = {}
    for (_, scores), got in zip(scored, parent.realised_returns(market, scored), strict=True):
        if got is not None:
            rows[got[0]] = one_month(scores, got[1])
    table = pd.DataFrame.from_dict(rows, orient="index")
    return table[(table.index >= panel.eval_start) & (table.index <= panel.eval_end)]


def rank_block(table: pd.DataFrame) -> dict:
    out = {"months": int(len(table)),
           "first_return_end": day_text(table.index[0]),
           "last_return_end": day_text(table.index[-1]),
           "stocks_per_month_median": float(table["n"].median())}
    for name in ("forecast", *rule.CELLS, rule.MOM):
        out[name] = mean_block(table[name])
    out["minus_momentum"] = {n: mean_block(table[n] - table[rule.MOM])
                             for n in ("forecast", *rule.CELLS)}
    out["cells_difference_ridge_minus_ols"] = mean_block(table[rule.RIDGE] - table[rule.OLS])
    out["after_momentum"] = {n: mean_block(table[f"{n}_ex_mom"])
                             for n in ("forecast", *rule.CELLS)}
    out["cross_sectional_rank_correlation_between_scores"] = {
        **{f"{n}_with_momentum": float(table[f"{n}_with_mom"].mean()) for n in rule.CELLS},
        "ridge_with_smoothed_ols": float(table["cells_with_each_other"].mean())}
    out["correlation_of_monthly_rank_correlations"] = {
        f"{n}_with_momentum": float(np.corrcoef(table[n], table[rule.MOM])[0, 1])
        for n in ("forecast", *rule.CELLS)}
    out["by_year"] = {str(y): {n: float(g[n].mean()) for n in (*rule.CELLS, rule.MOM)}
                      for y, g in table.groupby(table.index.year)}
    return out


def falsifiers(ranks: dict) -> dict:
    """Falsifiers 1 to 3 on one period's rank block (they count for the locked period only)."""
    own, gap, after = (ranks["forecast"]["mean"], ranks["minus_momentum"]["forecast"]["mean"],
                       ranks["after_momentum"]["forecast"]["mean"])
    return {"1_forecast_not_positive": not own > 0,
            "2_forecast_minus_momentum_not_positive": not gap > 0,
            "3_nothing_left_after_momentum": not after > 0}


# ------------------------------------------------------------------------ reading 3
def coefficient_table(model: dict) -> pd.DataFrame:
    """Per decision day with a forecast: columns (cell, lag)."""
    days = model["market"].days
    rows = {days[row]: {(cell, lag): c[cell][k] for cell in rule.CELLS
                        for k, lag in enumerate(rule.LAGS)} for row, c in model["coef"].items()}
    out = pd.DataFrame.from_dict(rows, orient="index").sort_index()
    out.columns = pd.MultiIndex.from_tuples(out.columns, names=["cell", "lag"])
    return out


def contribution_shares(model: dict, use: np.ndarray) -> dict:
    """Per cell and lag: mean over months of cov(contribution of the lag, forecast) /
    var(forecast) across stocks (the eleven shares of a month add to 1; negative and above 1 are
    possible, the signals are nearly collinear)."""
    out = {name: [] for name in rule.CELLS}
    for (c, scores), wanted in zip(model["scored"], use, strict=True):
        if not wanted:
            continue
        coef = model["coef"][c.row]
        for name, x in ((rule.OLS, c.a), (rule.RIDGE, rule.standardise(c.a))):
            part = x * coef[name]
            part = part - part.mean(axis=0)
            total = scores[name] - scores[name].mean()
            var = float(total @ total)
            if var > 0:
                out[name].append(part.T @ total / var)
    return {name: {str(lag): float(v) for lag, v in zip(rule.LAGS, np.mean(rows, axis=0),
                                                        strict=True)}
            for name, rows in out.items() if rows}


def coefficient_block(model: dict, use: np.ndarray) -> dict:
    """Size and sign stability of the coefficients over the months of ``use``."""
    table = coefficient_table(model)
    wanted = model["market"].days[[c.row for (c, _), u in zip(model["scored"], use, strict=True)
                                   if u]]
    table = table.loc[table.index.isin(wanted)]
    sd = np.mean([f["sd"] for f in model["regressions"]], axis=0)
    out: dict = {"months": int(len(table)), "by_lag": {}}
    for cell in rule.CELLS:
        rows = {}
        for k, lag in enumerate(rule.LAGS):
            x = table[(cell, lag)]
            flips = int((np.sign(x.to_numpy()[1:]) != np.sign(x.to_numpy()[:-1])).sum())
            yearly = x.groupby(x.index.year).mean()
            row = {"mean": float(x.mean()), "spread": float(x.std(ddof=1)),
                   "share_of_months_positive": float((x > 0).mean()),
                   "sign_changes": flips,
                   "years_positive": int((yearly > 0).sum()), "years": int(len(yearly))}
            if cell == rule.OLS:   # on the scale of one cross-sectional spread of the signal
                row["mean_times_signal_spread"] = float(x.mean() * sd[k])
            rows[str(lag)] = row
        out["by_lag"][cell] = rows
    # the raw monthly regressions (not averaged): t of each coefficient
    ends = model["market"].days[[f["row"] for f in model["regressions"]]]
    raw = pd.DataFrame([f["beta"][1:] for f in model["regressions"]], index=ends,
                       columns=rule.LAGS)
    raw = raw[raw.index <= table.index[-1]]
    out["monthly_regressions"] = {
        "months": int(len(raw)), "stocks_median": float(np.median(
            [f["n"] for f in model["regressions"]])),
        "by_lag": {str(lag): {"mean": float(raw[lag].mean()),
                              "t": mean_block(raw[lag]).get("t"),
                              "share_positive": float((raw[lag] > 0).mean())}
                   for lag in rule.LAGS}}
    out["share_of_forecast_spread"] = contribution_shares(model, use)
    return out


def holdings_block(model: dict, use: np.ndarray) -> dict:
    """What each book buys: mean position (0 lowest, 1 highest, 0.5 average eligible stock) of
    its names on the 1-month return, 12-1 momentum and price over its 1000-day mean."""
    out = {}
    for name, lists in model["held"].items():
        rows = []
        for (c, _), (_, cols), wanted in zip(model["scored"], lists, use, strict=True):
            if not wanted:
                continue
            place = {int(col): k for k, col in enumerate(c.cols)}
            at = [place[col] for col in cols]
            ranks = [(parent.rankdata(v) - 0.5) / len(v) for v in (c.month, c.mom, c.far)]
            rows.append([float(r[at].mean()) for r in ranks])
        out[name] = dict(zip(("return_1_month", "momentum_12_1", "price_over_1000_day_mean"),
                             np.mean(rows, axis=0).tolist(), strict=True))
    return out


# ------------------------------------------------------------------------ reading 4
def turnover_block(model: dict, use: np.ndarray) -> dict:
    lists = {n: [cols for _, cols in held] for n, held in model["held"].items()}
    lists[rule.EQUAL] = [[int(x) for x in c.cols] for c, _ in model["scored"]]
    out = {}
    for name, held in lists.items():
        shares = [len(set(held[k]) - set(held[k - 1])) / len(held[k])
                  for k in range(1, len(held)) if use[k]]
        out[name] = {"names_replaced_a_fill": float(np.mean(shares)),
                     "times_a_year": float(np.mean(shares) * 12),
                     "largest_fill": float(np.max(shares)), "fills": len(shares)}
    return out


# ------------------------------------------------------------------------ reading 5: books
def run_books(panel, books: dict, pre, *, team: str, purpose: str, other_purpose: str,
              costs: engine.Costs | None = None, delisting=None, note: str = "", save=None,
              index_bps: float | None = None) -> dict:
    """Both cells, their average (``grid``) and the comparison books, one registry row each on
    real data."""
    costs = costs or engine.Costs(**pre.costs)
    index_bps = float(rule.CONFIG["index_bps"]) if index_bps is None else index_bps
    delisting = {"*": float(rule.CONFIG["delisting"])} if delisting is None else delisting
    run = partial(engine.run_weights, panel, cash=pre.cash, lag=pre.lag, missing="hold",
                  delisting=delisting, register=panel.kind != "synthetic")
    out, results = {}, []
    for name in rule.CELLS:
        info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1",
                              purpose=purpose, params={"estimator": name}, note=note)
        out[name] = run(books[name], costs=costs, info=info)
        results.append(out[name])
        if save:
            save(name, out[name])
    whole = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1", purpose=purpose,
                           params={"grid": dict(pre.grid)}, note=note)
    out["grid"] = engine.collect([{"estimator": n} for n in rule.CELLS], results, whole)
    for name, hypothesis in COMPARISONS.items():
        if name not in books:
            continue
        info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                              purpose=other_purpose,
                              params={"book": name, "grid": dict(pre.grid)}, note=note)
        own = replace(costs, bps=index_bps) if name == rule.INDEX else costs
        out[name] = run(books[name], costs=own, info=info)
        if save:
            save(name, out[name])
    return out


def run_beside(panel, books: dict, pre, *, team: str, purpose: str, save=None) -> dict:
    """The headline with the other delisting returns (0% and -100%), one row each."""
    mean = sum(books[n] for n in rule.CELLS) / len(rule.CELLS)
    out = {}
    for value in rule.CONFIG["delisting_beside"]:
        value = float(value)
        label = f"delisting_{int(round(-value * 100))}pc_loss"
        info = engine.RunInfo(team=team, candidate=CANDIDATE,
                              hypothesis_id="H1_delisting_beside", purpose=purpose,
                              params={"grid": dict(pre.grid), "delisting": value},
                              note=f"a held series that ends returns {value:.0%} (beside)")
        out[label] = engine.run_weights(
            panel, mean, engine.Costs(**pre.costs), cash=pre.cash, lag=pre.lag, missing="hold",
            info=info, register=panel.kind != "synthetic", delisting={"*": value})
        if save:
            save(label, out[label])
    return out


def book_block(ran: dict, ppy: int, factors: pd.DataFrame | None = None) -> dict:
    head = ran["grid"].average.daily
    out: dict = {"errors": {}, "books": {}, "headline_against": {}}
    attempt(out, "headline_grid_average", lambda: path_block(head, ppy))
    for name, got in ran.items():
        if name != "grid":
            attempt(out["books"], name, lambda got=got: path_block(got.daily, ppy))
    for name in COMPARISONS:
        if name in ran:
            attempt(out["headline_against"], name,
                    lambda name=name: versus(head, ran[name].daily, name, ppy))
    attempt(out, "alpha_against_factors", lambda: factor_block(head, factors, ppy))
    attempt(out, "year_table", lambda: stats.year_table(head["net"], head["rf"], ppy))
    out["series_that_ended_while_held"] = sum(
        len(ran[n].diagnostics.get("delistings", [])) for n in rule.CELLS)
    return out


def books_reading(panel, books, pre, *, team: str, purpose: str, other_purpose: str,
                  save=None) -> tuple[dict, int]:
    """Reading 5 of one US period: the numbers and the number of registry rows."""
    ran = run_books(panel, books, pre, team=team, purpose=purpose, other_purpose=other_purpose,
                    save=save)
    out = book_block(ran, panel.ppy, panel.extra.get("factors"))
    rows = len(rule.CELLS) + sum(n in books for n in COMPARISONS)
    beside = run_beside(panel, books, pre, team=team, purpose=other_purpose, save=save)
    out["delisting_beside"] = {}
    for label, got in beside.items():
        attempt(out["delisting_beside"], label, lambda got=got: path_block(got.daily, panel.ppy))
    return out, rows + len(beside)


def line(name: str, b: dict) -> str:
    t = b.get("t")
    return f"{name} {b['mean']:+.4f} (t {'n/a' if t is None else f'{t:.2f}'})"


def summary_lines(stage: str, out: dict) -> str:
    lines = [f"--- trend_factor, {stage} ---"]
    r = out.get("rank_correlations")
    if r:
        lines.append(f"1 rank correlation, {r['months']} months: " + ", ".join(
            line(n, r[n]) for n in ("forecast", *rule.CELLS, rule.MOM)))
        lines.append("  minus momentum: " + ", ".join(
            line(n, v) for n, v in r["minus_momentum"].items()))
        lines.append("2 after momentum: " + ", ".join(
            line(n, v) for n, v in r["after_momentum"].items()))
        lines.append(f"  between scores: {r['cross_sectional_rank_correlation_between_scores']}")
    books = out.get("books")
    if books:
        for name, b in {"headline": books["headline_grid_average"], **books["books"]}.items():
            lines.append(f"5 {name}: Sharpe {b['sharpe']:.2f} ({b['lo']:.2f} to {b['hi']:.2f}), "
                         f"2x cost {b['sharpe_double_cost']:.2f}, CAGR {b['cagr']:.2%}, largest "
                         f"loss {b['largest_loss']:.1%}, turnover a year "
                         f"{b['turnover_one_way_a_year']:.1f}, cost a year {b['cost_a_year']:.2%}")
    return "\n".join(lines)


# ------------------------------------------------------------------------ made-up data
def made_up_trend(last: str = "2013-12-31", eval_start: str = "2006-01-03", n: int = 130,
                  seed: int = 0):
    """The parent's synthetic US panel, long enough for 1,000 sessions of history."""
    return made_up_us(last=last, eval_start=eval_start, n=n, seed=seed)
