"""Probes, runs, saved paths and statistics of turnover_continuation, shared by run_dev.py and
run_locked.py so that both stages produce the same numbers.

Books (registry hypothesis id): book H1 (grid: the two turnover cuts, headline their average),
spy C1_index, base C2_equal_high_turnover (equal weight of H), plain C3_plain_no_cut, momentum
C4_momentum_12_1, value_weighted C5, industry C6_industry_relative, control C7_lowest_in_H;
R_delisting_0 and R_delisting_100 (book and base), R_no_technology (book and base),
C8_whole_shares. Every row's params carry ``grid``.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
from bench import confirm, engine, probes, registry, shares, stats, tier, validate
from tests_ndx_leaders.report import attempt, factor_block, path_block, versus, write_json  # noqa: F401
from tests_reversal_lowturn import report as base_report
from tests_reversal_lowturn import rule as base
from tests_reversal_lowturn.report import months as monthly_returns
from tests_reversal_lowturn.report import series_stats, spearman
from tests_same_month_stocks.data import derive_actions

from . import data, rule

CANDIDATE = "turnover_continuation"
ROOT = Path(__file__).resolve().parents[3]
CUTS = (0.2, 0.4)
GRID = {"turnover_cut": list(CUTS)}
DELISTING = {"*": float(rule.CONFIG["delisting"]["headline"])}
BESIDE = {f"delisting_{abs(int(v * 100))}": {"*": float(v)}
          for v in rule.CONFIG["delisting"]["beside"]}
HYPOTHESIS = {"book": "H1", "base": "C2_equal_high_turnover", "plain": "C3_plain_no_cut",
              "momentum": "C4_momentum_12_1", "value_weighted": "C5_value_weighted",
              "industry": "C6_industry_relative", "control": "C7_lowest_in_H", "spy": "C1_index"}
FROZEN_CODE = ("scripts/nl/tests_turnover_continuation",
               "config/research/turnover_continuation.yaml",
               *base_report.FROZEN_CODE)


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


@contextmanager
def real_grid_check(grid: dict, seen: list):
    """For --check: on made-up data too, every run goes through the engine's grid check of a
    locked panel (``engine.check_cell``); ``seen`` collects the rows checked."""
    original = (engine.check_run, shares.check_run)

    def checked(panel, info, register, infos=None):
        for one in [info] if infos is None else infos:
            if one is None:
                raise ValueError("a run without RunInfo: the locked run would refuse it")
            engine.check_cell(SimpleNamespace(kind="locked", grid=dict(grid)), one)
            seen.append(one)
        return original[0](panel, info, register, infos)

    engine.check_run = shares.check_run = checked
    try:
        yield seen
    finally:
        engine.check_run, shares.check_run = original


# ---------------------------------------------------------------------------------- probes
def probe_signals(bench: str) -> list[tuple]:
    out = [("book", c) for c in CUTS]
    out += [(k, 0.4) for k in ("base", "plain", "momentum", "value_weighted", "industry",
                               "control")]
    out += [("spy", 0.2)]
    return [(k, {"kind": k, "turnover_cut": c, "bench": bench}) for k, c in out]


def probe_all(panel, bench: str = rule.BENCH, cuts: int = 12, books: tuple | None = None
              ) -> list[dict]:
    out = []
    for name, params in probe_signals(bench):
        if books is not None and name not in books:
            continue
        got = probes.lookahead(rule.signal, panel, params, cuts=cuts, seed=0)
        calendar = name == "spy"
        out.append({"book": name, "cut": params["turnover_cut"], "passed": got.passed,
                    "reacts": got.reacts, "calendar_only": calendar,
                    "ok": bool(got.passed and (got.reacts or calendar)), "message": got.message(),
                    "warnings": got.warnings, "errors": got.errors, "cuts": len(got.cuts)})
    return out


probe_summary = base_report.probe_summary


# ------------------------------------------------------------------------------------ runs
def _info(team: str, hypothesis: str, purpose: str, params: dict):
    # every row carries the grid, so that the engine's locked and replication check passes
    return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                          purpose=purpose, params={**params, "grid": GRID}, note="")


def run_books(panel, m, months: list, *, pre_costs: dict, cash: str, team: str, purpose: str,
              other_purpose: str, on_result=None) -> dict:
    """Every book through the engine; a real panel writes one registry row per cell."""
    costs = engine.Costs(**pre_costs)
    out: dict = {}

    def done(name: str, result):
        out[name] = result
        if on_result is not None:
            on_result(name, result)

    def grid_of(kind, delisting, hypothesis, kind_purpose, label, drop_tech=False):
        return engine.run_grid(
            panel,
            lambda _p, turnover_cut: rule.weights_of(m, months, kind, turnover_cut, drop_tech),
            GRID, costs, cash=cash,
            info=_info(team, hypothesis, kind_purpose, {"book": label}),
            lag=1, missing="hold", delisting=delisting)

    for kind in rule.GRID_BOOKS:
        done(kind, grid_of(kind, DELISTING, HYPOTHESIS[kind],
                           purpose if kind == "book" else other_purpose, kind))
    done("spy", engine.run_weights(
        panel, rule.weights_of(m, months, "spy"), costs, cash=cash, lag=1, missing="hold",
        delisting=DELISTING, info=_info(team, HYPOTHESIS["spy"], other_purpose,
                                            {"book": "spy"})))
    for label, delisting in BESIDE.items():
        for kind in ("book", "base"):
            done(f"{kind}_{label}", grid_of(kind, delisting, f"R_{label}", other_purpose,
                                            f"{kind}_{label}"))
    for kind in ("book", "base"):
        done(f"{kind}_no_technology", grid_of(kind, DELISTING, "R_no_technology", other_purpose,
                                              f"{kind}_no_technology", drop_tech=True))
    return out


def whole_shares(panel, m, months: list, *, pre_costs: dict, cash: str, team: str,
                 purpose: str) -> dict:
    """The two cells of the rule in whole shares from 100,000 USD."""
    frames = {c: rule.weights_of(m, months, "book", c) for c in CUTS}
    names = sorted({n for f in frames.values() for n in f.columns if (f[n] != 0).any()})
    adjusted = panel.prices[names]
    traded = panel.extra["close_raw"].reindex(index=panel.prices.index, columns=names)
    traded = traded.where(adjusted.notna() & (traded > 0))
    adjusted = adjusted.where(traded.notna())
    dividends, splits = derive_actions(adjusted, traded)
    out = {}
    for cut in CUTS:
        got = shares.run_shares(
            traded, frames[cut][names], engine.Costs(**pre_costs), rf=panel.rf, cash=cash, lag=1,
            dividends=dividends, splits=splits, missing="hold", delisting=DELISTING, panel=panel,
            info=_info(team, "C8_whole_shares", purpose,
                           {"turnover_cut": cut, "capital": 100000}),
            register=panel.kind != "synthetic")
        out[str(cut)] = {**path_block(got.daily, panel.ppy), "comparison": got.comparison}
    return out


def save_paths(folder: Path, label: str, name: str, result) -> None:
    base_report.save_paths(folder, label, name, result)


# ------------------------------------------------------------------------------ statistics
def fills_of(m, months: list) -> list[int]:
    return [mo.row + 1 for mo in months if mo.row + 1 < len(m.days)]


def rank_series(m, months: list, first, last) -> pd.DataFrame:
    """Monthly Spearman correlation of R at t with the return of the k-th month after the fill,
    per turnover group; columns (group, k), indexed by the end of the return window, kept if that
    lies in ``first``..``last``."""
    fills = fills_of(m, months)
    cut = float(rule.CONFIG["rank"]["group_cut"])
    rows: dict[tuple, dict] = {}
    for n, mo in enumerate(months):
        if not len(mo.cols):
            continue
        names = m.names[mo.cols]
        groups = {"high_two_fifths": rule.high_turnover(names, mo.to1, cut),
                  "low_two_fifths": rule.low_turnover(names, mo.to1, cut),
                  "high_fifth": rule.high_turnover(names, mo.to1, 0.2),
                  "low_fifth": rule.low_turnover(names, mo.to1, 0.2),
                  "universe": np.arange(len(mo.cols))}
        for k in (1, 2):
            if n + k >= len(fills):
                break
            start, stop = fills[n + k - 1], fills[n + k]
            end = m.days[stop]
            if not first <= end <= last:
                continue
            fwd = base.forward_returns(m, start, stop, mo.cols, DELISTING["*"])
            for group, at in groups.items():
                rows.setdefault((group, k), {})[end] = spearman(mo.r[at], fwd[at])
    return pd.DataFrame(rows).sort_index()


def rank_block(table: pd.DataFrame) -> dict:
    out = {f"{g}|month_{k}": series_stats(table[(g, k)]) for g, k in table.columns}
    for k in (1, 2):
        for name, (a, b) in {"two_fifths": ("high_two_fifths", "low_two_fifths"),
                             "fifths": ("high_fifth", "low_fifth")}.items():
            if (a, k) in table.columns:
                out[f"difference_high_minus_low_{name}|month_{k}"] = series_stats(
                    table[(a, k)] - table[(b, k)])
    return out


def names_block(m, months: list) -> dict:
    judged = [mo for mo in months if len(mo.cols)]
    size = pd.Series([len(mo.cols) for mo in judged])
    held = {str(c): float(np.median([len(rule.pick(m.names[mo.cols], mo, "book", c))
                                     for mo in judged])) for c in CUTS}
    group = {str(c): float(np.median([base.ceil_share(c, len(mo.cols)) for mo in judged]))
             for c in CUTS}
    return {"universe_min": int(size.min()), "universe_median": float(size.median()),
            "universe_max": int(size.max()), "months": len(judged),
            "high_group_median": group, "held_median": held}


def by_year(a: pd.Series, b: pd.Series) -> dict:
    """Compound return of each calendar year of two daily series, and the lead."""
    out = {}
    for year, x in a.groupby(a.index.year):
        y = b.loc[x.index]
        own, other = float((1 + x).prod() - 1), float((1 + y).prod() - 1)
        out[str(year)] = {"book": own, "base": other, "lead": own - other, "sessions": len(x)}
    return out


def statistics(books: dict, m, months: list, panel, *, pre=None) -> dict:
    """All numbers of one evaluation window."""
    ppy = panel.ppy
    head = books["book"].average.daily
    out: dict = {"window": [head.index[0], head.index[-1]], "n": len(head), "errors": []}
    paths = {"book": head}
    paths |= {k: books[k].average.daily for k in rule.GRID_BOOKS if k != "book"}
    paths["spy"] = books["spy"].daily
    attempt(out, "headline", lambda: path_block(head, ppy))
    attempt(out, "books", lambda: {k: path_block(d, ppy) for k, d in paths.items() if k != "book"})
    attempt(out, "cells", lambda: {
        k: {str(c["turnover_cut"]): path_block(r.daily, ppy)
            for c, r in zip(books[k].cells, books[k].results, strict=True)}
        for k in rule.GRID_BOOKS})
    attempt(out, "against", lambda: {k: versus(head, d, k, ppy)
                                     for k, d in paths.items() if k != "book"})
    attempt(out, "cells_against_own_group", lambda: {
        str(c): versus(a.daily, b.daily, "base", ppy)
        for c, a, b in zip(CUTS, books["book"].results, books["base"].results, strict=True)})
    attempt(out, "alpha_factors", lambda: factor_block(head, panel.extra.get("factors"), ppy))
    attempt(out, "turnover_a_month", lambda: {
        k: float(d["turnover"].groupby(d.index.to_period("M")).sum().mean())
        for k, d in paths.items()})
    attempt(out, "delisting", lambda: {
        f"{kind}_{label}": path_block(books[f"{kind}_{label}"].average.daily, ppy)
        for label in BESIDE for kind in ("book", "base")})
    fills = [f for f in fills_of(m, months) if m.days[f] >= head.index[0]]
    active = [mo for mo in months
              if mo.row + 1 < len(m.days) and m.days[mo.row + 1] >= head.index[0]]
    spreads: dict = {}

    def monthly():
        base_5 = {k: monthly_returns(d, m, fills, "net") for k, d in paths.items()}
        double = {k: monthly_returns(d, m, fills, "net_2x") for k, d in paths.items()}
        for other in paths:
            if other == "book":
                continue
            spreads[f"book_minus_{other}_5bp"] = base_5["book"] - base_5[other]
            spreads[f"book_minus_{other}_10bp"] = double["book"] - double[other]
        return {"mean_a_month_5bp": {k: float(v.mean()) for k, v in base_5.items()},
                "mean_a_month_10bp": {k: float(v.mean()) for k, v in double.items()},
                "differences": {k: series_stats(v) for k, v in spreads.items()}}
    attempt(out, "monthly", monthly)

    def lead():
        got = {}
        for label, a, b in (("all_names", "book", "base"),
                            ("without_technology", "book_no_technology",
                             "base_no_technology")):
            x = head if a == "book" else books[a].average.daily
            y = books[b].average.daily
            got[label] = {"by_year_5bp": by_year(x["net"], y["net"]),
                          "by_year_10bp": by_year(x["net_2x"], y["net_2x"]),
                          "against": versus(x, y, "base", ppy)}
        return got
    attempt(out, "lead_over_base", lead)
    ranks = rank_series(m, months, head.index[0], head.index[-1])
    attempt(out, "rank_correlations", lambda: rank_block(ranks))
    attempt(out, "names", lambda: names_block(m, active))
    attempt(out, "diagnostics", lambda: {
        k: {name: int(sum(r.diagnostics.get(name, 0) for r in
                          (books[k].results if isinstance(books[k], engine.GridResult)
                           else [books[k]])))
            for name in ("n_missing_prices", "n_skipped_orders", "n_delistings")}
        for k in (*rule.GRID_BOOKS, "spy")})
    sharpes = [stats.sharpe(r.daily["excess"], ppy)["sharpe"] for r in books["book"].results]
    attempt(out, "deflated_sharpe", lambda: stats.dsr(head["excess"], trial_sharpes=sharpes,
                                                      n_trials=2, ppy=ppy))
    attempt(out, "falsifiers_state_not_counted", lambda: {
        "correlation_difference_not_positive": bool(
            not (ranks[("high_two_fifths", 1)] - ranks[("low_two_fifths", 1)]).mean() > 0),
        "book_10bp_not_above_high_turnover": bool(not spreads["book_minus_base_10bp"].mean() > 0)})
    if pre is not None:
        line = validate.headline(pre, books["book"])

        def tiers():
            inputs = tier.from_results(
                pre, line, books["book"], benchmark=books["base"].average.daily["net"],
                prior_confirmed=None, tradable_declared=None,
                factors=panel.extra["factors"].reindex(line.daily.index))
            checked = tier.check(inputs)
            return {"tier_so_far": checked["tier"], "failed": checked["failed"],
                    "missing": checked["missing"], "inputs": asdict(inputs)}
        attempt(out, "tier_check", tiers)
        attempt(out, "confirmatory_p", lambda: confirm.confirmatory_p(
            pre, line, benchmark=books["base"].average.daily["net"]))
    return out


def run_period(panel, pre, *, team: str, purpose: str, other_purpose: str, on_result=None,
               bench: str = rule.BENCH, whole: bool = True) -> tuple:
    m, crosses, months = rule.build(panel, bench)
    books = run_books(panel, m, months, pre_costs=pre.costs, cash=pre.cash, team=team,
                      purpose=purpose, other_purpose=other_purpose, on_result=on_result)
    out = statistics(books, m, months, panel, pre=pre)
    if whole:
        attempt(out, "whole_shares", partial(whole_shares, panel, m, months,
                                             pre_costs=pre.costs, cash=pre.cash, team=team,
                                             purpose=other_purpose))
    return out, m, crosses, months


def summary(name: str, out: dict) -> str:
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, failed: "
             f"{out['errors']}"]
    if "error" not in out["headline"]:
        for label, p in {"book": out["headline"], **out["books"]}.items():
            lines.append(f"{label:14s} Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to "
                         f"{p['hi']:.3f}), compound {p['cagr']:.2%} / "
                         f"{p['cagr_double_cost']:.2%} at 10bp, turnover "
                         f"{p['turnover_a_year']:.1f}, cost {p['cost_a_year']:.2%}")
    return "\n".join(lines)


# ---------------------------------------------------------- made-up data (tests and --check)
def made_up_panel(**kwargs):
    """reversal_lowturn's made-up panel, with the ``tech`` column (sector 0 is technology)."""
    panel = base_report.made_up_panel(**kwargs)
    industry = panel.extra["industry"].copy()
    industry["tech"] = (industry["sector"] == 0).astype(float)
    from bench.panel import synthetic_panel
    return synthetic_panel(panel.prices, panel.rf, extra={**panel.extra, "industry": industry},
                           eval_start=panel.eval_start)
