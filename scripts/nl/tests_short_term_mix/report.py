"""Probes, the first reading, runs, saved paths and statistics of short_term_mix, shared by
run_dev.py and run_locked.py so that both stages produce the same numbers.

Registry hypotheses: H1 the composite; C1_index, C2_equal_universe, C3_reversal, C4_industry_mom,
C5_seasonality, C6_own_risk, C7_full_replacement, C8_plain_irr; R_delisting_0 and
R_delisting_100 (book and equal weight); C9_whole_shares.
"""

from __future__ import annotations

import subprocess
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
from bench import confirm, engine, probes, registry, shares, tier, validate
from tests_ndx_leaders.report import attempt, factor_block, path_block, versus, write_json
from tests_reversal_lowturn import report as rl_report
from tests_reversal_lowturn import rule as rl
from tests_same_month_stocks.data import derive_actions

from . import data, rule

__all__ = ["CANDIDATE", "write_json", "attempt"]

CANDIDATE = "short_term_mix"
ROOT = Path(__file__).resolve().parents[3]
CAPITAL = 100_000
DELISTING = {"*": float(rule.CONFIG["delisting"]["headline"])}
BESIDE = {f"delisting_{abs(int(v * 100))}": {"*": float(v)}
          for v in rule.CONFIG["delisting"]["beside"]}
HYPOTHESIS = {"book": "H1", "spy": "C1_index", "all": "C2_equal_universe", "a": "C3_reversal",
              "b": "C4_industry_mom", "c": "C5_seasonality", "d": "C6_own_risk",
              "full": "C7_full_replacement", "irr": "C8_plain_irr"}
FROZEN_CODE = ("scripts/nl/tests_short_term_mix", "config/research/short_term_mix.yaml",
               "config/research/reversal_lowturn.yaml", "scripts/nl/bench",
               "scripts/nl/tests_reversal_lowturn", "scripts/nl/tests_same_month_stocks",
               "scripts/nl/tests_ndx_leaders", "scripts/nl/tests_mom_div",
               "scripts/nl/tests_learned_weights", "scripts/nl/tests_learned_weights_v2")
months, series_stats, spearman = rl_report.months, rl_report.series_stats, rl_report.spearman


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


# ---------------------------------------------------------------------------------- probes
def probe_all(panel, bench: str = rule.BENCH, cuts: int = 12, books: tuple | None = None
              ) -> list[dict]:
    out = []
    for name in rule.BOOKS:
        if books is not None and name not in books:
            continue
        got = probes.lookahead(rule.signal, panel, {"kind": name, "bench": bench}, cuts=cuts,
                               seed=0)
        calendar = name == "spy"
        out.append({"book": name, "passed": got.passed, "reacts": got.reacts,
                    "calendar_only": calendar,
                    "ok": bool(got.passed and (got.reacts or calendar)), "message": got.message(),
                    "warnings": got.warnings, "errors": got.errors, "cuts": len(got.cuts)})
    return out


# ------------------------------------------------------------------------------ registry rows
def stand_in(pre, kind: str) -> SimpleNamespace:
    """What the engine's grid check reads of a locked or replication panel."""
    grid = dict(pre.grid) if kind == "locked" else {}
    return SimpleNamespace(kind=kind, grid=grid, candidate=CANDIDATE,
                           assert_unchanged=lambda: None)


def check_row(panel_like, info: engine.RunInfo) -> None:
    """The engine's own check of a row (purpose, candidate, grid keys) and the registry's of its
    fields, without writing it."""
    engine.check_run(panel_like, info, True)
    registry._row(info, "made-up check", ("2019-01-02", "2026-12-11"), 0.0)


def row_info(panel, pre, team: str, hypothesis: str, purpose: str, params: dict):
    """The RunInfo of a row. Every row carries the grid ({} here). On a made-up panel it is
    checked as the locked run would check it, and None is returned (nothing registered)."""
    info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                          purpose=purpose, params={**params, "grid": dict(pre.grid)})
    if panel.kind == "synthetic":
        check_row(stand_in(pre, "locked"), _locked_form(info))
        return None
    return info


def _locked_form(info: engine.RunInfo) -> engine.RunInfo:
    purpose = info.purpose if info.purpose in engine.PURPOSES["locked"] else "locked"
    return engine.RunInfo(info.team, info.candidate, info.hypothesis_id, purpose, info.params)


