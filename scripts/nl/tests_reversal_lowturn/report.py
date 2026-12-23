"""Probes, runs, saved paths and statistics of reversal_lowturn, shared by run_dev.py and
run_locked.py so that both stages produce the same numbers.

Books (registry hypothesis id): book H1 (grid: the two turnover cuts, headline their average),
spy C1_index, all C2_equal_universe, low C3_equal_low_turnover, plain C4_plain, control
C5_control; R_delisting_0 and R_delisting_100 (book and low), C8_whole_shares.
"""

from __future__ import annotations

from dataclasses import asdict
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from bench import confirm, engine, probes, registry, shares, stats, tier, validate
from tests_ndx_leaders.report import (
    attempt,
    cagr,
    factor_block,
    path_block,
    versus,
    write_json,
)
from tests_same_month_stocks.data import derive_actions

from . import data, rule

__all__ = ["CANDIDATE", "write_json", "probe_all", "run_books", "statistics", "code_state"]

CANDIDATE = "reversal_lowturn"
ROOT = Path(__file__).resolve().parents[3]
N_BOOT = 5000
SEED = 0
CUTS = (0.2, 0.4)
GRID = {"turnover_cut": list(CUTS)}
DELISTING = {"*": float(rule.CONFIG["delisting"]["headline"])}
BESIDE = {f"delisting_{abs(int(v * 100))}": {"*": float(v)}
          for v in rule.CONFIG["delisting"]["beside"]}
HYPOTHESIS = {"book": "H1", "low": "C3_equal_low_turnover", "plain": "C4_plain",
              "control": "C5_control", "all": "C2_equal_universe", "spy": "C1_index"}
FROZEN_CODE = ("scripts/nl/tests_reversal_lowturn", "config/research/reversal_lowturn.yaml",
               "scripts/nl/bench", "scripts/nl/tests_ndx_leaders", "scripts/nl/tests_mom_div",
               "scripts/nl/tests_learned_weights", "scripts/nl/tests_learned_weights_v2")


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


# ---------------------------------------------------------------------------------- probes
def probe_signals(bench: str) -> list[tuple]:
    out = [("book", c) for c in CUTS]
    out += [("low", 0.4), ("plain", 0.4), ("control", 0.4), ("all", 0.2), ("spy", 0.2)]
    return [(kind, {"kind": kind, "turnover_cut": cut, "bench": bench}) for kind, cut in out]


def probe_all(panel, bench: str = rule.BENCH, cuts: int = 12, books: tuple | None = None
              ) -> list[dict]:
    out = []
    for name, params in probe_signals(bench):
        if books is not None and name not in books:
            continue
        got = probes.lookahead(rule.signal, panel, params, cuts=cuts, seed=SEED)
        calendar = name == "spy"
        out.append({"book": name, "cut": params["turnover_cut"], "passed": got.passed,
                    "reacts": got.reacts, "calendar_only": calendar,
                    "ok": bool(got.passed and (got.reacts or calendar)), "message": got.message(),
                    "warnings": got.warnings, "errors": got.errors, "cuts": len(got.cuts)})
    return out


def probe_summary(rows: list[dict]) -> dict:
    return {"signals": len(rows), "all_ok": all(r["ok"] for r in rows),
            "passed": sum(r["passed"] for r in rows),
            "warnings": sorted({w for r in rows for w in r["warnings"]}),
            "errors": sum(len(r["errors"]) for r in rows)}


# ------------------------------------------------------------------------------------ runs
def _info(panel, team: str, hypothesis: str, purpose: str, params: dict, note: str = ""):
    if panel.kind == "synthetic":
        return None
    return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                          purpose=purpose, params=params, note=note)


def run_books(panel, m: rule.Market, crosses: list, *, pre_costs: dict, cash: str, team: str,
              purpose: str, other_purpose: str, on_result=None) -> dict:
    """Every book through the engine; a real panel writes one registry row per run."""
    costs = engine.Costs(**pre_costs)
    out: dict = {}

    def done(name: str, result):
        out[name] = result
        if on_result is not None:
            on_result(name, result)

    def grid_of(kind: str, delisting: dict, hypothesis: str, kind_purpose: str, label: str):
        return engine.run_grid(
            panel, lambda _panel, turnover_cut: rule.weights_of(m, crosses, kind, turnover_cut),
            GRID, costs, cash=cash, info=_info(panel, team, hypothesis, kind_purpose,
                                               {"book": label}),
            lag=1, missing="hold", delisting=delisting)

    for kind in rule.CUT_BOOKS:
        done(kind, grid_of(kind, DELISTING, HYPOTHESIS[kind],
                           purpose if kind == "book" else other_purpose, kind))
    for kind in ("all", "spy"):
        done(kind, engine.run_weights(
            panel, rule.weights_of(m, crosses, kind), costs, cash=cash, lag=1, missing="hold",
            delisting=DELISTING, info=_info(panel, team, HYPOTHESIS[kind], other_purpose,
                                            {"book": kind, "grid": GRID})))
    for label, delisting in BESIDE.items():
        for kind in ("book", "low"):
            done(f"{kind}_{label}", grid_of(kind, delisting, f"R_{label}", other_purpose,
                                            f"{kind}_{label}"))
    return out


