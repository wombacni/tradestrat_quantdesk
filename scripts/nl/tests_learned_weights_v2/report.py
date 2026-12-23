"""Runs and numbers of learned_weights_v2, shared by its three runners. The statistics of the
parent (``tests_learned_weights.report``) are imported; written here is what carries the
candidate's id (folders, registry rows, the probe) and what this version adds: the weights with
their signs, what the books hold, the development split at 2011 and the second delisting row.

The order is part of the rule: :func:`stop_reading` uses no return of a forecast or book and is
called first; only if it does not stop may the rank readings and :func:`run_books` be called.
"""

from __future__ import annotations

import subprocess
from dataclasses import replace
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from bench import engine, probes, registry
from tests_learned_weights import report as base

from . import data, rule

CANDIDATE = "learned_weights_v2"
PARENT = rule.CONFIG["parent"]
ROOT = Path(__file__).resolve().parents[3]
BESIDE = [float(v) for v in rule.CONFIG["delisting_beside"]]
SPLIT = pd.Timestamp(rule.CONFIG["development_split"])
FROZEN_CODE = ("scripts/nl/tests_learned_weights_v2", "config/research/learned_weights_v2.yaml",
               *base.FROZEN_CODE)
COMPARISONS, MADE_UP_BENCH, DELISTING = base.COMPARISONS, base.MADE_UP_BENCH, base.DELISTING
(write_json, rounded, priors_of, day_text, months_of, stop_reading, mean_block, rank_block,
 rank_table, save_paths, path_block, versus, attempt, book_block, delisted_while_held,
 table_from_json, foreign_delisting, feature_signs, later_period) = (
    base.write_json, base.rounded, base.priors_of, base.day_text, base.months_of,
    base.stop_reading, base.mean_block, base.rank_block, base.rank_table, base.save_paths,
    base.path_block, base.versus, base.attempt, base.book_block, base.delisted_while_held,
    base.table_from_json, base.foreign_delisting, base.feature_signs, base.later_period)


# ----------------------------------------------------------------------------- places, files
def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def private_dir() -> Path:
    """Daily paths: in the store of the main checkout, never in git."""
    return data.store_dir() / "nl_results" / CANDIDATE


def code_state() -> dict:
    """The commit and any uncommitted change in the frozen code (the parent's included)."""
    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        if done.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout.strip()
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *FROZEN_CODE).splitlines()}


# ------------------------------------------------------------------------------- the probe
def probe(panel, priors, bench: str = rule.BENCH, cuts: int = 8) -> dict:
    """The look-ahead probe on all books and forecast values at once (rule R1, features, fits,
    forecasts and lists pass through it)."""
    signal = partial(rule.probe_signal, priors=tuple(priors), bench=bench)
    got = probes.lookahead(signal, panel, {}, cuts=cuts)
    return {"ok": bool(got.ok), "passed": bool(got.passed), "reacts": bool(got.reacts),
            "message": got.message(), "cuts": got.cuts, "differences": got.differences,
            "errors": got.errors, "reacts_to": got.reacts_to, "not_probed": got.not_probed,
            "warnings": got.warnings}


