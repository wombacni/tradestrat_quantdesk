"""Runs and numbers of path_shape, shared by the three runners. The statistics are imported from
``tests_learned_weights.report``; written here is what carries this candidate's id and rows.

The order is part of the rule: :func:`stop_reading` uses no return and is read first; only if it
does not stop may the rank readings and :func:`books_reading` be called."""

from __future__ import annotations

import subprocess
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from bench import engine, probes, registry
from tests_learned_weights import report as base
from tests_learned_weights_v2 import report as v2_report

from . import data, rule

CANDIDATE = "path_shape"
ROOT = Path(__file__).resolve().parents[3]
BENCH_MADE_UP = base.MADE_UP_BENCH
HEADLINE_DELISTING = float(rule.CONFIG["delisting"]["headline"])
BESIDE = [float(v) for v in rule.CONFIG["delisting"]["beside"]]
STOP = rule.CONFIG["stop"]
FROZEN_CODE = ("scripts/nl/tests_path_shape", "config/research/path_shape.yaml",
               *v2_report.FROZEN_CODE)
(write_json, rounded, day_text, months_of, mean_block, save_paths, path_block, versus, attempt,
 factor_block, delisted_while_held, foreign_delisting) = (
    base.write_json, base.rounded, base.day_text, base.months_of, base.mean_block,
    base.save_paths, base.path_block, base.versus, base.attempt, base.factor_block,
    base.delisted_while_held, base.foreign_delisting)
priors_of = base.priors_of
#: comparison rows: book (or variant) and its registry hypothesis
COMPARISONS = {rule.MOM_ONLY: "C1_momentum_12_1", rule.EQUAL: "C2_equal_weight",
               rule.INDEX: "C3_index_fund", "linear": "C4_linear_12",
               "store": "C5_trained_from_2001"}


def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def private_dir() -> Path:
    return data.store_dir() / "nl_results" / CANDIDATE


def code_state() -> dict:
    """The commit and any uncommitted change in the frozen code (imported parents included)."""
    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        if done.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout.strip()
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *FROZEN_CODE).splitlines()}


def probe(panel, priors, bench: str = rule.BENCH, cuts: int = 8) -> dict:
    """The look-ahead probe on all books and forecast values at once."""
    signal = partial(rule.probe_signal, priors=tuple(priors), bench=bench)
    got = probes.lookahead(signal, panel, {}, cuts=cuts)
    return {"ok": bool(got.ok), "passed": bool(got.passed), "reacts": bool(got.reacts),
            "message": got.message(), "cuts": got.cuts, "differences": got.differences,
            "errors": got.errors, "reacts_to": got.reacts_to, "not_probed": got.not_probed,
            "warnings": got.warnings}


# ------------------------------------------------------------------------------ reading 1
def stop_reading(panel, model: dict, priors) -> dict:
    """The first falsifier: the mean over the period's months of the rank correlation of each
    cell's forecast with 12-1 momentum. Stops if the 60-month cell is above the limit."""
    market, scored = model["market"], model["scored"]
    table = rule.with_momentum(market, scored, priors)
    table = table[months_of(panel, market, scored)]
    means = table.mean()
    cell = rule.cell_name(STOP["cell"])
    return {"months": int(len(table)),
            "mean_rank_correlation_with_momentum": {k: float(v) for k, v in means.items()},
            "learned": float(means.mean()),
            "lowest_month": {k: float(v) for k, v in table.min().items()},
            "highest_month": {k: float(v) for k, v in table.max().items()},
            "by_year": {str(y): {k: float(v) for k, v in g.mean().items()}
                        for y, g in table.groupby(table.index.year)},
            "deciding_cell": cell, "limit": float(STOP["limit"]),
            "stop": bool(means[cell] > float(STOP["limit"]))}


# ------------------------------------------------------------------------- readings 2 and 3
def rank_table(panel, model: dict, priors) -> pd.DataFrame:
    market, scored = model["market"], model["scored"]
    table = rule.rank_correlations(scored, rule.base.realised_returns(market, scored), priors)
    return table[(table.index >= panel.eval_start) & (table.index <= panel.eval_end)]


