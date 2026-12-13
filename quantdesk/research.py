"""Parameter research: grid runs with an in-sample / out-of-sample split and a deflated Sharpe.

For a strategy with a ``research`` block in config::

    research:
      split: "2020-01-01"          # judged on data before this date only (or a fraction, 0.7)
      grid:                        # every combination is backtested
        min_return: [0.1, 0.2, 0.3]
        retrace: [0.25, 0.33, 0.5]

each combination is run over the full history; metrics are computed separately before
(in-sample, IS) and after (out-of-sample, OOS) the split. The best IS Sharpe is then
deflated for the number of trials (Bailey & López de Prado 2014): the probability that
its true Sharpe is above zero after accounting for selection among N tries, skewness and
fat tails. Results are appended to ``history/research/<strategy>.csv`` so every tested
parameter set is kept.
"""

from __future__ import annotations

import itertools
import json
import logging
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kurtosis, norm, skew

from . import metrics
from .backtest import run_backtest

log = logging.getLogger(__name__)

EULER = 0.5772156649


def expected_max_sharpe(sr_var: float, n_trials: int) -> float:
    """Expected maximum of N Sharpe estimates under the null of zero skill (per period)."""
    if n_trials < 2 or sr_var <= 0:
        return 0.0
    return float(np.sqrt(sr_var) * ((1 - EULER) * norm.ppf(1 - 1 / n_trials)
                                    + EULER * norm.ppf(1 - 1 / (n_trials * np.e))))


def deflated_sharpe(returns: pd.Series, trial_sharpes: list[float]) -> float | None:
    """Probability that the strategy's true (per-period) Sharpe exceeds the selection hurdle."""
    r = returns.dropna()
    if len(r) < 30 or r.std() == 0:
        return None
    sr = r.mean() / r.std()
    srs = np.array([s for s in trial_sharpes if s is not None and np.isfinite(s)]) / np.sqrt(252)
    sr0 = expected_max_sharpe(float(srs.var()) if len(srs) > 1 else 0.0, len(srs))
    g3, g4 = skew(r), kurtosis(r, fisher=False)
    denom = np.sqrt(max(1e-12, 1 - g3 * sr + (g4 - 1) / 4 * sr ** 2))
    return float(norm.cdf((sr - sr0) * np.sqrt(len(r) - 1) / denom))


def _grid(spec: dict) -> list[dict]:
    keys = list(spec)
    return [dict(zip(keys, combo, strict=True)) for combo in itertools.product(*spec.values())]


def _expand(combo: dict) -> dict:
    """``fast_slow: [50, 200]`` style keys set two params at once."""
    out = {}
    for k, v in combo.items():
        if "__" in k and isinstance(v, (list, tuple)):
            for kk, vv in zip(k.split("__"), v, strict=True):
                out[kk] = vv
        else:
            out[k] = v
    return out


def _stats(r: pd.Series) -> dict:
    m = metrics.summary(r) if len(r.dropna()) >= 10 else {}
    return {"sharpe": m.get("sharpe"), "cagr": m.get("cagr"), "max_dd": m.get("max_drawdown")}


def run_research(
    strategy: dict, run_fn, prices_or_bars, cost_bps: float, daily: bool = True
) -> dict:
    """Backtest every grid combination; return a summary and the per-trial rows."""
    spec = strategy["research"]
    rows, rets = [], {}
    split = None
    for combo in _grid(spec["grid"]):
        params = {**strategy["params"], **_expand(combo)}
        out = run_fn(prices_or_bars, params)
        if daily:
            r = run_backtest(prices_or_bars, out.weights, cost_bps).returns
            trades = int((out.weights.diff().abs().sum(axis=1) > 1e-9).sum())
        else:
            r = out.returns
            trades = int((r != 0).sum())
        if split is None:  # a date, or a fraction of the sample (for short intraday histories)
            sp = spec["split"]
            split = (r.index[min(len(r) - 1, int(len(r) * float(sp)))] if isinstance(sp, float)
                     else pd.Timestamp(sp))
        is_r, oos_r = r[r.index < split], r[r.index >= split]
        key = json.dumps(combo, sort_keys=True)
        rets[key] = is_r
        rows.append({"params": combo, "trades": trades,
                     **{f"is_{k}": v for k, v in _stats(is_r).items()},
                     **{f"oos_{k}": v for k, v in _stats(oos_r).items()}})
    ranked = sorted(rows, key=lambda x: -(x["is_sharpe"] if x["is_sharpe"] is not None else -9))
    best = ranked[0] if ranked else None
    dsr = None
    if best:
        dsr = deflated_sharpe(rets[json.dumps(best["params"], sort_keys=True)],
                              [x["is_sharpe"] for x in rows])
    current = {k: strategy["params"].get(k) for k in _expand({k: None for k in spec["grid"]})}
    return {
        "run_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "split": split.strftime("%Y-%m-%d") if split is not None else str(spec["split"]),
        "n_trials": len(rows), "metric": "Sharpe (in-sample)",
        "best": best, "deflated_sharpe": dsr, "trials": ranked, "current": current,
    }


def save_research(path: Path, strategy_id: str, res: dict, config_hash: str) -> None:
    """Append every trial of this run to the strategy's CSV (kept in git)."""
    path.mkdir(parents=True, exist_ok=True)
    f = path / f"{strategy_id}.csv"
    rows = [{"run_at": res["run_at"], "config_hash": config_hash, "split": res["split"],
             "deflated_sharpe": res["deflated_sharpe"],
             "params": json.dumps(t["params"], sort_keys=True),
             **{k: t[k] for k in t if k != "params"}} for t in res["trials"]]
    new = pd.DataFrame(rows)
    old = pd.read_csv(f) if f.exists() else pd.DataFrame()
    pd.concat([old, new], ignore_index=True).to_csv(f, index=False, float_format="%.6f")


def load_research(path: Path, strategy_id: str) -> dict | None:
    """The latest saved run, for builds that do not recompute (hourly refresh)."""
    f = path / f"{strategy_id}.csv"
    if not f.exists():
        return None
    df = pd.read_csv(f)
    if df.empty:
        return None
    last = df[df["run_at"] == df["run_at"].max()]
    trials = []
    for _, r in last.iterrows():
        t = {k: (None if pd.isna(v) else v) for k, v in r.items()
             if k not in ("run_at", "config_hash", "split", "deflated_sharpe")}
        t["params"] = json.loads(t["params"])
        trials.append(t)
    trials.sort(key=lambda x: -(x["is_sharpe"] if x["is_sharpe"] is not None else -9))
    return {"run_at": last["run_at"].iloc[0], "split": last["split"].iloc[0],
            "n_trials": len(trials), "best": trials[0], "trials": trials,
            "runs_total": int(df["run_at"].nunique()),
            "deflated_sharpe": (None if "deflated_sharpe" not in last
                                or pd.isna(last["deflated_sharpe"].iloc[0])
                                else float(last["deflated_sharpe"].iloc[0]))}