# --------------------------------------------------------------------- reading 3: the weights
def weights_block(model: dict, priors, use: np.ndarray | None = None) -> dict:
    """The weights of every refit. ``share``: scaled to a sum of absolute values of 1 (the plain
    sum can be near zero when signs differ). ``raw_by_fit`` is what the forecasts use.
    ``holdings``: what each book buys (:func:`rule.holdings_ranks`), over the months of ``use``."""
    names = list(rule.NAMES)
    out = {"features": names, "published_signs": dict(zip(names, rule.base.SIGNS.tolist(),
                                                          strict=True)),
           "fits": [{"date": day_text(f["date"]), "training_months": int(f["months"]),
                     "mean_rank_correlation_of_signed_feature_with_target":
                         f["mean_rank_correlation"]} for f in model["fits"]],
           "by_prior": {}}
    for m in priors:
        raw = np.array([f["weights"][m] for f in model["fits"]], dtype=float)
        if not len(raw):
            continue
        total = np.abs(raw).sum(axis=1, keepdims=True)
        share = raw / np.where(total > 0, total, 1.0)
        change = np.abs(np.diff(share, axis=0)) if len(share) > 1 else np.zeros((0, rule.K))
        flips = (np.sign(raw[1:]) != np.sign(raw[:-1])).sum(axis=0) if len(raw) > 1 \
            else np.zeros(rule.K, dtype=int)
        row = lambda values: dict(zip(names, np.asarray(values).tolist(), strict=True))  # noqa: E731
        out["by_prior"][str(m)] = {
            "share_by_fit": {day_text(f["date"]): row(r)
                             for f, r in zip(model["fits"], share, strict=True)},
            "raw_by_fit": {day_text(f["date"]): row(r)
                           for f, r in zip(model["fits"], raw, strict=True)},
            "share_mean": row(share.mean(axis=0)), "share_min": row(share.min(axis=0)),
            "share_max": row(share.max(axis=0)),
            "mean_absolute_yearly_change": row(change.mean(axis=0) if len(change)
                                               else np.zeros(rule.K)),
            "fits": int(len(raw)),
            "fits_with_a_negative_weight": row((raw < 0).sum(axis=0)),
            "sign_changes_between_fits": row(flips),
        }
    out["holdings_mean_position_on_each_signed_metric"] = rule.holdings_ranks(model, use)
    return out


def turnover_block(model: dict, use: np.ndarray | None = None) -> dict:
    """Reading 5, from the lists alone (no return enters, no book is run): per book the mean
    share of its names that a monthly fill replaces, over the months of ``use``. With equal
    weights reset at every fill this is the one-way turnover of a fill but for the drift of the
    weights inside a month, which the engine adds (reading 6 reports that figure)."""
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
                     "largest_fill": float(np.max(shares)) if shares else None,
                     "fills": len(shares)}
    return out


def split_blocks(table: pd.DataFrame, priors, day=SPLIT) -> dict:
    """Readings 2 and 4 before and from ``day`` (the day a month's return ends)."""
    day = pd.Timestamp(day)
    return {f"before_{day.year}": rank_block(table[table.index < day], priors),
            f"from_{day.year}": rank_block(table[table.index >= day], priors)}


# -------------------------------------------------------------------------------- the books
def run_books(panel, books: dict[str, pd.DataFrame], pre, *, team: str, purpose: str,
              other_purpose: str, costs: engine.Costs | None = None, delisting=None,
              note: str = "", on_result=None, index_bps: float | None = None) -> dict:
    """Every book through the engine, one registry row each on real data: the three cells
    (``purpose``), the comparison rows (``other_purpose``). ``index_bps``: the cost of the index
    fund's row (default: the constant of this version). Returns the results by name and the grid
    of the cells (``grid``: its ``average`` is the headline)."""
    priors = priors_of(pre)
    costs = costs or engine.Costs(**pre.costs)
    index_bps = float(rule.CONFIG["index_bps"]) if index_bps is None else float(index_bps)
    delisting = {"*": float(DELISTING["headline"])} if delisting is None else delisting
    real = panel.kind != "synthetic"
    run = partial(engine.run_weights, panel, cash=pre.cash, lag=pre.lag, missing="hold",
                  delisting=delisting, register=real)
    out, cells, results = {}, [], []
    for m in priors:
        name = rule.cell_name(m)
        info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1",
                              purpose=purpose, params={"prior_months": m}, note=note)
        out[name] = run(books[name], costs=costs, info=info)
        cells.append({"prior_months": m})
        results.append(out[name])
        if on_result:
            on_result(name, out[name])
    whole = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1", purpose=purpose,
                           params={"grid": dict(pre.grid)}, note=note)
    out["grid"] = engine.collect(cells, results, whole)
    for name, hypothesis in COMPARISONS.items():
        if name not in books:
            continue
        info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                              purpose=other_purpose, note=note,
                              params={"book": name, "grid": dict(pre.grid)})
        own = replace(costs, bps=index_bps) if name == rule.INDEX else costs
        out[name] = run(books[name], costs=own, info=info)
        if on_result:
            on_result(name, out[name])
    return out