def rank_block(table: pd.DataFrame, priors) -> dict:
    """Readings 2 and 3 from the monthly rank correlations of one period."""
    out = {"months": int(len(table)),
           "first_return_end": day_text(table.index[0]) if len(table) else None,
           "last_return_end": day_text(table.index[-1]) if len(table) else None,
           "stocks_per_month_median": float(table["n"].median()) if len(table) else None}
    if len(table) < 12:
        return out | {"error": "fewer than 12 months"}
    names = [n for n in ("learned", "linear", "store") if n in table]
    cells = [c for c in (rule.cell_name(m) for m in priors) if c in table]
    for name in (*names, rule.MOM_ONLY, *cells):
        out[name] = mean_block(table[name])
    out["paired"] = {f"learned_minus_{o}": mean_block(table["learned"] - table[o])
                     for o in (rule.MOM_ONLY, "linear", "store") if o in table}
    out["after_momentum"] = {n: mean_block(table[f"{n}_ex_mom"]) for n in names}
    out["correlation_of_monthly_series_learned_momentum"] = float(
        np.corrcoef(table["learned"], table[rule.MOM_ONLY])[0, 1])
    return out


# ------------------------------------------------------------------------------ reading 4, 5
def weights_block(model: dict, priors, use: np.ndarray | None = None) -> dict:
    """The weights of every fit of every variant (``raw_by_fit`` is what the forecasts use), the
    signs and sign changes, and where the holdings stand on each CR."""
    out: dict = {"features": list(rule.FEATURES), "variants": {}}
    for variant, fitted in model["fits"].items():
        names = list(rule.FEATURES[: rule.VARIANTS[variant][1]])
        block = {"fits": [{"date": day_text(f["date"]), "training_months": int(f["months"]),
                           "first_month": day_text(f["first_month"]),
                           "last_month": day_text(f["last_month"]),
                           "mean_rank_correlation_of_feature_with_target":
                               f["mean_rank_correlation"]} for f in fitted], "by_prior": {}}
        for m in priors:
            raw = np.array([f["weights"][m] for f in fitted], dtype=float)
            if not len(raw):
                continue
            total = np.abs(raw).sum(axis=1, keepdims=True)
            share = raw / np.where(total > 0, total, 1.0)
            row = lambda v, n=names: dict(zip(n, np.asarray(v).tolist(), strict=True))     # noqa: E731
            flips = (np.sign(raw[1:]) != np.sign(raw[:-1])).sum(axis=0) if len(raw) > 1 \
                else np.zeros(len(names), dtype=int)
            block["by_prior"][str(m)] = {
                "fits": int(len(raw)),
                "raw_by_fit": {day_text(f["date"]): row(r) for f, r in zip(fitted, raw,
                                                                            strict=True)},
                "share_by_fit": {day_text(f["date"]): row(r) for f, r in zip(fitted, share,
                                                                              strict=True)},
                "share_mean": row(share.mean(axis=0)),
                "fits_with_a_negative_weight": row((raw < 0).sum(axis=0)),
                "sign_changes_between_fits": row(flips)}
        out["variants"][variant] = block
    books = [rule.cell_name(m, v) for v in rule.VARIANTS for m in priors] + [rule.MOM_ONLY]
    out["holdings_position_on_each_cr"] = rule.holdings_position(model, books, use)
    return out


def turnover_block(model: dict, priors, use: np.ndarray | None = None) -> dict:
    """Reading 5 from the lists alone: the share of names a monthly fill replaces."""
    scored = model["scored"]
    use = np.ones(len(scored), dtype=bool) if use is None else np.asarray(use, dtype=bool)
    lists = {name: [cols for _, cols in held] for name, held in model["held"].items()}
    lists[rule.EQUAL] = [list(map(int, c.cols)) for c, _ in scored]
    out = {}
    for name, held in lists.items():
        shares = [len(set(held[k]) - set(held[k - 1])) / len(held[k])
                  for k in range(1, len(held)) if use[k] and held[k]]
        out[name] = {"names_replaced_a_fill": float(np.mean(shares)) if shares else None,
                     "names_replaced_a_year": float(np.mean(shares) * 12) if shares else None,
                     "fills": len(shares)}
    return out


