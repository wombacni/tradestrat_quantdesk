"""Probes, runs, saved paths and statistics of slope_rank on a US member panel (and, without the
board, on the industry panel), shared by run_dev.py, run_locked.py and run_replication.py.

Books (registry hypothesis id):
    rule        H1                  the rule; resize phases 0 and 1, headline = their mean
    market      C1_index            the index instrument (SPY), reset monthly
    exposure    C2_index_at_exposure   the same at the headline's average exposure
    equal       C3_equal_weight     the headline's names at equal weights, same sum (two phases)
    no_filter   C4_no_index_filter  the rule without the index condition (two phases)
    plain       C5_plain_12_1       12-1 momentum, same count and sum (two phases)
    board       C6_ndx_leaders_board   ndx_leaders' board on S&P 500 members, unchanged
    *_d0        ..._delisting_0     rule and plain with 0% for a held series that ends
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from bench import engine, probes, registry, stats
from tests_ndx_leaders import report as base
from tests_ndx_leaders import rule as ndx

from . import data, rule

CANDIDATE = "slope_rank"
ROOT = Path(__file__).resolve().parents[3]
SEED = base.SEED
PHASES = (0, 1)
CELLS = [{"resize_phase": p} for p in PHASES]
# every row of a book that is no cell of the grid holds the grid: a locked panel accepts no other
GRID = {"resize_phase": list(PHASES)}
FROZEN_CODE = ("scripts/nl/tests_slope_rank", "config/research/slope_rank.yaml", "scripts/nl/bench",
               "scripts/nl/tests_ndx_leaders", "scripts/nl/tests_learned_weights_v2",
               "config/research/ndx_leaders.yaml", "config/research/learned_weights_v2.yaml",
               "scripts/nl/tests_mom_div/stockpanel.py",
               "scripts/nl/tests_mom_div/nyse_calendar.py",
               "scripts/nl/tests_mom_div/price_corrections.yaml")
DELISTING = {"*": float(rule.CONFIG["delisting"]["headline"])}
DELISTING_BESIDE = {"*": float(rule.CONFIG["delisting"]["beside"])}
INDEX_BPS = float(rule.CONFIG["index_bps"])
TWO_PHASE = ("rule", "equal", "no_filter", "plain")
IDS = {"rule": "H1", "market": "C1_index", "exposure": "C2_index_at_exposure",
       "equal": "C3_equal_weight", "no_filter": "C4_no_index_filter", "plain": "C5_plain_12_1",
       "board": "C6_ndx_leaders_board"}
write_json, attempt = base.write_json, base.attempt


@dataclass(frozen=True)
class Spec:
    name: str
    bench: str
    first_fill: str
    board_first_fill: str | None = None


US = Spec("sp500", data.BENCH, "2002-01-02", str(rule.CONFIG["board_first_fill"]))


@dataclass
class Phases:
    """A book in its two resize phases; ``average`` is the headline."""

    grid: engine.GridResult
    decisions: dict

    @property
    def average(self):
        return self.grid.average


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


def costs_of(pre_costs: dict, spec: Spec) -> engine.Costs:
    bps = {"*": float(pre_costs["bps"]["*"]), spec.bench: float(pre_costs["bps"].get("SPY", 5))}
    return engine.Costs(bps=bps, borrow_bps=float(pre_costs.get("borrow_bps", 50.0)),
                        financing_spread=float(pre_costs.get("financing_spread", 0.025)))


# ---------------------------------------------------------------------------------- probes
def probe_signals(spec: Spec) -> list[tuple]:
    common = {"first_fill": spec.first_fill, "bench": spec.bench}
    out = [("rule", rule.signal, {**common, "kind": "rule", "resize_phase": p}) for p in PHASES]
    out += [(k, rule.signal, {**common, "kind": k, "resize_phase": 0})
            for k in ("no_filter", "equal", "plain")]
    out.append(("market", rule.signal, {**common, "kind": "market", "exposure": 0.7}))
    if spec.board_first_fill:
        out.append(("board", ndx.signal, {"book_kind": "board", "session": 1, "bench": spec.bench,
                                          "first_fill": spec.board_first_fill}))
    return out


def probe_all(panel, spec: Spec, cuts: int = 8, books: tuple | None = None) -> list[dict]:
    """The look-ahead probe. Weights only, no performance. The market book follows the calendar
    and the headline's decision dates only."""
    out = []
    for name, function, params in probe_signals(spec):
        if books is not None and name not in books:
            continue
        got = probes.lookahead(function, panel, params, cuts=cuts, seed=SEED)
        calendar = name == "market"
        out.append({"book": name, "phase": params.get("resize_phase"), "passed": got.passed,
                    "reacts": got.reacts, "calendar_only": calendar,
                    "ok": bool(got.passed and (got.reacts or calendar)), "message": got.message(),
                    "warnings": got.warnings, "errors": got.errors, "reacts_to": got.reacts_to,
                    "cuts": len(got.cuts)})
    return out