# ------------------------------------------------------------------------------------ runs
def run_books(panel, m, crosses, *, pre, team: str, purpose: str, other_purpose: str,
              on_result=None) -> dict:
    """Every book through the engine; a real panel writes one registry row per run."""
    costs = engine.Costs(**pre.costs)
    out: dict = {}
    jobs = [(kind, kind, HYPOTHESIS[kind], purpose if kind == "book" else other_purpose,
             DELISTING) for kind in rule.BOOKS]
    jobs += [(f"{kind}_{label}", kind, f"R_{label}", other_purpose, value)
             for label, value in BESIDE.items() for kind in ("book", "all")]
    for name, kind, hypothesis, why, delisting in jobs:
        info = row_info(panel, pre, team, hypothesis, why, {"book": name})
        out[name] = engine.run_weights(panel, rule.weights_of(m, crosses, kind), costs,
                                       cash=pre.cash, lag=1, missing="hold", delisting=delisting,
                                       info=info)
        if on_result is not None:
            on_result(name, out[name])
    return out


def whole_shares(panel, m, crosses, *, pre, team: str, purpose: str) -> dict:
    """The rule in whole shares from 100,000 USD."""
    weights = rule.weights_of(m, crosses, "book")
    names = sorted(c for c in weights.columns if (weights[c] != 0).any())
    adjusted = panel.prices[names]
    traded = panel.extra["close_raw"].reindex(index=panel.prices.index, columns=names)
    traded = traded.where(adjusted.notna() & (traded > 0))
    adjusted = adjusted.where(traded.notna())
    dividends, splits = derive_actions(adjusted, traded)
    info = row_info(panel, pre, team, "C9_whole_shares", purpose,
                    {"book": "whole_shares", "capital": CAPITAL})
    got = shares.run_shares(
        traded, weights[names], engine.Costs(**pre.costs), rf=panel.rf, cash=pre.cash, lag=1,
        dividends=dividends, splits=splits, missing="hold", delisting=DELISTING,
        panel=None if panel.kind == "synthetic" else panel, info=info,
        register=panel.kind != "synthetic")
    return {**path_block(got.daily, panel.ppy), "comparison": got.comparison}


def save_paths(folder: Path, label: str, name: str, result) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    result.daily.to_parquet(folder / f"{label}_{name}_daily.parquet")


# -------------------------------------------------------------------------- the first reading
def fills_of(m, crosses) -> list[int]:
    return [c.row + 1 for c in crosses if c.row + 1 < len(m.days)]


