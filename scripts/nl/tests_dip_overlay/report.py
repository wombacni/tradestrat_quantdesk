"""Probes, runs, saved paths and statistics of dip_overlay, shared by run_dev.py, run_locked.py
and run_replication.py so that every stage produces the same numbers.

Books of one evaluation window (registry hypothesis id):
    cells              H1_1540 / H1_next_day     the overlay, one cell per size (the set's form)
    core               C1_core                   the core bought once and held
    constant_frozen    C2_constant_frozen        core at each cell's mean exposure of development
    constant_own       C2_constant_own           core at each cell's mean exposure of this window
    constant_beta      C2_constant_beta          core at each cell's beta on the core (development)
    constant_cap       C2_constant_cap           core at 1.5 (shown)
    parent             C3_parent                 the extra exposure alone, beside T-bills
    other, other_constant   C4_next_day, C4_next_day_constant   the next-day form on the same days
    random             C5_random                 1,000 random placements of the on-runs (one row)

In development the frozen exposure is the window's own, so ``constant_own`` is not run again.
"""

from __future__ import annotations

import json
import subprocess
import sys
import traceback
from dataclasses import asdict
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from bench import confirm, engine, intraday, probes, registry, stats, tier, validate

from quantdesk.validation import json_safe

from . import data, rule

CANDIDATE = data.ID
ROOT = Path(__file__).resolve().parents[3]
N_BOOT = 5000
SEED = 0
CONDITION = "criteria_2_5_7_hold_on_the_difference_to_constant_leverage"
FROZEN_CODE = ("scripts/nl/tests_dip_overlay", "config/research/dip_overlay.yaml",
               "scripts/nl/bench")
EXECUTION = {"1540": "intraday_1540", "next_day": None}
LAG = {"1540": 0, "next_day": 1}
SIGNAL = {"1540": rule.signal_1540, "next_day": rule.signal_next_day}
PARENT = {"1540": rule.parent_1540, "next_day": rule.parent_next_day}
WITHOUT = tuple(int(y) for y in rule.CONFIG["without_years"])
RANDOM = rule.CONFIG["random_placements"]
LINE_TRIALS = int(rule.CONFIG["line_trials_before"])
PLATEAU = 0.7   # criterion 7: share of the grid with a positive Sharpe
YEAR_SHARE = 0.5


# ----------------------------------------------------------------------------- places, files
def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def private_dir() -> Path:
    """Daily paths: in the store of the main checkout, never in git."""
    return data.store_dir() / "nl_results" / CANDIDATE


def rounded(obj, digits: int = 6):
    if isinstance(obj, dict):
        return {str(k): rounded(v, digits) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [rounded(v, digits) for v in obj]
    return round(obj, digits) if isinstance(obj, float) else obj


def write_json(path: Path, obj, overwrite: bool = False) -> None:
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} exists: results are not overwritten")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rounded(json_safe(obj)), indent=1) + "\n")


def code_state() -> dict:
    """The commit and any uncommitted change in the frozen code."""
    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        if done.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout.strip()
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *FROZEN_CODE).splitlines()}


def key_of(cell: dict) -> str:
    """"0.25" for the cell {"overlay": 0.25}."""
    return f"{float(cell['overlay']):g}"