probe_summary = base.probe_summary


# ------------------------------------------------------------------------------------ runs
def run_books(panel, spec: Spec, *, pre_costs: dict, cash: str, team: str, purpose: str,
              other_purpose: str, exposure: float | None = None, on_result=None) -> dict:
    """Every book through the engine; a real panel writes one registry row per path.
    ``exposure``: the frozen exposure of row 2; None: this window's own (development)."""
    real = panel.kind != "synthetic"

    def info(hypothesis: str, params: dict, kind: str, note: str = ""):
        if not real:
            return None
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                              purpose=kind, params=params, note=note)

    def save(name, result):
        out[name] = result
        if on_result is not None:
            on_result(name, result)

    market = rule.market_of(panel, spec.bench)
    feats = rule.features(market)
    costs = costs_of(pre_costs, spec)
    run = dict(costs=costs, cash=cash, lag=1, missing="hold")
    walks = {p: rule.walk(market, feats, p, spec.first_fill) for p in PHASES}
    free = {p: rule.walk(market, feats, p, spec.first_fill, use_filter=False) for p in PHASES}
    frames = {
        "rule": {p: walks[p][0] for p in PHASES},
        "equal": {p: rule.equal_weights_book(market, walks[p][1]) for p in PHASES},
        "no_filter": {p: free[p][0] for p in PHASES},
        "plain": {p: rule.plain_book(market, feats, walks[p][1]) for p in PHASES},
    }
    notes = {p: walks[p][1] for p in PHASES}

    def two(name: str, kind_of: str, delisting: dict, label: str = "") -> Phases:
        key = IDS[name] + label
        results = [engine.run_weights(panel, frames[name][p], **run, delisting=delisting,
                                      info=info(key, {"resize_phase": p}, kind_of))
                   for p in PHASES]
        whole = info(key, {"grid": GRID}, kind_of,
                     "mean of the two resize phases")
        grid = engine.collect(CELLS, results, whole)
        if whole is not None and engine.check_run(panel, whole, True):
            x = grid.average.daily["excess"]
            engine.register_run(whole, panel.dataset, x.index, x.to_numpy(), panel.ppy,
                                "mean of the two resize phases")
        return Phases(grid, notes if name != "no_filter" else {p: free[p][1] for p in PHASES})

    out: dict = {}
    save("rule", two("rule", purpose, DELISTING))
    for name in ("equal", "no_filter", "plain"):
        save(name, two(name, other_purpose, DELISTING))
    own = float(out["rule"].average.daily["exposure"].mean())
    exposure = own if exposure is None else float(exposure)
    for name, size, label in (("market", 1.0, spec.bench),
                              ("exposure", exposure, f"{spec.bench}_at_exposure"),
                              ("exposure_own", own, f"{spec.bench}_at_own_exposure")):
        if name == "exposure_own" and abs(own - exposure) < 1e-12:
            continue
        key = IDS.get(name, IDS["exposure"] + "_own")
        save(name, engine.run_weights(
            panel, rule.market_book(market, notes[0], size), **run, delisting=DELISTING,
            info=info(key, {"book": label, "exposure": round(size, 6), "grid": GRID},
                      other_purpose)))
    out["exposure_used"], out["own_exposure"] = exposure, own
    if spec.board_first_fill:
        save("board", run_board(panel, spec, run, info, other_purpose))
    ended = sum(r.diagnostics.get("n_delistings", 0)
                for k in ("rule", "plain") for r in out[k].grid.results)
    out["series_ended_while_held"] = int(ended)
    if ended:
        for name in ("rule", "plain"):
            save(f"{name}_d0", two(name, other_purpose, DELISTING_BESIDE, "_delisting_0"))
    return out


