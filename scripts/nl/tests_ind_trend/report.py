"""Runs, probes, saved paths and the statistics of protocol section 4, shared by run_dev.py and
run_locked.py so that both produce the same outputs."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import traceback
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, probes, registry, stats, validate  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_ind_trend import data, rule  # noqa: E402

CANDIDATE = "ind_trend"
BENCH_NOTE = "benchmark B1/B2, extra, no evidence"
# (name, hypothesis id in the registry, where the state comes from)
RUNS = (("candidate", "H1", "own"), ("B1", "H1-B1", "always_on"), ("B2", "H1-B2", "market"))
LOADERS = ("common.py", "loaders_factors.py", "loaders_xasset.py")
BEST_DAYS, TOP_NAMES, SUBPERIODS = 10, 5, 3


def stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def default_dirs() -> tuple[Path, Path]:
    """``(bulky, numbers)``: daily paths go outside git, numbers into the research folder."""
    return (data.store_root() / "nl_results" / CANDIDATE,
            registry.research_dir() / "results" / CANDIDATE)


def code_state() -> dict:
    """The commit, any uncommitted change in the frozen code (this folder, its constants, the
    bench) and the content hashes of the data loaders."""
    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        if done.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout.strip()
    changed = git("status", "--porcelain", "--", "scripts/nl/tests_ind_trend",
                  "config/research/ind_trend.yaml", "scripts/nl/bench")
    # the loaders belong to team 1B and may not be committed yet: pinned by content instead
    loaders = {n: hashlib.sha256((ROOT / "scripts" / "nl" / "data" / n).read_bytes()).hexdigest()
               for n in LOADERS}
    return {"commit": git("rev-parse", "HEAD"), "uncommitted": changed.splitlines(),
            "loaders_sha256": loaders}


def signal_of(source: str):
    return partial(rule.signal, source=source)


def b1_grid_dev(pre) -> dict:
    """B1 does not depend on the rule: the two sizings (their average is the 10-cell average)."""
    return {"sizing": list(pre.grid["sizing"])}


def grid_of(source: str, pre, b1_grid: dict) -> dict:
    return dict(b1_grid) if source == "always_on" else dict(pre.grid)


def probe_all(panel, pre, b1_grid: dict, cuts: int = 12, seed: int = 0) -> list[dict]:
    """The look-ahead probe on every cell of the candidate, B1 and B2. Weights only."""
    out = []
    for name, _, source in RUNS:
        for cell in validate.grid_cells(grid_of(source, pre, b1_grid)):
            got = probes.lookahead(signal_of(source), panel, cell, cuts=cuts, seed=seed)
            out.append({"run": name, "params": cell, "ok": got.ok, "passed": got.passed,
                        "reacts": got.reacts, "reacts_to": got.reacts_to,
                        "message": got.message(), "warnings": got.warnings,
                        "cuts": got.cuts})
    return out


def run_all(panel, pre, *, team: str, purpose: str, b1_grid: dict, on_result=None) -> dict:
    """The candidate grid, B1 and B2 through the engine (lag 1, the pre-registered costs, cash
    at T-bill, missing="hold"). ``on_result(name, grid_result)`` is called after each, so that
    a path is saved before anything else can fail."""
    costs = engine.Costs(**pre.costs)
    out = {}
    for name, hypothesis, source in RUNS:
        info = None
        if panel.kind != "synthetic":
            info = engine.RunInfo(
                team=team, candidate=pre.id, hypothesis_id=hypothesis, purpose=purpose,
                params={} if source == "own" else {"source": source},
                note="" if source == "own" else BENCH_NOTE)
        out[name] = engine.run_grid(panel, signal_of(source), grid_of(source, pre, b1_grid),
                                    costs, cash=pre.cash, info=info, lag=1, missing="hold")
        if on_result is not None:
            on_result(name, out[name])
    return out


def save_paths(folder: Path, label: str, grid_result) -> None:
    """Daily columns and held weights of the average and of every cell, as parquet."""
    folder.mkdir(parents=True, exist_ok=True)
    paths = {"average": grid_result.average}
    paths |= {engine.combo_key(c): r
              for c, r in zip(grid_result.cells, grid_result.results, strict=True)}
    pd.concat({k: r.daily for k, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_daily.parquet")
    pd.concat({k: r.held for k, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_held.parquet")


def write_json(path: Path, obj) -> None:
    if path.exists():
        raise FileExistsError(f"{path} exists: results are not overwritten")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(json_safe(obj), indent=1) + "\n")


# ------------------------------------------------------------------------------- statistics
def _try(out: dict, key: str, how) -> None:
    """A block that fails is recorded with its error and printed; the others are still computed
    (a one-time read must not be lost to one statistic)."""
    try:
        out[key] = how()
    except Exception as exc:
        out[key] = {"error": f"{type(exc).__name__}: {exc}"}
        out.setdefault("errors", []).append(key)
        print(f"STATISTIC {key} FAILED:\n{traceback.format_exc()}", file=sys.stderr)


def _aligned(y: pd.Series, x: pd.Series) -> tuple[pd.Series, pd.Series, int]:
    """Both on the days of ``y`` on which ``x`` has a value, and the number of days dropped."""
    x = x.reindex(y.index)
    keep = x.notna().to_numpy()
    return y[keep], x[keep], int((~keep).sum())


def _total(r: pd.Series) -> float:
    return float(np.prod(1.0 + r.to_numpy()) - 1.0)


def path_block(daily: pd.DataFrame, seed: int) -> dict:
    """Sharpe with bootstrap interval, double cost, t of the mean, totals and exposure."""
    x, net = daily["excess"], daily["net"]
    years = len(daily) / 252
    boot = stats.bootstrap_sharpe(x, seed=seed)
    return {
        "sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"], "block": boot["block"],
        "sharpe_double_cost": stats.sharpe(daily["excess_2x"])["sharpe"],
        "t_mean_excess": stats.mean_t(x)["t"], "mean_excess_ann": float(x.mean() * 252),
        "vol_ann": float(x.std() * np.sqrt(252)), "n_days": len(daily),
        "cagr_total": float((1.0 + _total(net)) ** (1.0 / years) - 1.0),
        "total_excess": _total(x), "drawdown": stats.drawdown(net),
        "mean_exposure": float(daily["exposure"].mean()), "mean_positions": float(
            daily["n_pos"].mean()),
        "share_days_all_cash": float((daily["exposure"] == 0).mean()),
    }


def cells_block(grid_result, seed: int) -> list[dict]:
    out = []
    for cell, result in zip(grid_result.cells, grid_result.results, strict=True):
        daily = result.daily
        block = path_block(daily, seed)
        block["turnover_year"] = stats.turnover_year(daily["turnover"])["turnover_year"]
        out.append({"params": cell, **block})
    return out


def diagnostics_block(grid_result) -> dict:
    """Skipped orders, carried prices and unfilled rows summed over the cells."""
    keys = ("n_missing_prices", "n_skipped_orders", "n_unfilled", "n_delistings")
    return {k: int(sum(r.diagnostics.get(k, 0) for r in grid_result.results)) for k in keys}


def deflated_block(x: pd.Series, grid_result) -> dict:
    """Own trials as bench.tier counts them (the registry's development runs, benchmarks
    included), the 10 cells alone for information, and all trials of the programme."""
    cells = [stats.sharpe(grid_result.excess[k])["sharpe"] for k in grid_result.excess]
    own = registry.own_trials(CANDIDATE)
    n = max(len(cells), own or 0)
    spread = registry.own_trial_sharpes(CANDIDATE) if n > len(cells) else cells
    out = {"own": stats.dsr(x, trial_sharpes=spread, n_trials=n),
           "grid_only": stats.dsr(x, trial_sharpes=cells), "registered_own_trials": own}
    every, count = registry.trial_sharpes(), registry.count_trials()
    out["programme"] = stats.dsr(x, trial_sharpes=every, n_trials=count) if len(every) > 1 \
        else None
    return out


def alpha_block(y: pd.Series, others: dict) -> dict:
    """Newey-West alpha of ``y`` against each benchmark's excess returns."""
    out = {}
    for name, x in others.items():
        if x is None:
            out[name] = {"error": "series not available"}
            continue
        yy, xx, dropped = _aligned(y, x)
        fit = stats.newey_west_alpha(yy, xx.rename(name))
        out[name] = {**fit, "days_dropped": dropped}
    return out