# ------------------------------------------------------------------------------ reading 6
def run_books(panel, books: dict, pre, *, team: str, purpose: str, other_purpose: str,
              costs: engine.Costs | None = None, delisting=None, note: str = "",
              on_result=None, bench: str = rule.BENCH) -> dict:
    """Every book through the engine. Registry rows: the three cells and their average
    (``purpose``), then one row per comparison (``other_purpose``); ``linear`` and ``store`` are
    one run each on the mean of their three books' weights (trades net across the three, which
    lowers their cost a little against the headline). Returns results by name."""
    priors = priors_of(pre)
    costs = costs or engine.Costs(**pre.costs)
    if isinstance(costs.bps, dict) and bench != rule.BENCH:     # made-up data: rename the fund
        costs = engine.Costs(bps={bench: costs.bps[rule.BENCH], "*": costs.bps["*"]},
                             borrow_bps=costs.borrow_bps,
                             financing_spread=costs.financing_spread)
    delisting = {"*": HEADLINE_DELISTING} if delisting is None else delisting
    real = panel.kind != "synthetic"
    run = partial(engine.run_weights, panel, costs=costs, cash=pre.cash, lag=pre.lag,
                  missing="hold", delisting=delisting)
    keep = (lambda n, g: on_result(n, g)) if on_result else (lambda n, g: None)
    out: dict = {}
    cells, results = [], []
    for m in priors:
        name = rule.cell_name(m)
        info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1",
                              purpose=purpose, params={"prior_months": m}, note=note)
        out[name] = run(books[name], info=info, register=real)
        cells.append({"prior_months": m})
        results.append(out[name])
        keep(name, out[name])
    whole = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1", purpose=purpose,
                           params={"grid": dict(pre.grid)}, note=note)
    out["grid"] = engine.collect(cells, results, whole)
    for variant in ("linear", "store"):    # one row each: the mean of the three books' weights
        frames = [books[n] for n in (rule.cell_name(m, variant) for m in priors) if n in books]
        if not frames:
            continue
        info = engine.RunInfo(team=team, candidate=CANDIDATE,
                              hypothesis_id=COMPARISONS[variant], purpose=other_purpose,
                              note=note, params={"book": variant, "grid": dict(pre.grid)})
        out[variant] = run(sum(frames) / len(frames), info=info, register=real)
        keep(variant, out[variant])
    for name in (rule.MOM_ONLY, rule.EQUAL, rule.INDEX):
        if name not in books:
            continue
        info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=COMPARISONS[name],
                              purpose=other_purpose, note=note,
                              params={"book": name, "grid": dict(pre.grid)})
        out[name] = run(books[name], info=info, register=real)
        keep(name, out[name])
    return out


def run_beside(panel, books: dict, pre, *, team: str, purpose: str, on_result=None,
               bench: str = rule.BENCH) -> dict:
    """The headline with the other delisting returns (0% and -100%), on the average of the three
    cells' weights, one registry row each."""
    priors = priors_of(pre)
    frames = [books[rule.cell_name(m)] for m in priors]
    mean = sum(frames) / len(frames)
    costs = engine.Costs(bps=float(pre.costs["bps"]["*"]), borrow_bps=pre.costs["borrow_bps"],
                         financing_spread=pre.costs["financing_spread"])
    out = {}
    for value in BESIDE:
        label = "delisting_0pc" if value == 0 else "delisting_minus100pc"
        info = engine.RunInfo(team=team, candidate=CANDIDATE,
                              hypothesis_id="H1_delisting_beside", purpose=purpose,
                              note=f"a held series that ends returns {value:.0%} (beside)",
                              params={"grid": dict(pre.grid), "delisting": value})
        out[label] = engine.run_weights(panel, mean, costs, cash=pre.cash, lag=pre.lag,
                                        missing="hold", info=info, delisting={"*": value},
                                        register=panel.kind != "synthetic")
        if on_result:
            on_result(label, out[label])
    return out