def run_board(panel, spec: Spec, run: dict, info, purpose: str) -> engine.Result:
    """Row 6: ndx_leaders' board (mean of the single-date and four-tranche forms)."""
    sessions = tuple(ndx.FORMS["four_tranche"])
    m = ndx.market_of(panel, spec.bench)
    results = {s: engine.run_weights(
        panel, ndx.book(m, s, spec.board_first_fill, kind="board")[0], **run, delisting=DELISTING,
        info=info(IDS["board"], {"fill_session": s, "grid": GRID}, purpose)) for s in sessions}
    four = engine.collect([{"fill_session": s} for s in sessions],
                          [results[s] for s in sessions]).average
    whole = info(IDS["board"], {"form": "mean", "grid": GRID}, purpose,
                 "single date and four tranches")
    board = engine.collect([{"form": "single_date"}, {"form": "four_tranche"}],
                           [results[sessions[0]], four], whole).average
    if whole is not None and engine.check_run(panel, whole, True):
        x = board.daily["excess"]
        engine.register_run(whole, panel.dataset, x.index, x.to_numpy(), panel.ppy,
                            "mean of the two forms")
    return board


def save_paths(folder: Path, label: str, name: str, result) -> None:
    """Daily columns, held weights and decisions of a book as parquet (never committed)."""
    folder.mkdir(parents=True, exist_ok=True)
    if isinstance(result, Phases):
        paths = {f"phase_{p}": r for p, r in zip(PHASES, result.grid.results, strict=True)}
        paths["average"] = result.average
        result.average.held.to_parquet(folder / f"{label}_{name}_held.parquet")
        if name == "rule":
            for p, notes in result.decisions.items():
                table = pd.DataFrame([{k: v for k, v in n.items() if k not in ("row", "weights")}
                                      for n in notes])
                table.to_parquet(folder / f"{label}_{name}_decisions_phase_{p}.parquet")
    else:
        paths = {name: result}
    pd.concat({k: r.daily for k, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_{name}_daily.parquet")


# ------------------------------------------------------------------------------ statistics
def daily_of(book) -> pd.DataFrame:
    return book.average.daily if isinstance(book, Phases) else book.daily


def book_block(book, ppy: int, bench: str) -> dict:
    daily = daily_of(book)
    out = base.path_block(daily, ppy)
    held = book.average.held if isinstance(book, Phases) else book.held
    results = book.grid.results if isinstance(book, Phases) else [book]
    out["names_held_mean"] = float(np.mean([r.daily["n_pos"].mean() for r in results]))
    out["largest_weight"] = float(held.drop(columns=[bench], errors="ignore").max().max())
    return out


def turnover_block(rule_book: Phases, first: pd.Timestamp, ppy: int) -> dict:
    """The turnover the rule asks for, and what the engine traded (the difference is the one-day
    move of untraded names, traded back in weeks with a trade)."""
    out = {}
    for p, result in zip(PHASES, rule_book.grid.results, strict=True):
        days = result.daily.index
        notes = [n for n in rule_book.decisions[p] if first <= n["fill"] <= days[-1]]
        asked = sum(n["intended"] for n in notes) / len(days) * ppy
        done = float(result.daily["turnover"].mean() * ppy)
        out[str(p)] = {"engine_a_year": done, "asked_a_year": float(asked),
                       "traded_back_a_year": float(done - asked),
                       "buys_a_year": float(sum(n["bought"] for n in notes) / len(days) * ppy),
                       "weeks_up_share": float(np.mean([n["up"] for n in notes])),
                       "gross_mean": float(np.mean([n["gross"] for n in notes]))}
    return out


def diagnostics_block(books: dict) -> dict:
    out = {}
    for name, book in books.items():
        if isinstance(book, Phases):
            results = book.grid.results
        elif isinstance(book, engine.Result):
            results = [book]
        else:
            continue
        keys = ("n_missing_prices", "n_skipped_orders", "n_unfilled", "n_delistings")
        out[name] = {k: int(sum(r.diagnostics.get(k, 0) for r in results)) for k in keys}
        out[name]["ended"] = sorted({(d["instrument"], d["date"]) for r in results
                                     for d in r.diagnostics.get("delistings", [])})
    return out


def statistics(books: dict, spec: Spec, *, ppy: int, factors: pd.DataFrame | None = None) -> dict:
    """All numbers of one evaluation window."""
    head = books["rule"].average.daily
    out: dict = {"set": spec.name, "window": [head.index[0], head.index[-1]], "n": len(head),
                 "ppy": ppy, "exposure_of_row_2": books["exposure_used"],
                 "own_exposure": books["own_exposure"], "errors": []}
    attempt(out, "headline", lambda: book_block(books["rule"], ppy, spec.bench))
    attempt(out, "phases", lambda: {str(p): base.path_block(r.daily, ppy) for p, r in zip(
        PHASES, books["rule"].grid.results, strict=True)})
    for name in [k for k in ("market", "exposure", "exposure_own", "equal", "no_filter", "plain",
                             "board") if k in books]:
        attempt(out, name, lambda n=name: book_block(books[n], ppy, spec.bench))
        attempt(out, f"headline_against_{name}",
                lambda n=name: base.versus(head, daily_of(books[n]), n, ppy))
    attempt(out, "alpha_factors", lambda: base.factor_block(head, factors, ppy))
    attempt(out, "turnover", lambda: turnover_block(books["rule"], head.index[0], ppy))
    for name in ("rule_d0", "plain_d0"):
        if name in books:
            attempt(out, name, lambda n=name: base.path_block(daily_of(books[n]), ppy))
    out["series_ended_while_held"] = books["series_ended_while_held"]
    shown = [k for k in ("market", "exposure", "equal", "no_filter", "plain", "board")
             if k in books]
    paths = {"headline": head} | {n: daily_of(books[n]) for n in shown}
    attempt(out, "years", lambda: base.year_block(paths, ppy))
    attempt(out, "diagnostics", lambda: diagnostics_block(books))
    return out


def falsifiers(out: dict) -> dict:
    """The two pre-registered falsifiers on one window (they count in the locked period only)."""
    gap = out["headline_against_exposure"]["return_difference_double_cost"]["mean_a_year"]
    ours, plain = out["headline"]["sharpe_double_cost"], out["plain"]["sharpe_double_cost"]
    return {"f1_return_minus_index_at_exposure_double_cost": gap, "f1_met": bool(not gap > 0),
            "f2_sharpe_double_cost": {"headline": ours, "plain": plain},
            "f2_met": bool(not ours > plain)}


def summary_lines(name: str, out: dict) -> str:
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, {out['n']} "
             f"days; failed blocks: {out['errors']}"]
    for key in ("headline", "market", "exposure", "exposure_own", "equal", "no_filter", "plain",
                "board"):
        p = out.get(key)
        if p and "error" not in p:
            lines.append(f"{key:14s} excess Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to "
                         f"{p['hi']:.3f}), compound {p['cagr']:.2%}, largest loss "
                         f"{p['largest_loss']:.1%}, turnover {p['turnover_a_year']:.2f}, "
                         f"exposure {p['mean_exposure']:.2f}, names {p['names_held_mean']:.1f}")
    return "\n".join(lines)


def paired(a: pd.DataFrame, b: pd.DataFrame, ppy: int) -> dict:
    return stats.bootstrap_sharpe_diff(a["excess"], b["excess"], seed=SEED, ppy=ppy)


# ------------------------------------------------------------------------------ made-up data
def made_up_us(first: str = "2009-01-02", last: str = "2012-12-31", eval_start: str = "2010-03-01",
               names: int = 140, seed: int = 0):
    """``(panel, spec)`` with the shape of the member panel, made-up prices."""
    from bench.panel import synthetic_panel
    from tests_mom_div import nyse_calendar

    days = nyse_calendar.planned_sessions(first, last)
    rng = np.random.default_rng(seed)
    market = rng.normal(0.0004, 0.01, len(days))
    own = rng.normal(0.0, 0.012, (len(days), names)) + rng.normal(0.0004, 0.0012, names)
    labels = [f"SYN{k:03d}" for k in range(names)]
    close = pd.DataFrame(50.0 * np.exp(np.cumsum(market[:, None] + own, axis=0)), index=days,
                         columns=labels)
    close.iloc[500:504, 3] = np.nan                     # a short gap
    close.iloc[len(days) - 200:, 5] = np.nan            # a series that ends
    close.iloc[:200, 7] = np.nan                        # a late start
    spread = np.abs(rng.normal(0.0, 0.008, close.shape))
    high, low = close * (1 + spread), close * (1 - spread)
    member = pd.DataFrame(True, index=days, columns=labels)
    member.iloc[600:, 11] = False
    prices = close.copy()
    prices["SYN_SPY"] = 100.0 * np.exp(np.cumsum(market))
    trend = prices["SYN_SPY"].rename("close")
    trend.index.name = "date"
    factors = pd.DataFrame(rng.normal(0.0, 0.006, (len(days), 6)), index=days,
                           columns=["mkt_rf", "smb", "hml", "rmw", "cma", "mom"])
    rf = pd.Series(0.00008, index=days)
    panel = synthetic_panel(prices, rf, extra={"member": member, "high": high, "low": low,
                                               "close_raw": close.copy(), "trend": trend,
                                               "factors": factors}, eval_start=eval_start)
    return panel, Spec("made_up", "SYN_SPY", eval_start, eval_start)
