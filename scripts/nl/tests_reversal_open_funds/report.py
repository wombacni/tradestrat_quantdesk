"""Books and statistics of reversal_open_funds, shared by run_dev.py, run_locked.py and
run_replication.py.

Books (registry hypothesis id; rows of the pre-registration):
    cells        H1          the rule, one per exit level (headline: their average)
    next_close   C1          the same rule filled at the next close
    twin         C2          equal weight of the funds, reset monthly to the cell's mean exposure
                             (``twin_frozen``: at the level frozen in development)
    spy, spy_beta C3         SPY held; SPY at the cell's beta on SPY beside T-bills
    slot_24      C4          slot 1/24, gross 1
    day_close    C5          sold at the close of the entry day (the exit level plays no part)
    stale        C6          fills with open = previous close moved to that day's close
    random       C7          1,000 random placements of each fund's holding runs (one row a cell)
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from bench import engine, events, registry, stats, validate

from quantdesk.validation import json_safe

from . import data, rule

CANDIDATE = data.ID
ROOT = Path(__file__).resolve().parents[3]
N_BOOT = 5000
SEED = 0
FROZEN_CODE = ("scripts/nl/tests_reversal_open_funds",
               "config/research/reversal_open_funds.yaml", "scripts/nl/bench")
WITHOUT_YEARS = (2020, 2022)


def results_dir() -> Path:
    return ROOT / "docs" / "research" / "next-level" / "results" / CANDIDATE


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
    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        if done.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout.strip()
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *FROZEN_CODE).splitlines()}


def key_of(cell: dict) -> str:
    return f"{float(cell['exit_above']):g}"


# ------------------------------------------------------------------------------------- runs
def real_entries(panel, ibs_frame: pd.DataFrame, exit_above: float):
    """(entry, leave, priority) of the rule's own decisions on the evaluation days, days x funds:
    the input of ``rule.fast_book``, and the runs' lengths."""
    days = panel.prices.loc[panel.eval_start:panel.eval_end].index
    x = ibs_frame.loc[days].to_numpy(float)
    n, m = x.shape
    entry, leave = np.zeros((n, m), bool), np.zeros((n, m), bool)
    priority = np.zeros((n, m))
    lengths = [[] for _ in range(m)]
    for j in range(m):
        for s, d in rule.runs(x[:, j], rule.CONFIG["entry_below"], exit_above):
            if s + 1 >= n:
                continue
            entry[s + 1, j], priority[s + 1, j] = True, x[s, j]
            if d is not None and d + 1 < n:
                leave[d + 1, j] = True
                lengths[j].append(d - s)
            else:
                lengths[j].append(n - 1 - s)
    return entry, leave, priority, lengths


def fast_inputs(panel, costs: engine.Costs):
    days = panel.prices.loc[panel.eval_start:panel.eval_end].index
    names = list(panel.prices.columns)
    bps = engine.costs_for(panel, costs).array("bps", names, np.ones(len(names), bool))
    return (panel.extra["open"].loc[days, names].to_numpy(float),
            panel.prices.loc[days].to_numpy(float), panel.rf.loc[days].to_numpy(float), bps)


def fast_nets(panel, costs, entry, leave, priority) -> np.ndarray:
    open_, close, rf, bps = fast_inputs(panel, costs)
    spread = engine.costs_for(panel, costs).financing_spread / panel.ppy
    return rule.fast_book(open_, close, rf, bps, entry, leave, priority,
                          slot=rule.CONFIG["slot"], max_positions=rule.CONFIG["max_positions"],
                          max_gross=rule.CONFIG["max_gross"], spread_day=spread)