# ---------------------------------------------------------------------------------- probes
def probe_all(panel, grid: dict, segments, forms=("1540", "next_day"), cuts: int = 24) -> list:
    """The look-ahead probes on every book that is run. Weights only, no performance.

    15:40 books: ``intraday.probe`` (bars after the cutoff, later days and the day's official
    prices are changed). Next-day books and the calendar books: ``probes.lookahead`` on the daily
    data alone. ``ok``: no past row changed, and the book reacts to what it may see (the calendar
    books hold fixed numbers and cannot react)."""
    out = []

    def add(book, params, got, calendar=False):
        out.append({"book": book, "params": params, "passed": got.passed, "reacts": got.reacts,
                    "calendar_only": calendar, "ok": bool(got.passed and (got.reacts or calendar)),
                    "message": got.message(), "warnings": got.warnings, "errors": got.errors[:5],
                    "n_errors": len(got.errors), "cuts": len(got.cuts)})

    cells = validate.grid_cells(grid)
    daily = panel.with_prices(panel.prices.copy(), {k: panel.extra[k].copy()
                                                    for k in ("high", "low", "close")})
    if "1540" in forms:
        closes = panel.extra["closes"]
        for i, cell in enumerate(cells):
            add("cells_1540", cell, intraday.probe(
                partial(rule.signal_1540, segments=segments), panel, cell, closes=closes,
                stamp="start", cuts=cuts, seed=SEED + i))
        for i, size in enumerate(rule.PARENT_SIZES):
            add("parent_1540", {"overlay": size}, intraday.probe(
                partial(rule.parent_1540, segments=segments), panel, {"overlay": size},
                closes=closes, stamp="start", cuts=max(cuts // 4, 2), seed=SEED + 10 + i))
    if "next_day" in forms:
        for i, cell in enumerate(cells):
            add("cells_next_day", cell, probes.lookahead(
                partial(rule.signal_next_day, segments=segments), daily, cell, cuts=12,
                seed=SEED + i))
    for form in forms:
        add(f"constant_{form}", {"levels": 1.1}, probes.lookahead(
            partial(rule.constant, segments=segments, form=form), daily, {"levels": 1.1},
            cuts=4, seed=SEED), calendar=True)
        add(f"core_{form}", {}, probes.lookahead(
            partial(rule.hold, segments=segments, form=form), daily, {}, cuts=4, seed=SEED),
            calendar=True)
    return out


def probe_summary(rows: list[dict]) -> dict:
    return {"books": len(rows), "all_ok": all(r["ok"] for r in rows),
            "react": sorted({r["book"] for r in rows if r["reacts"]}),
            "calendar_only": sorted({r["book"] for r in rows if r["calendar_only"]}),
            "warnings": sorted({w for r in rows for w in r["warnings"]}),
            "errors": sum(r["n_errors"] for r in rows)}


def intraday_ok(rows: list[dict]) -> bool:
    cells = [r for r in rows if r["book"] == "cells_1540"]
    return bool(cells) and all(r["ok"] for r in cells)


# ------------------------------------------------------------------------------------ runs
def fill_bounds(panel, segments, form: str) -> list[pd.Timestamp]:
    """Per segment after the first: the day its first row is filled. Up to and including that
    day the account still holds the book of the segment before."""
    sessions = panel.prices.index
    out = []
    for seg in segments[1:]:
        first = rule.first_decision(sessions, seg, form)
        if first is None:
            raise ValueError(f"the data does not reach the segment of {seg.start.date()}")
        out.append(sessions[min(sessions.get_loc(first) + LAG[form], len(sessions) - 1)])
    return out


def mean_exposures(daily: pd.DataFrame, bounds: list[pd.Timestamp]) -> list[float]:
    """Mean start-of-day exposure of the days on which a position is held, per segment."""
    held = daily.loc[daily["exposure"] > 0, "exposure"]
    edges = [None, *bounds, None]
    out = []
    for a, b in zip(edges[:-1], edges[1:], strict=True):
        part = held
        if a is not None:
            part = part[part.index > a]
        if b is not None:
            part = part[part.index <= b]
        if not len(part):
            raise ValueError("a segment without a day on which a position is held")
        out.append(round(float(part.mean()), 6))   # a level is fixed at six decimals
    return out


def beta_on(daily: pd.DataFrame, core: pd.DataFrame) -> float:
    """Regression beta of a book's excess return on the core's (Newey-West fit of the bench)."""
    return round(float(stats.newey_west_alpha(daily["excess"], core["excess"].rename("core"))
                       ["betas"]["core"]), 6)


def mean_daily(results: list) -> pd.DataFrame:
    """Mean over books of every daily column: equal sub-accounts (as ``engine._average``)."""
    out = sum(r.daily for r in results) / len(results)
    out["rf"] = results[0].daily["rf"]
    return out


def random_rank(panel, cell: dict, result, segments, form: str, costs, cash: str,
                missing: str) -> dict:
    """Comparison 5: the overlay's compound return among random placements of each fund's
    on-runs inside the evaluation window (one segment only). The placements run through the
    engine's day loop without registry rows; the caller writes one summary row."""
    if len(segments) != 1:
        raise ValueError("random placements are defined for one segment")
    seg = segments[0]
    on = rule.states(panel, segments, form)[0]
    sessions = panel.prices.index
    lag = LAG[form]
    # a decision of day d is held from the session after its fill: inside the window if that
    # day is
    held_from = sessions.get_indexer(on.index) + lag + 1
    start, end = engine.eval_window(sessions, panel.eval_start, panel.eval_end)
    window = (held_from >= start) & (held_from <= end)
    frames = rule.random_books(on, window, cell["overlay"], seg.core, list(panel.prices.columns),
                               int(RANDOM["draws"]), int(RANDOM["seed"]))
    _, _, cols, _, _, _ = engine.simulate_cells(
        panel.prices, panel.rf.to_numpy(float), frames, engine.costs_for(panel, costs), cash=cash,
        lag=lag, missing=missing, delisting=None, start=start, end=end, ppy=panel.ppy)
    net = (1.0 + cols["pre"]) * (1.0 - cols["cost"]) - 1.0
    growth = np.prod(1.0 + net, axis=0) ** (panel.ppy / len(net)) - 1.0
    own = cagr(result.daily["net"], panel.ppy)
    return {"draws": int(len(growth)), "overlay_cagr": own,
            "share_of_placements_below": float((growth < own).mean()),
            "placements_cagr": {"mean": float(growth.mean()),
                                **{f"p{q}": float(np.percentile(growth, q))
                                   for q in (5, 50, 95)}},
            "runs": {f: len(rule.runs_of(on.to_numpy()[window, j]))
                     for j, f in enumerate(on.columns)},
            "days_on": {f: int(on.to_numpy()[window, j].sum())
                        for j, f in enumerate(on.columns)}}


def run_books(panel, segments, *, grid: dict, costs: engine.Costs, cash: str, form: str,
              team: str, purpose: str, other_purpose: str, frozen: dict | None = None,
              other_form: str | None = None, full: bool = True, missing: str = "error",
              note: str = "", on_result=None) -> dict:
    """Every book of one evaluation window through the engine; a real panel writes one registry
    row per run. ``form``: the form of the cells. ``frozen``: {"exposure": {cell key: level},
    "beta": {cell key: level}} of development, for the locked period; None: the window's own
    exposure is the only one (development, where it is the one that is frozen, and the
    replication sets). ``other_form``: the comparison form run on the same days. ``full``: also
    the beta and cap rows, the parent and the random placements (the main panel)."""
    synthetic = panel.kind == "synthetic"
    whole = {"grid": dict(grid)}
    out: dict = {"form": form, "segments": segments}

    def info(hypothesis: str, params: dict, kind: str, text: str = ""):
        if synthetic:
            return None
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                              purpose=kind, params=params, note=text or note)

    def done(name: str, result):
        out[name] = result
        if on_result is not None:
            on_result(name, result)

    def run(weights, hypothesis, params, one_form=form, text=""):
        return engine.run_weights(panel, weights, costs, cash=cash, lag=LAG[one_form],
                                  execution=EXECUTION[one_form], missing=missing,
                                  info=info(hypothesis, params, other_purpose, text))

    def twins(levels: dict, hypothesis: str, row: str, one_form=form):
        return [run(rule.constant(panel, levels[key_of(c)], segments, one_form), hypothesis,
                    {**c, "row": row, "form": one_form, "level": rounded(levels[key_of(c)])},
                    one_form) for c in cells]

    cells = validate.grid_cells(grid)
    done("cells", engine.run_grid(
        panel, partial(SIGNAL[form], segments=segments), grid, costs, cash=cash, lag=LAG[form],
        execution=EXECUTION[form], missing=missing, info=info(f"H1_{form}", {}, purpose)))
    done("core", run(rule.hold(panel, segments, form), "C1_core", {**whole, "row": "core"}))

    bounds = fill_bounds(panel, segments, form)
    own = {key_of(c): mean_exposures(r.daily, bounds)
           for c, r in zip(cells, out["cells"].results, strict=True)}
    out["own_exposure"] = own
    if frozen is None:
        done("constant_own", twins(own, "C2_constant_frozen" if full else "C2_constant_own",
                                   "constant_exposure"))
        out["constant_frozen"] = out["constant_own"]
        out["frozen_exposure"] = own
    else:
        levels = {k: [float(v)] for k, v in frozen["exposure"].items()}
        done("constant_frozen", twins(levels, "C2_constant_frozen", "constant_frozen_exposure"))
        done("constant_own", twins(own, "C2_constant_own", "constant_own_exposure"))
        out["frozen_exposure"] = levels
    if full:
        if len(segments) != 1:
            raise ValueError("the full set of comparison rows is defined for one segment")
        if frozen is None:
            beta = {key_of(c): [beta_on(r.daily, out["core"].daily)]
                    for c, r in zip(cells, out["cells"].results, strict=True)}
        else:
            beta = {k: [float(v)] for k, v in frozen["beta"].items()}
        out["beta_level"] = beta
        done("constant_beta", twins(beta, "C2_constant_beta", "constant_beta"))
        done("constant_cap", run(
            rule.constant(panel, rule.CONSTANT_CAP, segments, form), "C2_constant_cap",
            {**whole, "row": "constant_cap", "level": rule.CONSTANT_CAP}))
        done("parent", [run(PARENT[form](panel, size, segments), "C3_parent",
                            {"overlay": size, "row": "parent", "form": form})
                        for size in rule.PARENT_SIZES])
    if other_form is not None:
        done("other", engine.run_grid(
            panel, partial(SIGNAL[other_form], segments=segments), grid, costs, cash=cash,
            lag=LAG[other_form], execution=EXECUTION[other_form], missing=missing,
            info=info(f"C4_{other_form}", {"form": other_form}, other_purpose,
                      "comparison form on the same days, not the headline")))
        level = {key_of(c): mean_exposures(r.daily, fill_bounds(panel, segments, other_form))
                 for c, r in zip(cells, out["other"].results, strict=True)}
        out["other_exposure"] = level
        done("other_constant", twins(level, f"C4_{other_form}_constant", "constant_exposure",
                                     other_form))
    if full:
        ranks = {}
        for cell, result in zip(cells, out["cells"].results, strict=True):
            got = random_rank(panel, cell, result, segments, form, costs, cash, missing)
            ranks[key_of(cell)] = got
            if not synthetic:
                days = result.daily.index
                registry.record_run(
                    info("C5_random", {**cell, "row": "random_placements", "form": form,
                                       "draws": got["draws"]}, other_purpose), panel.dataset,
                    (days[0], days[-1]), None,
                    f"{got['draws']} random placements of the on-runs, looked at as a "
                    f"distribution only; share below the overlay "
                    f"{got['share_of_placements_below']:.3f}")
        out["random"] = ranks
    return out


def save_paths(folder: Path, label: str, name: str, result) -> None:
    """Daily columns and held weights of one book as parquet (a grid or a list: every member)."""
    folder.mkdir(parents=True, exist_ok=True)
    if isinstance(result, engine.GridResult):
        paths = {engine.combo_key(c): r for c, r in zip(result.cells, result.results, strict=True)}
        paths["average"] = result.average
    elif isinstance(result, list):
        paths = {str(i): r for i, r in enumerate(result)}
    else:
        paths = {name: result}
    pd.concat({k: r.daily for k, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_{name}_daily.parquet")
    pd.concat({k: r.held for k, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_{name}_held.parquet")


def headline_frames(books: dict) -> dict[str, pd.DataFrame]:
    """The daily frames that later stages need again: the grid average and the average of the
    constant-leverage twins at the frozen exposure."""
    return {"average": books["cells"].average.daily,
            "twin_frozen": mean_daily(books["constant_frozen"]),
            "core": books["core"].daily}


# ------------------------------------------------------------------------------- statistics
def cagr(returns: pd.Series, ppy: int) -> float:
    """Compound return a year of a path of simple returns."""
    return float(np.prod(1.0 + returns.to_numpy()) ** (ppy / len(returns)) - 1.0)


def path_block(daily: pd.DataFrame, ppy: int) -> dict:
    """Excess Sharpe with its bootstrap interval, compound return, losses, exposure, costs."""
    x = daily["excess"]
    boot = stats.bootstrap_sharpe(x, n_boot=N_BOOT, seed=SEED, ppy=ppy)
    fall = stats.drawdown(daily["net"])
    held = daily.loc[daily["exposure"] > 0, "exposure"]
    return {
        "sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"], "block": boot["block"],
        "sharpe_double_cost": stats.sharpe(daily["excess_2x"], ppy)["sharpe"],
        "cagr": cagr(daily["net"], ppy), "cagr_double_cost": cagr(daily["net_2x"], ppy),
        "mean_excess_a_year": float(x.mean() * ppy),
        "volatility": float(x.std(ddof=1) * np.sqrt(ppy)),
        "largest_loss": fall["depth"], "peak": fall["peak"], "trough": fall["trough"],
        "recovery": fall["recovery"],
        "worst_day": float(daily["net"].min()), "worst_day_date": daily["net"].idxmin(),
        "mean_exposure": float(held.mean()) if len(held) else 0.0,
        "largest_exposure": float(daily["exposure"].max()),
        "turnover_a_year": float(daily["turnover"].mean() * ppy),
        "cost_a_year": float(daily["cost"].mean() * ppy),
        "financing_a_year": float(daily["financing"].mean() * ppy),
        "first": daily.index[0], "last": daily.index[-1], "n": len(daily),
    }


def difference_block(y: pd.DataFrame, x: pd.DataFrame, ppy: int) -> dict:
    """The daily difference y - x as a return stream of its own: mean a year with Newey-West t
    and 95% interval, its Sharpe with a bootstrap interval, at double cost, by year, without its
    ten best days."""
    gap = (y["net"] - x["net"]).rename("difference")
    gap_2x = y["net_2x"] - x["net_2x"]
    mean = stats.mean_t(gap, ppy=ppy)
    se = abs(mean["mean_ann"] / mean["t"]) if mean["t"] else float("nan")
    boot = stats.bootstrap_sharpe(gap, n_boot=N_BOOT, seed=SEED, ppy=ppy)
    share = stats.year_share(gap)
    best = stats.drop_best_days(gap, 10)
    by_year = gap.groupby(gap.index.year).sum()
    return {
        "mean_a_year": mean["mean_ann"], "t": mean["t"], "p": mean["p"],
        "ci95": [mean["mean_ann"] - 1.959964 * se, mean["mean_ann"] + 1.959964 * se],
        "mean_a_year_double_cost": float(gap_2x.mean() * ppy),
        "positive": bool(mean["mean_ann"] > 0),
        "tracking_error": float(gap.std(ddof=1) * np.sqrt(ppy)),
        "sharpe": boot["sharpe"], "sharpe_lo": boot["lo"], "sharpe_hi": boot["hi"],
        "sharpe_double_cost": stats.sharpe(gap_2x, ppy)["sharpe"],
        "year_share": share.get("year_share"), "largest_year": share.get("year"),
        "total": best["total"], "total_without_best_10_days": best["total_without"],
        "best_10_days": best["dropped"],
        "sum_by_year": {str(k): float(v) for k, v in by_year.items()},
    }


def versus(y: pd.DataFrame, x: pd.DataFrame, name: str, ppy: int) -> dict:
    """``y`` against ``x`` on the same days: paired Sharpe difference (bootstrap), difference of
    the compound returns, the daily difference as its own stream, alpha of y on x."""
    if not y.index.equals(x.index):
        raise ValueError("the two paths cover different days")
    gap = stats.bootstrap_sharpe_diff(y["excess"], x["excess"], n_boot=N_BOOT, seed=SEED, ppy=ppy)
    fit = stats.newey_west_alpha(y["excess"], x["excess"].rename(name), ppy=ppy)
    return {
        "against": name,
        "sharpe_difference": gap["diff"], "lo": gap["lo"], "hi": gap["hi"],
        "share_of_draws_not_above": gap["p_le_zero"],
        "cagr_difference": cagr(y["net"], ppy) - cagr(x["net"], ppy),
        "largest_loss_difference": stats.drawdown(y["net"])["depth"]
        - stats.drawdown(x["net"])["depth"],
        "worst_day_difference": float(y["net"].min() - x["net"].min()),
        "return_difference": difference_block(y, x, ppy),
        "alpha_a_year": fit["alpha_ann"], "t_alpha": fit["t_alpha"], "p_alpha": fit["p_alpha"],
        "beta": fit["betas"][name], "r2": fit["r2"], "lags": fit["lags"],
    }


def without_years(frames: dict[str, pd.DataFrame], years=WITHOUT, ppy: int = 252) -> dict:
    """The readings on all days outside the calendar ``years`` (the days are simply joined)."""
    days = frames["average"].index
    keep = ~days.year.isin(list(years))
    if not keep.any() or keep.all():
        return {"years_left_out": [y for y in years if y in set(days.year)],
                "note": "none of the years lies in the window" if keep.all() else "nothing left"}
    part = {k: v.loc[keep] for k, v in frames.items()}
    gap = difference_block(part["average"], part["twin_frozen"], ppy)
    fit = stats.newey_west_alpha(part["average"]["excess"],
                                 part["core"]["excess"].rename("core"), ppy=ppy)
    return {
        "years_left_out": [y for y in years if y in set(days.year)], "n": int(keep.sum()),
        "overlay": {"cagr": cagr(part["average"]["net"], ppy),
                    "sharpe": stats.sharpe(part["average"]["excess"], ppy)["sharpe"]},
        "constant_frozen": {"cagr": cagr(part["twin_frozen"]["net"], ppy),
                            "sharpe": stats.sharpe(part["twin_frozen"]["excess"], ppy)["sharpe"]},
        "core": {"cagr": cagr(part["core"]["net"], ppy),
                 "sharpe": stats.sharpe(part["core"]["excess"], ppy)["sharpe"]},
        "difference_to_constant_frozen": gap,
        "alpha_against_core_a_year": fit["alpha_ann"], "t_alpha": fit["t_alpha"],
    }


def parent_block(daily: pd.DataFrame, core: pd.DataFrame, ppy: int) -> dict:
    """The parent beside T-bills: its path, the share of days invested, its alpha on the core."""
    fit = stats.newey_west_alpha(daily["excess"], core["excess"].rename("core"), ppy=ppy)
    return {**path_block(daily, ppy),
            "share_of_days_invested": float((daily["exposure"] > 0).mean()),
            "alpha_against_core_a_year": fit["alpha_ann"], "t_alpha": fit["t_alpha"],
            "beta_on_core": fit["betas"]["core"]}


def overlay_days(panel, cell: dict, result, segments, form: str) -> dict:
    """Per fund: the share of days on which the overlay holds it, and the fund's mean daily
    return on those days against the other days. From the target states, placed on the days
    they are held (after the fill)."""
    sessions = panel.prices.index
    days = result.daily.index
    extra = rule.targets(panel, cell["overlay"], segments, form, with_core=False)
    held = extra.reindex(sessions).shift(LAG[form] + 1).reindex(days).fillna(0.0)
    returns = panel.prices.pct_change(fill_method=None).reindex(days)
    out = {"share_of_days_any": float((held.sum(axis=1) > 0).mean()),
           "share_of_days_at_the_cap": float(
               (held.sum(axis=1) >= rule.EXTRA_CAP - 1e-9).mean()), "funds": {}}
    for fund in held.columns[(held > 0).any()]:
        inside = (held[fund] > 0) & returns[fund].notna()
        x = returns[fund].dropna()
        got = stats.window_against_rest(x, inside.reindex(x.index).to_numpy(), ppy=panel.ppy)
        out["funds"][fund] = {
            "share_of_days": float((held[fund] > 0).mean()),
            "mean_return_on_overlay_days_bp": got["mean_inside"] * 1e4,
            "mean_return_on_other_days_bp": got["mean_outside"] * 1e4,
            "difference_bp": got["difference"] * 1e4, "t": got["t"],
            "days": got["days_inside"]}
    return out


def year_block(paths: dict[str, pd.DataFrame], ppy: int) -> dict:
    """Net total return of each calendar year, per path."""
    tables = {name: stats.year_table(d["excess"], d["rf"], ppy=ppy) for name, d in paths.items()}
    years = sorted({y for t in tables.values() for y in t})
    return {y: {name: t[y]["return"] for name, t in tables.items() if y in t} for y in years}


def condition_block(average: dict, cell_sharpes: list[float]) -> dict:
    """The parts of the registered condition that one window can decide, on the daily difference
    to constant leverage at the frozen exposure: criterion 2 (interval of the Sharpe above zero,
    positive at double cost) and criterion 7 (at least 70% of the cells positive, no year above
    half of the total, positive without the ten best days). Criterion 5 needs the locked period."""
    two = bool(average["sharpe_lo"] > 0 and average["sharpe_double_cost"] > 0)
    plateau = validate.plateau_share(cell_sharpes)
    share = average["year_share"]
    seven = bool(plateau >= PLATEAU and share is not None and np.isfinite(share)
                 and share <= YEAR_SHARE and average["total_without_best_10_days"] > 0)
    return {"criterion_2": two, "criterion_7": seven, "plateau_share": plateau,
            "year_share": share, "total_without_best_10_days":
                average["total_without_best_10_days"],
            "held_so_far": False if not (two and seven) else None}


def attempt(out: dict, key: str, how) -> None:
    """A block that fails is recorded with its error; the others are still computed (a one-time
    read must not be lost to one statistic)."""
    try:
        out[key] = how()
    except Exception as exc:
        out[key] = {"error": f"{type(exc).__name__}: {exc}"}
        out["errors"].append(key)
        print(f"STATISTIC {key} FAILED:\n{traceback.format_exc()}", file=sys.stderr)


def statistics(books: dict, panel, *, pre=None, probe_ok: bool | None = None) -> dict:
    """All numbers of one evaluation window. ``pre``: the pre-registration, where the tier inputs
    of the bench are wanted (development)."""
    ppy, form, segments = panel.ppy, books["form"], books["segments"]
    grid = books["cells"]
    cells = grid.cells
    average, core = grid.average.daily, books["core"].daily
    twin_frozen = mean_daily(books["constant_frozen"])
    twin_own = mean_daily(books["constant_own"])
    core_name = segments[-1].core if len(segments) == 1 else "core"
    out: dict = {"window": [average.index[0], average.index[-1]], "n": len(average), "ppy": ppy,
                 "form": form, "settings": grid.results[0].diagnostics["settings"], "errors": []}
    out["exposure"] = {"frozen": books["frozen_exposure"], "own": books["own_exposure"],
                       "beta": books.get("beta_level")}
    attempt(out, "headline_grid_average", lambda: path_block(average, ppy))
    attempt(out, "cells", lambda: {key_of(c): path_block(r.daily, ppy)
                                   for c, r in zip(cells, grid.results, strict=True)})
    attempt(out, "core", lambda: {"name": core_name, **path_block(core, ppy)})
    attempt(out, "average_against_core", lambda: versus(average, core, "core", ppy))
    attempt(out, "constant_frozen", lambda: path_block(twin_frozen, ppy))
    attempt(out, "average_against_constant_frozen",
            lambda: versus(average, twin_frozen, "constant_frozen", ppy))
    if books["constant_own"] is not books["constant_frozen"]:
        attempt(out, "constant_own", lambda: path_block(twin_own, ppy))
        attempt(out, "average_against_constant_own",
                lambda: versus(average, twin_own, "constant_own", ppy))
    attempt(out, "cells_against_constant_frozen", lambda: {
        key_of(c): difference_block(r.daily, t.daily, ppy)
        for c, r, t in zip(cells, grid.results, books["constant_frozen"], strict=True)})
    attempt(out, "falsifier_1_part", lambda: {
        "difference_to_constant_frozen_positive":
            out["average_against_constant_frozen"]["return_difference"]["positive"],
        "difference_to_constant_own_positive":
            out.get("average_against_constant_own", out["average_against_constant_frozen"])
            ["return_difference"]["positive"]})
    attempt(out, "condition", lambda: condition_block(
        out["average_against_constant_frozen"]["return_difference"],
        [d["sharpe"] for d in out["cells_against_constant_frozen"].values()]))
    if "constant_beta" in books:
        attempt(out, "average_against_constant_beta", lambda: versus(
            average, mean_daily(books["constant_beta"]), "constant_beta", ppy))
        attempt(out, "constant_cap", lambda: path_block(books["constant_cap"].daily, ppy))
    if "parent" in books:
        attempt(out, "parent", lambda: {
            f"{size:g}": parent_block(r.daily, core, ppy)
            for size, r in zip(rule.PARENT_SIZES, books["parent"], strict=True)})
    if "other" in books:
        other = books["other"].average.daily
        attempt(out, "other_form", lambda: {
            "lag": books["other"].results[0].diagnostics["settings"]["lag"],
            **path_block(other, ppy), "exposure": books["other_exposure"],
            "against_its_constant": versus(other, mean_daily(books["other_constant"]),
                                           "constant", ppy),
            "headline_against_it": versus(average, other, "other_form", ppy)})
    attempt(out, "overlay_days", lambda: {
        key_of(c): overlay_days(panel, c, r, segments, form)
        for c, r in zip(cells, grid.results, strict=True)})
    attempt(out, "without_years", lambda: without_years(
        {"average": average, "twin_frozen": twin_frozen, "core": core}, ppy=ppy))
    attempt(out, "years", lambda: year_block(
        {"overlay": average, "core": core, "constant_frozen": twin_frozen}, ppy))
    if "random" in books:
        out["random_placements"] = books["random"]
    attempt(out, "diagnostics", lambda: {
        k: int(sum(r.diagnostics.get(k, 0) for r in grid.results))
        for k in ("n_missing_prices", "n_skipped_orders", "n_unfilled", "n_delistings")})
    if pre is not None:
        returns = panel.prices.pct_change(fill_method=None).reindex(average.index)
        factors = returns[list(pre.factors)].sub(average["rf"], axis=0).fillna(0.0)
        head = validate.headline(pre, grid)
        held = out["condition"].get("held_so_far") if "error" not in out["condition"] else None
        attempt(out, "alpha_factors", lambda: {
            k: v for k, v in stats.newey_west_alpha(average["excess"], factors, ppy=ppy).items()
            if k in ("alpha_ann", "t_alpha", "p_alpha", "betas", "r2")})
        attempt(out, "tier_inputs", lambda: asdict(tier.from_results(
            pre, head, grid, benchmark=core["net"], prior_confirmed=None,
            tradable_declared=None, factors=factors, intraday_probe=probe_ok,
            conditions={CONDITION: held})))
        attempt(out, "confirmatory_p", lambda: confirm.confirmatory_p(
            pre, head, benchmark=core["net"]))
        attempt(out, "deflated_sharpe_on_the_line", lambda: line_dsr(average["excess"], ppy))
        attempt(out, "min_detectable_sharpe_of_the_difference", lambda: {
            k: v for k, v in stats.min_detectable_sharpe(
                average["net"] - twin_frozen["net"], ppy=ppy, seed=SEED).items()
            if k in ("mds_lo", "mds_bootstrap", "n_obs")})
    return out


def line_dsr(excess: pd.Series, ppy: int) -> dict:
    """Amendment A13, condition 2: the deflated Sharpe on the trials of the whole line, the
    parent's registered trials plus this test's own development and robustness rows. The spread
    is that of this test's own rows (the parent's trial Sharpes are not in the bench registry)."""
    own, sharpes = registry.own_trials(CANDIDATE) or 0, registry.own_trial_sharpes(CANDIDATE)
    got = stats.dsr(excess, trial_sharpes=sharpes, n_trials=LINE_TRIALS + own, ppy=ppy)
    return {"dsr": got["dsr"], "n_trials": got["n_trials"], "own_rows": own,
            "parent_trials": LINE_TRIALS, "trial_sharpe_var": got["trial_sharpe_var"]}


def summary_lines(name: str, out: dict) -> str:
    """A short print of the headline figures."""
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, {out['n']} "
             f"days, form {out['form']}; failed blocks: {out['errors']}"]
    for key in ("headline_grid_average", "core", "constant_frozen", "constant_own"):
        p = out.get(key, {"error": "not run"})
        if "error" not in p:
            lines.append(f"{key:22s} excess Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to "
                         f"{p['hi']:.3f}), compound {p['cagr']:.2%}, largest loss "
                         f"{p['largest_loss']:.1%}, worst day {p['worst_day']:.1%}, mean "
                         f"exposure {p['mean_exposure']:.3f}")
    for key in ("average_against_constant_frozen", "average_against_constant_own",
                "average_against_core"):
        d = out.get(key, {"error": "not run"})
        if "error" not in d:
            r = d["return_difference"]
            lines.append(f"{key}: {r['mean_a_year']:+.2%} a year ({r['ci95'][0]:+.2%} to "
                         f"{r['ci95'][1]:+.2%}, t {r['t']:.2f}); Sharpe difference "
                         f"{d['sharpe_difference']:+.3f} ({d['lo']:+.3f} to {d['hi']:+.3f})")
    return "\n".join(lines)


# ------------------------------------------------------- made-up data (tests and --check runs)
def made_up_main(first: str = "2016-01-04", sessions: int = 260, seed: int = 0,
                 eval_start=None, warmup: int = 5):
    """``(panel, segments)`` with the shape of the main panel: two funds, 1-minute bars of a
    shortened session (09:30 to 16:00, one bar every minute), daily bars built from them, a
    T-bill. ``warmup`` daily sessions come before the first session with bars."""
    from bench.panel import synthetic_panel

    rng = np.random.default_rng(seed)
    all_days = pd.bdate_range(end=pd.Timestamp(first) - pd.Timedelta(days=1), periods=warmup) \
        .append(pd.bdate_range(first, periods=sessions))
    bar_days = all_days[warmup:]
    names = ("SYN_QQQ", "SYN_SPY")
    minutes = 390
    frames, daily = {}, {k: {} for k in ("high", "low", "close")}
    for j, name in enumerate(names):
        steps = rng.normal(0.0, 0.0006, (len(all_days), minutes)) \
            + rng.normal(0.0003, 0.008, (len(all_days), 1)) / minutes
        level = 100.0 * (1 + j) * np.exp(np.cumsum(steps.ravel())).reshape(len(all_days), minutes)
        opens = np.c_[level[:, :1], level[:, :-1]]
        high, low = np.maximum(opens, level) * 1.0002, np.minimum(opens, level) * 0.9998
        for key, values in (("high", high.max(axis=1)), ("low", low.min(axis=1)),
                            ("close", level[:, -1])):
            daily[key][name] = pd.Series(values, index=all_days)
        times = (bar_days.repeat(minutes) + pd.Timedelta("9h30min")
                 + pd.to_timedelta(np.tile(np.arange(minutes), len(bar_days)), unit="min"))
        frames[name] = pd.DataFrame({"open": opens[warmup:].ravel(), "high": high[warmup:].ravel(),
                                     "low": low[warmup:].ravel(), "close": level[warmup:].ravel()},
                                    index=times)
    bars = pd.concat(frames, names=["symbol", "time"]).sort_index()
    wide = {k: pd.DataFrame(v) for k, v in daily.items()}
    closes = pd.Series(bar_days + pd.Timedelta("16h"), index=bar_days, name="close")
    panel = synthetic_panel(
        wide["close"], pd.Series(0.00008, index=all_days),
        extra={"bars": bars, "closes": closes, "high": wide["high"], "low": wide["low"],
               "close": wide["close"].copy(), "close_raw": wide["close"].copy()},
        eval_start=bar_days[0] if eval_start is None else eval_start)
    return panel, (rule.Segment(bar_days[0], names[0], (names[1], names[0])),)


def made_up_daily(first: str = "1990-01-02", sessions: int = 900, seed: int = 0,
                  second_from: int | None = None):
    """``(panel, segments)`` with the shape of a replication set: daily bars only. With
    ``second_from`` the second instrument has no price before that row and two segments are
    returned (the shape of the index set)."""
    from bench.panel import synthetic_panel

    rng = np.random.default_rng(seed)
    days = pd.bdate_range(first, periods=sessions)
    names = ("SYN_A", "SYN_B")
    close = pd.DataFrame(100.0 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, (sessions, 2)),
                                                  axis=0)), index=days, columns=names)
    span = np.abs(rng.normal(0.0, 0.008, (sessions, 2))) + 0.001
    at = rng.uniform(0.0, 1.0, (sessions, 2))
    low = close * (1.0 - span * at)
    high = close * (1.0 + span * (1.0 - at))
    if second_from is None:
        segments = (rule.Segment(days[0], names[1], (names[0], names[1])),)
    else:
        for frame in (close, high, low):
            frame.iloc[:second_from, 1] = np.nan
        segments = (rule.Segment(days[0], names[0], (names[0],)),
                    rule.Segment(days[second_from], names[1], (names[0], names[1])))
    panel = synthetic_panel(close, pd.Series(0.0002, index=days),
                            extra={"high": high, "low": low, "close": close.copy()})
    return panel, segments