def rank_series(m, crosses, first, last) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per month: Spearman of each score at t with the return from the fill after t to the next
    fill, and between the parts' scores at t. Indexed by the end of the return; only months whose
    return ends in ``first``..``last``. C: over the stocks with a value."""
    fills = fills_of(m, crosses)
    rows, between = {}, {}
    for n, c in enumerate(crosses):
        if not len(c.cols) or n + 1 >= len(fills):
            continue
        start, stop = fills[n], fills[n + 1]
        end = m.days[stop]
        if not first <= end <= last:
            continue
        ahead = rl.forward_returns(m.base, start, stop, c.cols, DELISTING["*"])
        rows[end] = {k: spearman(c.score[k], ahead)
                     for k in ("composite", *rule.PARTS, "composite_irr")}
        between[end] = {f"{a}_{b}": spearman(c.score[a], c.score[b])
                        for i, a in enumerate(rule.PARTS) for b in rule.PARTS[i + 1 :]}
    return pd.DataFrame(rows).T.sort_index(), pd.DataFrame(between).T.sort_index()


def rank_block(ranks: pd.DataFrame, between: pd.DataFrame) -> dict:
    return {"with_next_return": {k: series_stats(ranks[k]) for k in ranks.columns},
            "composite_minus_plain_irr_form": series_stats(
                ranks["composite"] - ranks["composite_irr"]),
            "between_parts_mean": {k: float(between[k].mean()) for k in between.columns}}


# ------------------------------------------------------------------------------ statistics
def names_block(m, crosses, first_row: int) -> dict:
    out = {}
    for kind in rule.BOOKS:
        if kind in ("spy",):
            continue
        sizes = pd.Series([len(h) for c, h in zip(crosses, rule.holdings(m, crosses, kind),
                                                  strict=True)
                           if len(c.cols) and c.row >= first_row])
        out[kind] = {"min": int(sizes.min()), "median": float(sizes.median()),
                     "max": int(sizes.max()), "months": int(len(sizes))}
    return out


def statistics(books: dict, m, crosses, panel, *, pre) -> dict:
    """All numbers of one evaluation window."""
    ppy = panel.ppy
    paths = {k: v.daily for k, v in books.items()}
    head = paths["book"]
    main = {k: paths[k] for k in rule.BOOKS}
    out: dict = {"window": [head.index[0], head.index[-1]], "n": len(head), "errors": []}
    attempt(out, "books", lambda: {k: path_block(d, ppy) for k, d in main.items()})
    attempt(out, "delisting", lambda: {k: path_block(d, ppy) for k, d in paths.items()
                                       if "_delisting_" in k})
    attempt(out, "against", lambda: {k: versus(head, d, k, ppy)
                                     for k, d in main.items() if k != "book"})
    attempt(out, "alpha_factors",
            lambda: factor_block(head, panel.extra.get("factors"), ppy))
    attempt(out, "turnover_a_month", lambda: {
        k: float(d["turnover"].groupby(d.index.to_period("M")).sum().mean())
        for k, d in main.items()})
    fills = [f for f in fills_of(m, crosses) if m.days[f] >= head.index[0]]
    spreads: dict = {}

    def monthly():
        base = {k: months(d, m, fills, "net") for k, d in main.items()}
        double = {k: months(d, m, fills, "net_2x") for k, d in main.items()}
        for other in main:
            if other != "book":
                spreads[f"book_minus_{other}_5bp"] = base["book"] - base[other]
                spreads[f"book_minus_{other}_10bp"] = double["book"] - double[other]
        return {"mean_a_month_5bp": {k: float(v.mean()) for k, v in base.items()},
                "mean_a_month_10bp": {k: float(v.mean()) for k, v in double.items()},
                "differences": {k: series_stats(v) for k, v in spreads.items()}}
    attempt(out, "monthly", monthly)
    ranks, between = rank_series(m, crosses, head.index[0], head.index[-1])
    attempt(out, "rank_correlations", lambda: rank_block(ranks, between))
    first_row = m.days.get_loc(head.index[0]) - 2
    attempt(out, "names", lambda: names_block(m, crosses, first_row))
    attempt(out, "diagnostics", lambda: {
        k: {name: int(v.diagnostics.get(name, 0) if isinstance(v.diagnostics.get(name, 0), int)
                      else len(v.diagnostics[name]))
            for name in ("n_missing_prices", "n_skipped_orders", "n_delistings")}
        for k, v in books.items() if k in rule.BOOKS})
    attempt(out, "falsifiers_state", lambda: {
        "rank_correlation_not_positive": bool(ranks["composite"].mean() <= 0),
        "book_10bp_not_above_equal_weight": bool(spreads["book_minus_all_10bp"].mean() <= 0)})

    def tiers():
        line = validate.headline(pre, engine.collect([{}], [books["book"]]))
        inputs = tier.from_results(
            pre, line, engine.collect([{}], [books["book"]]), benchmark=paths["all"]["net"],
            prior_confirmed=None, tradable_declared=None,
            factors=panel.extra["factors"].reindex(line.daily.index))
        checked = tier.check(inputs)
        return {"tier_so_far": checked["tier"], "failed": checked["failed"],
                "missing": checked["missing"], "inputs": asdict(inputs)}
    attempt(out, "tier_check", tiers)
    attempt(out, "confirmatory_p", lambda: confirm.confirmatory_p(
        pre, validate.headline(pre, engine.collect([{}], [books["book"]])),
        benchmark=paths["all"]["net"]))
    return out


def run_period(panel, pre, *, team: str, purpose: str, other_purpose: str, on_result=None,
               bench: str = rule.BENCH, on_reading=None) -> tuple[dict, object, list]:
    """The first reading (rank correlations, handed to ``on_reading``) comes before any book
    return."""
    m = rule.market_of(panel, bench)
    crosses = rule.cross_sections(m)
    ranks, between = rank_series(m, crosses, panel.eval_start, panel.eval_end)
    reading = rank_block(ranks, between)
    if on_reading is not None:
        on_reading(reading)
    books = run_books(panel, m, crosses, pre=pre, team=team, purpose=purpose,
                      other_purpose=other_purpose, on_result=on_result)
    out = statistics(books, m, crosses, panel, pre=pre)
    attempt(out, "whole_shares", lambda: whole_shares(panel, m, crosses, pre=pre, team=team,
                                                      purpose=other_purpose))
    return out, m, crosses


def summary(name: str, out: dict) -> str:
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, failed: "
             f"{out['errors']}"]
    for k, p in out.get("books", {}).items():
        if isinstance(p, dict):
            lines.append(f"{k:6s} Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to {p['hi']:.3f}), "
                         f"compound {p['cagr']:.2%} / {p['cagr_double_cost']:.2%} at 10bp, "
                         f"turnover {p['turnover_a_year']:.1f}, cost {p['cost_a_year']:.2%}")
    return "\n".join(lines)


# ---------------------------------------------------------- made-up data (tests and --check)
def made_up_panel(first: str = "2004-01-02", last: str = "2012-12-31", names: int = 40,
                  seed: int = 0):
    """The parent's made-up panel with enough years for the seasonality signal."""
    return rl_report.made_up_panel(first, last, "2011-01-03", names, seed)