def whole_shares(panel, m: rule.Market, crosses: list, books: dict, *, pre_costs: dict,
                 cash: str, team: str, purpose: str) -> dict:
    """The two cells of the rule in whole shares from 100,000 USD."""
    held = set()
    for cut in CUTS:
        frame = rule.weights_of(m, crosses, "book", cut)
        held |= {c for c in frame.columns if (frame[c] != 0).any()}
    names = sorted(held)
    adjusted = panel.prices[names]
    traded = panel.extra["close_raw"].reindex(index=panel.prices.index, columns=names)
    traded = traded.where(adjusted.notna() & (traded > 0))
    adjusted = adjusted.where(traded.notna())
    dividends, splits = derive_actions(adjusted, traded)
    out = {}
    for cut in CUTS:
        info = _info(panel, team, "C8_whole_shares", purpose,
                     {"turnover_cut": cut, "capital": 100000})
        got = shares.run_shares(
            traded, rule.weights_of(m, crosses, "book", cut)[names], engine.Costs(**pre_costs),
            rf=panel.rf, cash=cash, lag=1, dividends=dividends, splits=splits, missing="hold",
            delisting=DELISTING, panel=None if panel.kind == "synthetic" else panel, info=info,
            register=panel.kind != "synthetic")
        daily = got.daily
        out[str(cut)] = {**path_block(daily, panel.ppy), "comparison": got.comparison}
    return out