def random_rank(panel, ibs_frame, cell: dict, result, costs, draws: int | None = None) -> dict:
    """Row 7: the cell's compound return among random placements of its own holding runs."""
    draws = draws or int(rule.CONFIG["random"]["draws"])
    rng = np.random.default_rng(int(rule.CONFIG["random"]["seed"]))
    _, _, _, lengths = real_entries(panel, ibs_frame, cell["exit_above"])
    n, m = len(result.daily), len(lengths)
    entry, leave = np.zeros((draws, n, m), bool), np.zeros((draws, n, m), bool)
    priority = rng.random((draws, n, m)).astype(np.float32)
    rows = np.arange(draws)[:, None]
    for j, own in enumerate(lengths):
        starts, long = rule.random_runs(np.array(own, int), n - 1, draws, rng)
        if not own:
            continue
        entry[rows, starts + 1, j] = True
        sale = starts + 1 + long
        keep = sale < n
        leave[np.broadcast_to(rows, sale.shape)[keep], sale[keep], j] = True
    net = fast_nets(panel, costs, entry, leave, priority)
    growth = np.prod(1.0 + net, axis=0) ** (panel.ppy / n) - 1.0
    own = cagr(result.daily["net"], panel.ppy)
    return {"draws": int(draws), "book_cagr": own,
            "share_of_placements_below": float((growth < own).mean()),
            "placements_cagr": {"mean": float(growth.mean()),
                                **{f"p{q}": float(np.percentile(growth, q))
                                   for q in (5, 50, 95)}}}


def engine_check(panel, ibs_frame, grid_result, costs) -> dict:
    """The fast book run on the rule's own orders must reproduce the bench's daily returns."""
    out = {}
    for cell, result in zip(grid_result.cells, grid_result.results, strict=True):
        entry, leave, priority, _ = real_entries(panel, ibs_frame, cell["exit_above"])
        net = fast_nets(panel, costs, entry[None], leave[None], priority[None])[:, 0]
        out[key_of(cell)] = float(np.abs(net - result.daily["net"].to_numpy()).max())
    return out