def run_beside(panel, books: dict[str, pd.DataFrame], pre, *, team: str, purpose: str,
               costs: engine.Costs | None = None, on_result=None) -> dict:
    """The headline once more with the other delisting returns (0% and -100%): per value one run
    on the average of the three cells' weights, one registry row each."""
    priors = priors_of(pre)
    frames = [books[rule.cell_name(m)] for m in priors]
    mean = sum(frames) / len(frames)
    out = {}
    for value in BESIDE:
        label = f"delisting_{value:+.0%}".replace("+", "").replace("%", "pc").replace("-", "minus")
        info = engine.RunInfo(team=team, candidate=CANDIDATE,
                              hypothesis_id="H1_delisting_beside", purpose=purpose,
                              note=f"a held series that ends returns {value:.0%} (beside)",
                              params={"grid": dict(pre.grid), "delisting": value})
        out[label] = engine.run_weights(
            panel, mean, costs or engine.Costs(**pre.costs), cash=pre.cash, lag=pre.lag,
            missing="hold", info=info, register=panel.kind != "synthetic",
            delisting={"*": value})
        if on_result:
            on_result(label, out[label])
    return out


def books_reading(panel, books: dict, pre, *, team: str, purpose: str, other_purpose: str,
                  save=None, costs=None, delisting=None, note: str = "",
                  factors: pd.DataFrame | None = None) -> tuple[dict, int]:
    """Readings 5 and 6 of one period: the block of numbers and the number of engine runs."""
    priors = priors_of(pre)
    ran = run_books(panel, books, pre, team=team, purpose=purpose, other_purpose=other_purpose,
                    costs=costs, delisting=delisting, note=note, on_result=save)
    rows = len(priors) + sum(name in books for name in COMPARISONS)
    out = book_block(ran, panel.ppy, factors)
    ended = sum(len(delisted_while_held(ran[rule.cell_name(m)])) for m in priors)
    out["series_that_ended_while_held"] = ended
    if ended and delisting is None:
        beside = run_beside(panel, books, pre, team=team, purpose=other_purpose, costs=costs,
                            on_result=save)
        out["headline_with_other_delisting_returns"] = {}
        for label, got in beside.items():
            attempt(out["headline_with_other_delisting_returns"], label,
                    lambda got=got: path_block(got.daily, panel.ppy))
        rows += len(beside)
    return out, rows