def save_paths(folder: Path, label: str, name: str, result) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    if isinstance(result, engine.GridResult):
        paths = {f"cut_{c['turnover_cut']}": r for c, r in zip(result.cells, result.results,
                                                               strict=True)}
        paths["average"] = result.average
    else:
        paths = {name: result}
    pd.concat({k: r.daily for k, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_{name}_daily.parquet")


# ------------------------------------------------------------------------------ statistics
def fills_of(m: rule.Market, crosses: list) -> list[int]:
    """Row of the fill after each decision that has one."""
    return [c.row + 1 for c in crosses if c.row + 1 < len(m.days)]


def months(daily: pd.DataFrame, m: rule.Market, fills: list[int], column: str) -> pd.Series:
    """Compound return of the days after one fill up to the next fill, indexed by the end."""
    out = {}
    for a, b in zip(fills[:-1], fills[1:], strict=True):
        part = daily[column].loc[m.days[a + 1] : m.days[b]]
        if len(part) == b - a:
            out[m.days[b]] = float(np.prod(1.0 + part.to_numpy()) - 1.0)
    return pd.Series(out, dtype=float)


def series_stats(x: pd.Series) -> dict:
    """Mean a month with its Newey-West t and a stationary bootstrap interval."""
    x = x.dropna()
    if len(x) < 6:
        return {"months": len(x)}
    v = x.to_numpy()
    block = stats.block_length(v, ppy=12)["block"]
    starts, lengths = stats.draw_blocks(len(v), N_BOOT, block, np.random.default_rng(SEED))
    total = np.concatenate([[0.0], np.cumsum(np.concatenate([v, v]))])
    draws = (total.take(starts + lengths) - total.take(starts)).sum(axis=1) / len(v)
    lo, hi = np.quantile(draws, [0.025, 0.975])
    return {"mean": float(v.mean()), "t": stats.mean_t(x, ppy=12)["t"], "lo": float(lo),
            "hi": float(hi), "months": len(v), "share_positive": float((v > 0).mean())}


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 5:
        return float("nan")
    ra, rb = pd.Series(a[ok]).rank().to_numpy(), pd.Series(b[ok]).rank().to_numpy()
    return float(np.corrcoef(ra, rb)[0, 1])


def rank_series(m: rule.Market, crosses: list, first, last) -> pd.DataFrame:
    """Monthly Spearman correlations of -S, -IRR and -R with the return of the k-th month after
    the fill, per group; columns (measure, group, k), indexed by the end of the return window,
    kept if that lies in ``first``..``last``."""
    fills = fills_of(m, crosses)
    delisting = DELISTING["*"]
    rows: dict[tuple, dict] = {}
    for n, c in enumerate(crosses):
        if not len(c.cols):
            continue
        names = m.names[c.cols]
        high = rule.ordered(names, -c.to, rule.ceil_share(0.2, len(c.cols)))
        groups = {"low_two_fifths": rule.low_turnover(names, c.to, 0.4),
                  "low_fifth": rule.low_turnover(names, c.to, 0.2),
                  "universe": np.arange(len(c.cols)), "high_fifth": high}
        for k in (1, 2, 3):
            if n + k >= len(fills):
                break
            start, stop = fills[n + k - 1], fills[n + k]
            end = m.days[stop]
            if not first <= end <= last:
                continue
            fwd = rule.forward_returns(m, start, stop, c.cols, delisting)
            for measure, values in (("S", c.s), ("IRR", c.irr), ("R", c.r)):
                for group, pick in groups.items():
                    rows.setdefault((measure, group, k), {})[end] = spearman(-values[pick],
                                                                             fwd[pick])
    return pd.DataFrame(rows).sort_index()


def rank_block(table: pd.DataFrame) -> dict:
    out: dict = {f"{s}|{g}|month_{k}": series_stats(table[(s, g, k)]) for s, g, k in table.columns}
    for k in (1, 2, 3):
        if ("S", "low_two_fifths", k) not in table.columns:
            continue
        base = table[("S", "low_two_fifths", k)]
        out[f"paired_low_two_fifths_minus_high_fifth|month_{k}"] = series_stats(
            base - table[("S", "high_fifth", k)])
        out[f"paired_S_minus_IRR|month_{k}"] = series_stats(
            base - table[("IRR", "low_two_fifths", k)])
        out[f"paired_S_minus_R|month_{k}"] = series_stats(base - table[("R", "low_two_fifths", k)])
    return out


def names_block(m: rule.Market, crosses: list) -> dict:
    judged = [c for c in crosses if len(c.cols)]
    size = pd.Series([len(c.cols) for c in judged])
    held = {str(cut): float(np.median([len(rule.select(m, c, "book", cut)) for c in judged]))
            for cut in CUTS}
    return {"universe_min": int(size.min()), "universe_median": float(size.median()),
            "universe_max": int(size.max()), "months": len(judged),
            "held_median": held}


def stress_block(m: rule.Market, crosses: list, vix: pd.Series, ranks: pd.DataFrame,
                 spreads: dict, fills: list[int]) -> dict:
    """Readings 2 and 4 inside and outside the months with VIX >= 25 on the decision day."""
    stressed = {}
    rows = [c.row for c in crosses]
    for n, row in enumerate(rows):
        if n + 1 < len(fills):
            stressed[m.days[fills[n + 1]]] = bool(
                vix.asof(m.days[row]) >= rule.CONFIG["stress_vix"])
    flag = pd.Series(stressed)
    out: dict = {}
    inside = flag.reindex(ranks.index).fillna(False).astype(bool)
    for name, key in (("rank_S_low_two_fifths", ("S", "low_two_fifths", 1)),):
        x = ranks[key]
        out[name] = {"inside": series_stats(x[inside]), "outside": series_stats(x[~inside]),
                     "months_inside": int(inside.sum()), "months": int(len(inside))}
    for name, x in spreads.items():
        mask = flag.reindex(x.index).fillna(False).astype(bool)
        total = float(x.sum())
        out[name] = {"inside": series_stats(x[mask]), "outside": series_stats(x[~mask]),
                     "months_inside": int(mask.sum()), "months": int(len(x)),
                     "share_of_lead_from_stress": float(x[mask].sum() / total) if total else None,
                     "sum_inside": float(x[mask].sum()), "sum_all": total}
    return out


def statistics(books: dict, m: rule.Market, crosses: list, panel, *, pre=None) -> dict:
    """All numbers of one evaluation window."""
    ppy = panel.ppy
    head = books["book"].average.daily
    out: dict = {"window": [head.index[0], head.index[-1]], "n": len(head), "errors": []}
    paths = {"book": head}
    paths |= {k: books[k].average.daily for k in ("low", "plain", "control")}
    paths |= {k: books[k].daily for k in ("all", "spy")}
    attempt(out, "headline", lambda: path_block(head, ppy))
    attempt(out, "books", lambda: {k: path_block(d, ppy) for k, d in paths.items() if k != "book"})
    attempt(out, "cells", lambda: {
        k: {str(c["turnover_cut"]): path_block(r.daily, ppy)
            for c, r in zip(books[k].cells, books[k].results, strict=True)}
        for k in rule.CUT_BOOKS})
    attempt(out, "against", lambda: {k: versus(head, d, k, ppy)
                                     for k, d in paths.items() if k != "book"})
    attempt(out, "cells_against_own_group", lambda: {
        str(cut): versus(a.daily, b.daily, "low", ppy)
        for cut, a, b in zip(CUTS, books["book"].results, books["low"].results, strict=True)})
    attempt(out, "alpha_factors", lambda: factor_block(head, panel.extra.get("factors"), ppy))
    attempt(out, "turnover_a_month", lambda: {
        k: float(d["turnover"].groupby(d.index.to_period("M")).sum().mean())
        for k, d in paths.items()})
    attempt(out, "delisting", lambda: {
        f"{kind}_{label}": path_block(books[f"{kind}_{label}"].average.daily, ppy)
        for label in BESIDE for kind in ("book", "low")})
    fills = fills_of(m, crosses)
    fills = [f for f in fills if m.days[f] >= head.index[0]]
    active = [c for c in crosses if c.row + 1 < len(m.days) and m.days[c.row + 1] >= head.index[0]]
    spreads: dict = {}

    def monthly():
        table = {k: months(d, m, fills, "net_2x") for k, d in paths.items()}
        base = {k: months(d, m, fills, "net") for k, d in paths.items()}
        for other in ("low", "plain", "spy", "all"):
            spreads[f"book_minus_{other}_5bp"] = base["book"] - base[other]
            spreads[f"book_minus_{other}_10bp"] = table["book"] - table[other]
        return {"mean_a_month_10bp": {k: float(v.mean()) for k, v in table.items()},
                "mean_a_month_5bp": {k: float(v.mean()) for k, v in base.items()},
                "differences": {k: series_stats(v) for k, v in spreads.items()}}
    attempt(out, "monthly", monthly)
    ranks = rank_series(m, crosses, head.index[0], head.index[-1])
    attempt(out, "rank_correlations", lambda: rank_block(ranks))
    attempt(out, "stress", lambda: stress_block(
        m, active, panel.extra["vix"], ranks,
        {k: v for k, v in spreads.items() if k.startswith(("book_minus_low", "book_minus_spy"))},
        fills))
    attempt(out, "names", lambda: names_block(m, active))
    attempt(out, "diagnostics", lambda: {
        k: {name: int(sum(r.diagnostics.get(name, 0) for r in
                          (books[k].results if isinstance(books[k], engine.GridResult)
                           else [books[k]])))
            for name in ("n_missing_prices", "n_skipped_orders", "n_delistings")}
        for k in (*rule.CUT_BOOKS, "all", "spy")})
    sharpes = [stats.sharpe(r.daily["excess"], ppy)["sharpe"] for r in books["book"].results]
    attempt(out, "deflated_sharpe", lambda: {
        str(n): stats.dsr(head["excess"], trial_sharpes=sharpes, n_trials=n, ppy=ppy)
        for n in (2, 42)})
    attempt(out, "falsifiers_state_not_counted", lambda: {
        "rank_correlation_not_positive": bool(ranks[("S", "low_two_fifths", 1)].mean() <= 0),
        "book_10bp_not_above_low_turnover": bool(spreads["book_minus_low_10bp"].mean() <= 0)})
    if pre is not None:
        line = validate.headline(pre, books["book"])

        def tiers():
            inputs = tier.from_results(
                pre, line, books["book"], benchmark=books["low"].average.daily["net"],
                prior_confirmed=None, tradable_declared=None,
                factors=panel.extra["factors"].reindex(line.daily.index))
            checked = tier.check(inputs)
            return {"tier_so_far": checked["tier"], "failed": checked["failed"],
                    "missing": checked["missing"], "inputs": asdict(inputs)}
        attempt(out, "tier_check", tiers)
        attempt(out, "confirmatory_p", lambda: confirm.confirmatory_p(
            pre, line, benchmark=books["low"].average.daily["net"]))
    return out


def run_period(panel, pre, *, team: str, purpose: str, other_purpose: str, on_result=None,
               bench: str = rule.BENCH, whole: bool = True) -> tuple[dict, rule.Market, list]:
    m = rule.market_of(panel, bench)
    crosses = rule.cross_sections(m)
    books = run_books(panel, m, crosses, pre_costs=pre.costs, cash=pre.cash, team=team,
                      purpose=purpose, other_purpose=other_purpose, on_result=on_result)
    out = statistics(books, m, crosses, panel, pre=pre)
    if whole:
        attempt(out, "whole_shares", partial(whole_shares, panel, m, crosses, books,
                                             pre_costs=pre.costs, cash=pre.cash, team=team,
                                             purpose=other_purpose))
    return out, m, crosses


def summary(name: str, out: dict) -> str:
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, failed: "
             f"{out['errors']}"]

    def line(label, p):
        lines.append(f"{label:10s} Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to {p['hi']:.3f}), "
                     f"compound {p['cagr']:.2%} / {p['cagr_double_cost']:.2%} at 10bp, "
                     f"turnover {p['turnover_a_year']:.1f}, cost {p['cost_a_year']:.2%}")
    if "error" not in out["headline"]:
        line("book", out["headline"])
        for k, p in out["books"].items():
            line(k, p)
    return "\n".join(lines)


__all__ += ["cagr", "probe_summary", "save_paths", "run_period", "summary", "results_dir",
            "private_dir", "CUTS", "series_stats"]


# ---------------------------------------------------------- made-up data (tests and --check)
def made_up_panel(first: str = "2009-01-02", last: str = "2012-12-31",
                  eval_start: str = "2011-01-03", names: int = 60, seed: int = 0):
    """A panel with the shape of the real one; instruments start with SYN."""
    from bench.panel import synthetic_panel
    from tests_mom_div import nyse_calendar

    days = nyse_calendar.planned_sessions(first, last)
    rng = np.random.default_rng(seed)
    labels = [f"SYN{k:02d}" for k in range(names)]
    market = rng.normal(0.0003, 0.01, len(days))
    prices = pd.DataFrame(50.0 * np.exp(np.cumsum(market[:, None] + rng.normal(
        0.0, 0.015, (len(days), names)), axis=0)), index=days, columns=labels)
    prices.iloc[len(days) - 300 :, 5] = np.nan                  # a series that ends
    prices["SYN_SPY"] = 100.0 * np.exp(np.cumsum(market))
    frame = lambda v: pd.DataFrame(v, index=days, columns=labels)  # noqa: E731
    raw = prices[labels].copy()
    dollar = frame(rng.uniform(3e7, 3e8, (len(days), names))).where(raw.notna())
    cum = frame(np.ones((len(days), names)))
    cum.iloc[600:, 2] = 2.0
    ends = days[month_ends(days)]
    cik = pd.DataFrame(np.tile(np.arange(1, names + 1, dtype=float), (len(ends), 1)),
                       index=pd.DatetimeIndex(ends, name="date"), columns=labels)
    quarters = pd.date_range("2008-12-01", last, freq="QS")
    ids = np.arange(1, names + 1, dtype=float)
    repeat = lambda values: np.tile(values, len(quarters))  # noqa: E731
    dates = np.repeat(quarters.to_numpy(), names)
    shares = pd.DataFrame({"cik": repeat(ids), "available": dates,
                           "n": repeat(rng.uniform(1e8, 1e9, names))})
    industry = pd.DataFrame({"cik": ids, "available": pd.Timestamp("2008-01-02"),
                             "industry": (ids % 8), "sector": (ids % 3)})
    events = pd.DataFrame({"cik": repeat(ids),
                           "available": dates + rng.integers(0, 80, len(dates)).astype(
                               "timedelta64[D]")})
    events = events[events["available"] <= days[-1]].reset_index(drop=True)
    vix = pd.Series(rng.uniform(12, 35, len(days)), index=days.rename("date"), name="vix")
    factors = pd.DataFrame(rng.normal(0.0, 0.005, (len(days), 7)), index=days,
                           columns=["mkt_rf", "smb", "hml", "rmw", "cma", "mom", "st_rev"])
    return synthetic_panel(
        prices, pd.Series(0.00005, index=days),
        extra={"member": frame(np.ones((len(days), names), dtype=bool)), "close_raw": raw,
               "dollar_volume": dollar, "split_cum": cum, "cik": cik, "shares": shares,
               "industry": industry, "events": events, "vix": vix, "factors": factors},
        eval_start=eval_start)


def month_ends(days: pd.DatetimeIndex) -> np.ndarray:
    from tests_learned_weights.rule import month_end_rows
    return month_end_rows(days)