def run_books(panel, *, grid: dict, costs: engine.Costs, cash: str, team: str, purpose: str,
              other_purpose: str, frozen: dict | None = None, full: bool = True,
              missing: str = "error", draws: int | None = None, on_result=None) -> dict:
    """Every book of one window through the bench; a real panel writes one registry row a run.
    ``frozen``: {"exposure": {cell: level}, "beta": {cell: level}} of development (locked
    period). ``full``: rows 3 to 7 (not in the replication set)."""
    synthetic = panel.kind == "synthetic"
    if synthetic and isinstance(costs.bps, dict):    # made-up names are the real ones with "SYN"
        costs = replace(costs, bps={**costs.bps, **{f"SYN{k}": v for k, v in costs.bps.items()}})
    out: dict = {}
    ibs_frame = rule.signals(panel)
    bars = data.ohlc(panel)
    cells = validate.grid_cells(grid)

    def info(hypothesis, params, kind, note=""):
        if synthetic:
            return None
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                              purpose=kind, params=params, note=note)

    def done(name, result):
        out[name] = result
        if on_result is not None:
            on_result(name, result)

    def book(orders, hypothesis, params, kind, slots=None):
        slots = slots or rule.CONFIG
        return events.run_events(
            panel, orders, costs, cash=cash, info=info(hypothesis, params, kind), ohlc=bars,
            max_gross=slots["max_gross"], max_positions=slots["max_positions"], missing=missing)

    def table(cell, **kw):
        kw.setdefault("slot", rule.CONFIG["slot"])
        return rule.orders(ibs_frame, cell["exit_above"], start=panel.eval_start, **kw)

    def rows(hypothesis, row, make, slots=None, kind=None):
        return engine.collect(cells, [book(make(c), hypothesis, {**c, "row": row},
                                           kind or other_purpose, slots) for c in cells])

    done("cells", rows("H1", "rule", table, kind=purpose))
    done("next_close", rows("C1", "next_close", lambda c: table(c, at="close")))

    names = list(panel.prices.columns)

    def constant(level, hypothesis, params, members=names):
        return engine.run_weights(
            panel, rule.month_weights(panel.prices, level, members, panel.eval_start), costs,
            cash=cash, lag=1, missing=missing, info=info(hypothesis, params, other_purpose))

    def twins(levels, row):
        return engine.collect(cells, [
            constant(levels[key_of(c)], "C2",
                     {**c, "row": row, "level": rounded(levels[key_of(c)])}) for c in cells])

    own = {key_of(c): round(float(r.daily["exposure"].mean()), 6)
           for c, r in zip(cells, out["cells"].results, strict=True)}
    out["own_exposure"] = own
    done("twin", twins(own, "equal_weight_own_exposure"))
    if frozen is not None:
        done("twin_frozen", twins(frozen["exposure"], "equal_weight_frozen_exposure"))
    if not full:
        return out

    spy_costs = costs
    spy = "SPY" if "SPY" in names else names[0]      # a made-up panel may lack it
    done("spy", engine.run_weights(
        panel, rule.month_weights(panel.prices, 1.0, [spy], panel.eval_start), spy_costs,
        cash=cash, lag=1, missing=missing, info=info("C3", {"row": "spy"}, other_purpose)))
    own_beta = {key_of(c): round(float(stats.newey_west_alpha(
        r.daily["excess"], out["spy"].daily["excess"].rename("spy"))["betas"]["spy"]), 6)
        for c, r in zip(cells, out["cells"].results, strict=True)}
    out["own_beta"] = own_beta
    beta = frozen["beta"] if frozen is not None else own_beta
    done("spy_beta", engine.collect(cells, [
        constant(beta[key_of(c)], "C3", {**c, "row": "spy_at_beta",
                                         "level": rounded(beta[key_of(c)])}, [spy])
        for c in cells]))

    small = rule.CONFIG["parent_slot"]
    done("slot_24", rows("C4", "slot_24", lambda c: table(c, slot=small["slot"]), slots=small))
    done("day_close", book(table(cells[0], same_day_exit=True), "C5", {"row": "day_close"},
                           other_purpose))
    stale = data.stale_opens(panel)
    done("stale", rows("C6", "stale_fills_at_close", lambda c: table(c, stale=stale)))

    ranks = {}
    for cell, result in zip(cells, out["cells"].results, strict=True):
        got = random_rank(panel, ibs_frame, cell, result, costs, draws)
        ranks[key_of(cell)] = got
        if not synthetic:
            days = result.daily.index
            registry.record_run(
                info("C7", {**cell, "row": "random_placements", "draws": got["draws"]},
                     other_purpose), panel.dataset, (days[0], days[-1]), None,
                f"{got['draws']} random placements, looked at as a distribution only; share "
                f"below the book {got['share_of_placements_below']:.3f}")
    out["random"] = ranks
    out["engine_check_max_abs_daily_gap"] = engine_check(panel, ibs_frame, out["cells"], costs)
    return out