def mix_block(pre, cand: pd.Series, spy_excess: pd.Series | None, seed: int) -> dict:
    """Gain of the SPY/T-bill portfolio when the candidate joins with the pre-registered rule."""
    if spy_excess is None:
        return {"error": "no SPY series"}
    y, x, dropped = _aligned(cand, spy_excess)
    mixed = stats.mix_with_base(x, y, rule=pre.mix["rule"])
    start = mixed["n_warmup"]
    gain = stats.bootstrap_sharpe_diff(mixed["mix"].iloc[start:], x.iloc[start:], seed=seed)
    return {**gain, "rule": pre.mix["rule"], "days_dropped": dropped, "warmup_days": start,
            "mix_weight_candidate_mean": float(mixed["weights"]["cand"].iloc[start:].mean())}


def statistics(pre, results: dict, *, spy_total: pd.Series | None, mkt_rf: pd.Series | None,
               seed: int = 0) -> dict:
    """All statistics of protocol section 4 for one evaluation window.

    ``results``: what :func:`run_all` gave. ``spy_total``: daily total returns of SPY (None if
    there are none); ``mkt_rf``: daily excess returns of the market factor."""
    grid = results["candidate"]
    head = validate.headline(pre, grid)
    daily = head.daily
    b1 = validate.from_result(results["B1"].average).daily
    b2 = validate.headline(pre, results["B2"]).daily
    x, rf = daily["excess"], daily["rf"]
    spy = None
    if spy_total is not None:
        common = spy_total.reindex(daily.index)
        spy = (common - rf).where(common.notna())
    paths = {"candidate": daily, "B1": b1, "B2": b2}
    out: dict = {"window": [daily.index[0], daily.index[-1]], "n_days": len(daily),
                 "dataset": head.dataset, "settings": head.settings,
                 "diagnostics": diagnostics_block(grid), "errors": []}

    for name, path in paths.items():
        _try(out, f"path_{name}", lambda p=path: path_block(p, seed))
    _try(out, "cells_candidate", lambda: cells_block(grid, seed))
    _try(out, "cells_B1", lambda: cells_block(results["B1"], seed))
    _try(out, "cells_B2", lambda: cells_block(results["B2"], seed))
    _try(out, "plateau_share", lambda: validate.plateau_share(
        [stats.sharpe(grid.excess[k])["sharpe"] for k in grid.excess]))
    _try(out, "alpha", lambda: alpha_block(x, {"B1": b1["excess"], "SPY": spy, "mkt_rf": mkt_rf}))
    for name, other in (("B1", b1), ("B2", b2)):
        _try(out, f"sharpe_diff_{name}",
             lambda o=other: stats.bootstrap_sharpe_diff(x, o["excess"], seed=seed))
    _try(out, "falsifiers", lambda: {
        f"excess_sharpe_above_{n}": stats.sharpe(x)["sharpe"] > stats.sharpe(o["excess"])["sharpe"]
        for n, o in (("B1", b1), ("B2", b2))})
    _try(out, "mix_with_spy", lambda: mix_block(pre, x, spy, seed))
    _try(out, "deflated_sharpe", lambda: deflated_block(x, grid))
    _try(out, "pbo", lambda: stats.cscv_pbo(grid.excess))
    for name, path in paths.items():
        _try(out, f"years_{name}", lambda p=path: stats.year_table(p["excess"], p["rf"]))
        _try(out, f"subperiods_{name}",
             lambda p=path: stats.subperiod_table(p["excess"], k=SUBPERIODS))
    _try(out, "year_share", lambda: stats.year_share(x))
    _try(out, "without_best_days", lambda: stats.drop_best_days(x, BEST_DAYS))
    _try(out, "top_names", lambda: stats.top_names_share(grid.average.contributions, TOP_NAMES))
    _try(out, "turnover", lambda: stats.turnover_year(daily["turnover"]))
    _try(out, "cost_break_even",
         lambda: stats.cost_break_even(daily, cost_bps=pre.costs["bps"]))
    _try(out, "min_detectable_sharpe", lambda: stats.min_detectable_sharpe(x, seed=seed))
    return out


def summary_lines(name: str, out: dict) -> str:
    """A short print of the headline figures."""
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, "
             f"{out['n_days']} days, diagnostics {out['diagnostics']}"]
    for key in ("candidate", "B1", "B2"):
        p = out[f"path_{key}"]
        if "error" not in p:
            lines.append(f"{key:9s} Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to {p['hi']:.3f}), "
                         f"double cost {p['sharpe_double_cost']:.3f}, t {p['t_mean_excess']:.2f}")
    lines.append(f"falsifiers {out['falsifiers']}; errors {out['errors']}")
    return "\n".join(lines)