def summary_lines(stage: str, out: dict) -> str:
    """A few lines for the terminal, in the order of the readings."""
    lines = [f"--- {CANDIDATE}, {stage} ---"]
    stop = out.get("stop_reading")
    if stop:
        text = ", ".join(f"{k} {v:+.3f}"
                         for k, v in stop["mean_rank_correlation_with_composite"].items())
        lines.append(f"1 forecast correlation with the fixed-sign composite over "
                     f"{stop['months']} months: {text}; stop: {stop['stop']}")
    weights = out.get("weights")
    if weights and stop:
        for m, block in weights["by_prior"].items():
            lines.append(f"  prior {m}: fits with a negative weight (of {block['fits']}) "
                         f"{block['fits_with_a_negative_weight']}; sign changes between fits "
                         f"{block['sign_changes_between_fits']}")
            lines += [f"    {day}: " + ", ".join(f"{k} {v:+.2f}" for k, v in row.items())
                      for day, row in block["share_by_fit"].items()]

    def rank_line(label: str, ranks: dict) -> str:
        gap = ranks["learned_minus_composite"]
        return (f"2 rank correlation, {label} ({ranks['months']} months): learned "
                f"{ranks['learned']['mean']:+.4f} (t {ranks['learned']['t']:.2f}), composite "
                f"{ranks[rule.COMPOSITE]['mean']:+.4f} (t {ranks[rule.COMPOSITE]['t']:.2f}), "
                f"12-1 alone {ranks[rule.MOM_ONLY]['mean']:+.4f} "
                f"(t {ranks[rule.MOM_ONLY]['t']:.2f}), difference {gap['mean']:+.4f} "
                f"(t {gap['t']:.2f}, {gap['lo']:+.4f} to {gap['hi']:+.4f})")

    def after_line(label: str, ranks: dict) -> str:
        after = ranks["after_momentum"]
        gap = after["learned_minus_composite"]
        return (f"4 after 12-1 momentum, {label}: learned {after['learned']['mean']:+.4f} "
                f"(t {after['learned']['t']:.2f}), composite "
                f"{after[rule.COMPOSITE]['mean']:+.4f} (t {after[rule.COMPOSITE]['t']:.2f}), "
                f"difference {gap['mean']:+.4f} (t {gap['t']:.2f})")

    ranks = out.get("rank_correlations")
    parts = {"whole period": ranks, **out.get("rank_correlations_split", {})} if ranks else {}
    parts = {k: v for k, v in parts.items() if v and "learned_minus_composite" in v}
    lines += [rank_line(label, block) for label, block in parts.items()]
    held = (weights or {}).get("holdings_mean_position_on_each_signed_metric")
    if held and ranks:
        lines.append("3 mean position of the holdings on each signed metric (0.5 = average):")
        lines += [f"  {name}: " + ", ".join(f"{k} {v:.2f}" for k, v in row.items())
                  for name, row in held.items()]
    lines += [after_line(label, block) for label, block in parts.items()]
    turnover = out.get("turnover")
    if turnover:
        lines.append("5 names replaced at a monthly fill: " + ", ".join(
            f"{name} {row['names_replaced_a_fill']:.1%}" for name, row in turnover.items()
            if row["names_replaced_a_fill"] is not None))
    books = out.get("books")
    if books and "headline_grid_average" in books:
        head = books["headline_grid_average"]
        lines.append(f"6 book (grid average): Sharpe {head['sharpe']:.2f} ({head['lo']:.2f} to "
                     f"{head['hi']:.2f}), CAGR {head['cagr']:.2%}, largest loss "
                     f"{head['largest_loss']:.1%}, one-way turnover a fill "
                     f"{head['turnover_one_way_per_fill']:.1%}")
        for name, gap in books.get("headline_against", {}).items():
            if isinstance(gap, dict) and "sharpe_difference" in gap:
                lines.append(f"  against {name}: Sharpe difference {gap['sharpe_difference']:+.2f}"
                             f" ({gap['lo']:+.2f} to {gap['hi']:+.2f})")
    return "\n".join(lines)


# ------------------------------------------------------------------------------ made-up data
def made_up_us(holes: bool = True, reversed_premium: float = 0.0, **kwargs):
    """The parent's synthetic US panel with three columns renamed as delisted-set series
    (``SYN011.dl`` ...) that have holes of one, two and three sessions in close, as-traded close
    and dollar volume. ``reversed_premium``: a planted daily drift that pays volatile stocks (the
    opposite of the published sign), for the tests of the free signs."""
    kwargs.setdefault("low_vol_premium", -float(reversed_premium))
    panel = base.made_up_us(**kwargs)
    rename = {f"SYN{i:03d}": f"SYN{i:03d}.dl" for i in (11, 12, 13)}
    prices = panel.prices.rename(columns=rename).copy()
    extra = {k: (v.rename(columns=rename).copy() if isinstance(v, pd.DataFrame) else v)
             for k, v in panel.extra.items()}
    if holes:
        n = len(prices)
        spots = {"SYN011.dl": [(n // 2, 1), (n // 2 + 400, 1)], "SYN012.dl": [(n // 2 + 30, 2)],
                 "SYN013.dl": [(n // 2 + 60, 3)]}
        for name, runs in spots.items():
            for start, length in runs:
                prices.iloc[start : start + length, prices.columns.get_loc(name)] = np.nan
                for key in ("close_raw", "dollar_volume"):
                    table = extra[key]
                    table.iloc[start : start + length, table.columns.get_loc(name)] = np.nan
    return base.synthetic_panel(prices, panel.rf, extra=extra, eval_start=panel.eval_start)