def save_paths(folder: Path, label: str, name: str, result) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    if isinstance(result, engine.GridResult):
        paths = {key_of(c): r for c, r in zip(result.cells, result.results, strict=True)}
        paths["average"] = result.average
    else:
        paths = {name: result}
    pd.concat({k: r.daily for k, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_{name}_daily.parquet")
    pd.concat({k: r.held for k, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_{name}_held.parquet")
    trades = [r.trades.assign(book=k) for k, r in paths.items() if hasattr(r, "trades")]
    if trades:
        pd.concat(trades).to_parquet(folder / f"{label}_{name}_trades.parquet")


# ------------------------------------------------------------------------------- statistics
def cagr(returns: pd.Series, ppy: int) -> float:
    return float(np.prod(1.0 + returns.to_numpy()) ** (ppy / len(returns)) - 1.0)


def path_block(daily: pd.DataFrame, ppy: int) -> dict:
    boot = stats.bootstrap_sharpe(daily["excess"], n_boot=N_BOOT, seed=SEED, ppy=ppy)
    fall = stats.drawdown(daily["net"])
    return {
        "sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"],
        "sharpe_double_cost": stats.sharpe(daily["excess_2x"], ppy)["sharpe"],
        "cagr": cagr(daily["net"], ppy), "cagr_double_cost": cagr(daily["net_2x"], ppy),
        "mean_excess_a_year": float(daily["excess"].mean() * ppy),
        "volatility": float(daily["excess"].std(ddof=1) * np.sqrt(ppy)),
        "largest_loss": fall["depth"], "peak": fall["peak"], "trough": fall["trough"],
        "worst_day": float(daily["net"].min()), "worst_day_date": daily["net"].idxmin(),
        "share_of_days_invested": float((daily["exposure"] > 0).mean()),
        "mean_exposure": float(daily["exposure"].mean()),
        "mean_exposure_when_invested": float(daily.loc[daily["exposure"] > 0, "exposure"].mean())
        if (daily["exposure"] > 0).any() else 0.0,
        "largest_exposure": float(daily["exposure"].max()),
        "turnover_a_year": float(daily["turnover"].mean() * ppy),
        "cost_a_year": float(daily["cost"].mean() * ppy),
        "financing_a_year": float(daily["financing"].mean() * ppy),
        "first": daily.index[0], "last": daily.index[-1], "n": len(daily),
    }


def difference_block(y: pd.DataFrame, x: pd.DataFrame, ppy: int) -> dict:
    """y minus x, day by day: mean a year with Newey-West t and 95% interval, the paired
    bootstrap difference of the excess Sharpe ratios and the compound returns' gap."""
    gap = (y["net"] - x["net"]).rename("difference")
    mean = stats.mean_t(gap, ppy=ppy)
    se = abs(mean["mean_ann"] / mean["t"]) if mean["t"] else float("nan")
    boot = stats.bootstrap_sharpe_diff(y["excess"], x["excess"], n_boot=N_BOOT, seed=SEED,
                                       ppy=ppy)
    return {"mean_a_year": mean["mean_ann"], "t": mean["t"],
            "ci95": [mean["mean_ann"] - 1.959964 * se, mean["mean_ann"] + 1.959964 * se],
            "mean_a_year_double_cost": float((y["net_2x"] - x["net_2x"]).mean() * ppy),
            "sharpe_diff": boot["diff"], "sharpe_diff_lo": boot["lo"],
            "sharpe_diff_hi": boot["hi"], "cagr_gap": cagr(y["net"], ppy) - cagr(x["net"], ppy),
            "positive": bool(mean["mean_ann"] > 0)}


def group_block(result: engine.GridResult) -> dict:
    """Net result per trade and contribution by group (broad, sectors, countries)."""
    out = {}
    for cell, one in zip(result.cells, result.results, strict=True):
        t = one.trades
        per = {}
        for group, funds in rule.CONFIG["groups"].items():
            own = t[t["symbol"].isin(funds)]
            per[group] = {"trades": int(len(own)),
                          "net_per_trade_bp": float(own["ret"].mean() * 1e4) if len(own) else None,
                          "contribution": float(one.contributions.reindex(funds).sum())}
        refused = one.rejected["reason"].value_counts().to_dict()
        out[key_of(cell)] = {"groups": per, "trades": int(len(t)),
                             "net_per_trade_bp": float(t["ret"].mean() * 1e4),
                             "median_days": float(t["days"].median()),
                             "refused": {str(k): int(v) for k, v in refused.items()}}
    return out


def statistics(books: dict, panel) -> dict:
    ppy = panel.ppy
    daily = {n: books[n].average.daily for n in ("cells", "next_close", "twin", "twin_frozen",
                                                 "spy_beta", "slot_24", "stale") if n in books}
    daily |= {n: books[n].daily for n in ("spy", "day_close") if n in books}
    head = daily["cells"]
    out: dict = {
        "window": [panel.eval_start, panel.eval_end],
        "books": {n: path_block(d, ppy) for n, d in daily.items()},
        "cells": {key_of(c): path_block(r.daily, ppy)
                  for c, r in zip(books["cells"].cells, books["cells"].results, strict=True)},
        "against": {n: difference_block(head, d, ppy) for n, d in daily.items() if n != "cells"},
        "own_exposure": books["own_exposure"],
    }
    without = ~head.index.year.isin(WITHOUT_YEARS)
    if without.any() and not without.all():
        out["without_2020_and_2022"] = {
            "cells": path_block(head[without], ppy),
            "against": {n: difference_block(head[without], d[without], ppy)
                        for n, d in daily.items() if n != "cells"}}
    out["year_table"] = {n: {y: v["return"] for y, v in stats.year_table(
        d["excess"], d["rf"], ppy=ppy).items()} for n, d in daily.items()}
    if "spy" in daily:
        out["alpha_spy"] = stats.newey_west_alpha(head["excess"],
                                                  daily["spy"]["excess"].rename("spy"), ppy=ppy)
        f = panel.extra["factors"].reindex(head.index).dropna()
        if len(f) > 250:
            out["alpha_factors"] = stats.newey_west_alpha(head.loc[f.index, "excess"], f, ppy=ppy)
            out["alpha_factors"]["days_without_factor_data"] = int(len(head) - len(f))
    even = stats.cost_break_even(head, ppy=ppy)
    bp = head["cost"].sum() / head["turnover"].sum() * 1e4 if head["turnover"].sum() else 0.0
    out["break_even"] = {**even, "mean_cost_bp_per_side": float(bp),
                         "break_even_bp_per_side": float(even["multiple"] * bp)}
    out["trades"] = group_block(books["cells"])
    if "random" in books:
        out["random"] = books["random"]
        out["engine_check_max_abs_daily_gap"] = books["engine_check_max_abs_daily_gap"]
    return out


def registry_rows() -> dict:
    frame = registry.read()
    own = frame[frame["candidate"] == CANDIDATE]
    return {"total": int(len(own)), **{str(k): int(v) for k, v in
                                       own.groupby("purpose").size().items()}}


def parent_trials() -> list[float]:
    """Sharpe ratios of the parent family's trials, from the corrected records."""
    out = []
    for name in ("meanrev_etf_fresh", "meanrev_etf_book", "meanrev_etf_opt"):
        path = ROOT / "history" / "snapshots" / "local-2026-12-22" / name / "trials.json"
        out += [float(t["sharpe"]) for t in json.loads(path.read_text())["trials"]
                if t.get("sharpe") is not None]
    return out


PARENT_TRIAL_COUNT = 74


def line_dsr(excess: pd.Series, ppy: int) -> dict:
    """Deflated Sharpe on the line's trials (74 of the parent family plus this candidate's)."""
    own = registry.own_trial_sharpes(CANDIDATE)
    n = PARENT_TRIAL_COUNT + int(registry.own_trials(CANDIDATE) or 0)
    got = stats.dsr(excess, trial_sharpes=parent_trials() + own, n_trials=n, ppy=ppy)
    return {"dsr": got["dsr"], "n_trials": n}


def with_dsr(inputs, excess, ppy):
    got = line_dsr(excess, ppy)
    return replace(inputs, dsr=got["dsr"], n_trials=got["n_trials"])


def summary_lines(label: str, out: dict) -> str:
    lines = [f"== {label}: {out['window'][0]} to {out['window'][1]}"]
    for name, p in out["books"].items():
        lines.append(f"{name:12s} Sharpe {p['sharpe']:.2f} [{p['lo']:.2f}, {p['hi']:.2f}] "
                     f"CAGR {p['cagr']:.2%} loss {p['largest_loss']:.0%} "
                     f"exposure {p['mean_exposure']:.2f} "
                     f"invested {p['share_of_days_invested']:.0%}")
    for name, d in out["against"].items():
        lines.append(f"minus {name:12s} {d['mean_a_year']:+.2%} a year (t {d['t']:.2f}), "
                     f"Sharpe {d['sharpe_diff']:+.2f} [{d['sharpe_diff_lo']:.2f}, "
                     f"{d['sharpe_diff_hi']:.2f}]")
    return "\n".join(lines)