def block_of(ran: dict, pre, ppy: int, factors: pd.DataFrame | None = None) -> dict:
    out: dict = {"errors": {}}
    head = ran["grid"].average.daily
    attempt(out, "headline_grid_average", lambda: path_block(head, ppy))
    out["books"] = {}
    for name, got in ran.items():
        if name == "grid":
            continue
        attempt(out["books"], name, lambda got=got: path_block(got.daily, ppy))
    out["headline_against"] = {}
    for name in COMPARISONS:
        if name in ran:
            attempt(out["headline_against"], name,
                    lambda name=name: versus(head, ran[name].daily, name, ppy))
    attempt(out, "alpha_against_factors", lambda: factor_block(head, factors, ppy))
    out["note"] = ("return rows: not decidable by this sample; the reading that decides is the "
                   "rank correlation")
    return out


def books_reading(panel, books: dict, pre, *, team: str, purpose: str, other_purpose: str,
                  save=None, note: str = "", factors=None, bench: str = rule.BENCH
                  ) -> tuple[dict, int]:
    """Reading 6 of one period: the block of numbers and the number of registry rows."""
    priors = priors_of(pre)
    ran = run_books(panel, books, pre, team=team, purpose=purpose, other_purpose=other_purpose,
                    note=note, on_result=save, bench=bench)
    rows = len(priors) + sum(name in ran for name in COMPARISONS)     # the average writes none
    out = block_of(ran, pre, panel.ppy, factors)
    ended = sum(len(delisted_while_held(ran[rule.cell_name(m)])) for m in priors)
    out["series_that_ended_while_held"] = ended
    if ended:
        beside = run_beside(panel, books, pre, team=team, purpose=other_purpose, on_result=save,
                            bench=bench)
        out["headline_with_other_delisting_returns"] = {
            label: path_block(got.daily, panel.ppy) for label, got in beside.items()}
        rows += len(beside)
    return out, rows


# ------------------------------------------------------------------------------- printing
def summary_lines(stage: str, out: dict) -> str:
    lines = [f"--- {CANDIDATE}, {stage} ---"]
    stop = out.get("stop_reading")
    if stop:
        lines.append(f"1 forecast correlation with 12-1 momentum over {stop['months']} months: "
                     + ", ".join(f"{k} {v:+.3f}" for k, v in
                                 stop["mean_rank_correlation_with_momentum"].items())
                     + f"; stop: {stop['stop']}")
    ranks = out.get("rank_correlations")
    if ranks and "learned" in ranks:
        text = lambda b: f"{b['mean']:+.4f} (t {b['t']:.2f})"                     # noqa: E731
        lines.append(f"2 rank correlation ({ranks['months']} months): " + ", ".join(
            f"{n} {text(ranks[n])}" for n in ("learned", "mom", "linear", "store") if n in ranks))
        lines.append("  paired: " + ", ".join(f"{k} {text(v)}"
                                              for k, v in ranks["paired"].items()))
        lines.append("3 after momentum: " + ", ".join(
            f"{n} {text(v)}" for n, v in ranks["after_momentum"].items()))
    turnover = out.get("turnover")
    if turnover:
        lines.append("5 names replaced a fill: " + ", ".join(
            f"{n} {r['names_replaced_a_fill']:.1%}" for n, r in turnover.items()
            if r["names_replaced_a_fill"] is not None))
    books = out.get("books")
    if books and "headline_grid_average" in books:
        for name, b in {"learned": books["headline_grid_average"], **books["books"]}.items():
            lines.append(f"6 {name}: CAGR {b['cagr']:.2%} (10bp {b['cagr_double_cost']:.2%}), "
                         f"Sharpe {b['sharpe']:.2f} ({b['sharpe_double_cost']:.2f} at 10bp), "
                         f"largest loss {b['largest_loss']:.1%}, turnover a year "
                         f"{b['turnover_one_way_a_year']:.2f}, cost a year {b['cost_a_year']:.2%}")
    return "\n".join(lines)


# ------------------------------------------------------------------------------ made-up data
def made_up_us(first: str = "2009-01-02", last: str = "2017-12-29", n: int = 220,
               eval_start: str = "2015-01-02", **kwargs):
    return v2_report.made_up_us(first=first, last=last, n=n, eval_start=eval_start, **kwargs)
