"""Validation toolkit: one yardstick for every strategy.

Pure functions on daily net return series. Nothing here knows about a specific strategy; the
input is either a return matrix (one column per parameter combination, computed once over the
full sample) or a callable ``params -> daily net returns`` that builds it.

- :func:`walk_forward`: rolling (or expanding) train / test folds, a selection rule applied to the
  training window only, the chosen combination's returns in the following test window, stitched
  into one out-of-sample series.
- :func:`plateau_scores` / :func:`plateau_report`: neighbourhood averages on the parameter grid,
  so broad stable regions beat isolated peaks.
- :func:`sharpe_ci`: stationary block bootstrap (Politis & Romano 1994) confidence interval for
  the annualised Sharpe ratio.
- :func:`probabilistic_sharpe` / :func:`deflated_sharpe` (Bailey & López de Prado 2012, 2014).
- :func:`validate`: one compact, JSON-safe dict per strategy.

Why computing each combination once over the full sample is allowed: strategies obey the
no-look-ahead contract (weights at the close of t earn t+1), and parameters are fixed per run,
so a combination's return on day t only depends on data up to t-1. Selecting a combination on
the training window and reading its returns in the test window is then exactly what a live
re-optimisation at the fold boundary would have produced, apart from the switching cost (see
``switch_cost_bps`` in :func:`walk_forward`).

Project-wide defaults live in the ``validation:`` section of ``config/strategies.yaml``; the
values in :data:`DEFAULTS` are the fallback when that section (or the file) is missing.
"""

from __future__ import annotations

import json
import logging
import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import kurtosis, norm, skew

from . import metrics, stats_cache

log = logging.getLogger("quantdesk.validation")

TRADING_DAYS = metrics.TRADING_DAYS
EULER = 0.5772156649

DEFAULTS: dict = {
    "train_years": 3.0,         # rolling training window (ignored when expanding)
    "test_years": 1.0,          # length of each out-of-sample window
    "expanding": False,         # True: train on everything before the test window
    "embargo_days": 5,          # trading days dropped between train end and test start
    "selection": "plateau",     # plateau | best
    "plateau_stat": "mean",     # mean | median of a combination and its grid neighbours
    "switch_cost_bps": 10.0,    # charged on the first test day when the chosen set changes
    "min_train_obs": 126,
    "min_test_obs": 21,
    "bootstrap_resamples": 2000,
    "block_length": "auto",     # mean block length in days, or "auto" (Politis & White)
    "ci": 0.95,
    "seed": 0,
}

_CONFIG = Path(__file__).resolve().parents[1] / "config" / "strategies.yaml"


def load_settings(path: str | Path | None = None) -> dict:
    """:data:`DEFAULTS` overlaid with the ``validation:`` section of the strategies config."""
    p = Path(path) if path is not None else _CONFIG
    cfg = yaml.safe_load(p.read_text()) if p.exists() else {}
    return {**DEFAULTS, **((cfg or {}).get("validation") or {})}


# ---------------------------------------------------------------------------- helpers

def combo_key(combo: dict) -> str:
    """Column name of a combination; the same key ``research.run_research`` uses."""
    return json.dumps(combo, sort_keys=True)


def annual_sharpe(r: pd.Series | np.ndarray, periods_per_year: int = TRADING_DAYS) -> float:
    """Annualised Sharpe of a return series (0 for a flat series, NaN if fewer than 2 obs)."""
    x = np.asarray(pd.Series(r).dropna(), dtype=float)
    if len(x) < 2:
        return float("nan")
    sd = x.std(ddof=1)
    return float(x.mean() / sd * np.sqrt(periods_per_year)) if sd > 0 else 0.0


def _col_sharpes(x: np.ndarray, periods_per_year: int) -> np.ndarray:
    """Annualised Sharpe of every column of a 2-D array (flat columns score 0)."""
    sd = x.std(axis=0, ddof=1)
    mu = x.mean(axis=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.where(sd > 0, mu / sd * np.sqrt(periods_per_year), 0.0)
    return s


def _stats(r: pd.Series) -> dict:
    """Sharpe / CAGR / max drawdown via ``metrics.summary``."""
    r = r.dropna()
    m = metrics.summary(r) if len(r) >= 2 else {}
    return {"sharpe": m.get("sharpe"), "cagr": m.get("cagr"), "max_dd": m.get("max_drawdown"),
            "n_obs": int(len(r)), "start": m.get("start"), "end": m.get("end")}


def json_safe(obj):
    """Recursively turn numpy / pandas objects into plain JSON types; NaN and inf become None."""
    if isinstance(obj, dict):
        return {str(k): json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [json_safe(v) for v in obj]
    if isinstance(obj, pd.Series):
        return [json_safe(v) for v in obj.tolist()]
    if isinstance(obj, pd.DataFrame):
        return [json_safe(r) for r in obj.to_dict(orient="records")]
    if isinstance(obj, (pd.Timestamp, np.datetime64)):
        return None if pd.isna(obj) else pd.Timestamp(obj).strftime("%Y-%m-%d")
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        return float(obj) if math.isfinite(obj) else None
    if obj is None or isinstance(obj, str):
        return obj
    if obj is pd.NaT:
        return None
    return str(obj)


# ------------------------------------------------------------------- return matrix

def returns_matrix(run: Callable[[dict], pd.Series], grid: dict,
                   base_params: dict | None = None) -> tuple[pd.DataFrame, list[dict]]:
    """Daily net returns of every grid combination, one column each (key: :func:`combo_key`).

    ``run(params)`` must return a daily net return series for the full parameter dict
    ``{**base_params, **combo}``. Grid keys such as ``fast__slow: [[10, 30], [20, 60]]`` set two
    parameters at once, exactly as in ``research.run_research``. Dates where a combination has
    no return yet (it starts trading later) are filled with 0: the strategy was flat.
    """
    from .research import _expand, _grid  # research imports this module

    combos = _grid(grid)
    cols = {combo_key(c): run({**(base_params or {}), **_expand(c)}) for c in combos}
    return pd.DataFrame(cols).sort_index().fillna(0.0), combos


def strategy_returns_matrix(strategy: dict, run_fn, data, cost_bps: float,
                            daily: bool = True) -> tuple[pd.DataFrame, list[dict]]:
    """:func:`returns_matrix` for a config entry with a ``research.grid``, as ``run_research``
    runs it: daily strategies go through ``run_backtest`` at ``cost_bps``, intraday ones
    (``daily=False``) use the strategy's own net returns."""
    from .backtest import run_backtest

    def run(params: dict) -> pd.Series:
        out = run_fn(data, params)
        return run_backtest(data, out.weights, cost_bps).returns if daily else out.returns

    return returns_matrix(run, strategy["research"]["grid"], strategy.get("params"))


# --------------------------------------------------------------- grid neighbourhoods

def _axis_order(values: list, spec: list | None) -> list[str]:
    """Ordered axis values as JSON strings (lists and None are allowed as grid values)."""
    if spec is not None:
        return [json.dumps(v) for v in spec]
    uniq = []
    for v in values:
        if json.dumps(v) not in [json.dumps(u) for u in uniq]:
            uniq.append(v)
    try:
        uniq = sorted(uniq, key=lambda v: (v is not None, v))
    except TypeError:
        pass  # mixed types: keep first-appearance order
    return [json.dumps(v) for v in uniq]


def grid_neighbours(combos: list[dict], grid: dict | None = None) -> list[list[int]]:
    """For each combination, the indices of its grid neighbours.

    A neighbour differs in exactly one parameter, by one step along that parameter's ordered
    list of values (the grid spec's order if given, else sorted values). Edge and corner
    combinations simply have fewer neighbours; combinations absent from ``combos`` are skipped.
    """
    axes = list(combos[0]) if combos else []
    order = {a: _axis_order([c[a] for c in combos], (grid or {}).get(a)) for a in axes}
    pos = {a: {v: i for i, v in enumerate(order[a])} for a in axes}
    coord = [tuple(pos[a][json.dumps(c[a])] for a in axes) for c in combos]
    where = {cc: i for i, cc in enumerate(coord)}
    out = []
    for cc in coord:
        nb = []
        for d in range(len(axes)):
            for step in (-1, 1):
                other = cc[:d] + (cc[d] + step,) + cc[d + 1:]
                if other in where:
                    nb.append(where[other])
        out.append(nb)
    return out


def plateau_scores(values: Iterable[float], combos: list[dict], grid: dict | None = None,
                   stat: str = "mean") -> np.ndarray:
    """Score of each combination = mean (or median) of its own value and its neighbours'.

    NaN values are ignored; a combination whose own value is NaN scores NaN.
    """
    v = np.asarray(list(values), dtype=float)
    agg = np.nanmedian if stat == "median" else np.nanmean
    out = np.full(len(v), np.nan)
    for i, nb in enumerate(grid_neighbours(combos, grid)):
        if np.isfinite(v[i]):
            out[i] = agg(v[[i, *nb]])
    return out


def select(train_sharpes: np.ndarray, combos: list[dict], rule: str = "plateau",
           grid: dict | None = None, stat: str = "mean") -> tuple[int, float]:
    """Index of the chosen combination and its score under ``rule`` (``plateau`` or ``best``)."""
    s = np.asarray(train_sharpes, dtype=float)
    if rule == "best":
        score = s
    elif rule == "plateau":
        score = plateau_scores(s, combos, grid, stat)
    else:
        raise ValueError(f"unknown selection rule {rule!r}")
    score = np.where(np.isfinite(score), score, -np.inf)
    i = int(np.argmax(score))  # ties: first combination in grid order
    return i, float(score[i])


def plateau_report(trials: list[dict] | pd.DataFrame, metric: str = "sharpe",
                   chosen: dict | None = None, grid: dict | None = None) -> dict:
    """Per-axis summary of ``metric`` and the neighbourhood stability of one combination.

    ``trials`` are rows ``{"params": {...}, metric: value, ...}`` (``run_research`` trials work
    with ``metric="is_sharpe"`` or ``"oos_sharpe"``). ``chosen`` defaults to the best value.

    ``stability`` = mean of the neighbours' metric / the chosen combination's metric (only when
    the latter is positive): about 1 means a plateau, near 0 or negative means a spike.
    """
    rows = trials.to_dict(orient="records") if isinstance(trials, pd.DataFrame) else list(trials)
    combos = [r["params"] for r in rows]
    vals = np.array([np.nan if r.get(metric) is None else float(r[metric]) for r in rows])
    if not rows:
        return {"metric": metric, "n_trials": 0, "axes": {}}
    axes = {}
    for a in combos[0]:
        order = _axis_order([c[a] for c in combos], (grid or {}).get(a))
        col = [json.dumps(c[a]) for c in combos]
        axes[a] = [{"value": json.loads(v),
                    "mean": float(np.nanmean(vals[m])) if np.isfinite(vals[m]).any() else None,
                    "median": float(np.nanmedian(vals[m])) if np.isfinite(vals[m]).any() else None,
                    "n": int(m.sum())}
                   for v in order for m in [np.array([c == v for c in col])] if m.any()]
    if chosen is None:
        i = int(np.nanargmax(np.where(np.isfinite(vals), vals, -np.inf)))
    else:
        key = combo_key(chosen)
        idx = [j for j, c in enumerate(combos) if combo_key(c) == key]
        if not idx:
            raise KeyError(f"chosen combination {chosen} is not in the trials")
        i = idx[0]
    nb = grid_neighbours(combos, grid)[i]
    nv = vals[nb][np.isfinite(vals[nb])] if nb else np.array([])
    own = vals[i]
    nmean = float(nv.mean()) if len(nv) else None
    return json_safe({
        "metric": metric, "n_trials": len(rows), "axes": axes,
        "chosen": combos[i], "chosen_value": own,
        "rank": int((vals > own).sum() + 1) if np.isfinite(own) else None,
        "n_neighbours": len(nv), "neighbour_mean": nmean,
        "neighbour_min": float(nv.min()) if len(nv) else None,
        "plateau_score": plateau_scores(vals, combos, grid)[i],
        "stability": (nmean / own) if nmean is not None and np.isfinite(own) and own > 0
        else None,
    })


# ------------------------------------------------------------------- walk-forward

def make_folds(index: pd.DatetimeIndex, train_years: float = 3.0, test_years: float = 1.0,
               expanding: bool = False, embargo_days: int = 5, min_train_obs: int = 126,
               min_test_obs: int = 21) -> list[dict]:
    """Consecutive, non-overlapping test windows and their training windows (row positions).

    Test windows start ``train_years`` after the first date and step by ``test_years`` in
    calendar time. Training ends ``embargo_days`` trading rows before the test start; it begins
    ``train_years`` before the test start (rolling) or at the first row (expanding). Folds with
    too few training or test rows are skipped (typically a short final test window).
    Positions are half-open: ``[train_lo, train_hi)`` and ``[test_lo, test_hi)``.
    """
    idx = pd.DatetimeIndex(index)
    if len(idx) == 0:
        return []
    train_m, test_m = int(round(12 * train_years)), int(round(12 * test_years))
    if test_m < 1:
        raise ValueError("test_years must be at least one month")
    folds, t = [], idx[0] + pd.DateOffset(months=train_m)
    while t <= idx[-1]:
        t_next = t + pd.DateOffset(months=test_m)
        lo, hi = idx.searchsorted(t), idx.searchsorted(t_next)
        tr_hi = lo - int(embargo_days)
        tr_lo = 0 if expanding else idx.searchsorted(t - pd.DateOffset(months=train_m))
        if hi - lo >= min_test_obs and tr_hi - tr_lo >= min_train_obs:
            folds.append({"train_lo": int(tr_lo), "train_hi": int(tr_hi),
                          "test_lo": int(lo), "test_hi": int(hi)})
        t = t_next
    return folds


@dataclass
class WalkForward:
    returns: pd.Series          # stitched out-of-sample daily returns (switch costs included)
    folds: pd.DataFrame         # one row per fold
    summary: dict

    def to_dict(self) -> dict:
        return json_safe({"summary": self.summary, "folds": self.folds})


def walk_forward(returns: pd.DataFrame, combos: list[dict] | None = None, *,
                 grid: dict | None = None, train_years: float = 3.0, test_years: float = 1.0,
                 expanding: bool = False, embargo_days: int = 5, selection: str = "plateau",
                 plateau_stat: str = "mean", switch_cost_bps: float = 10.0,
                 min_train_obs: int = 126, min_test_obs: int = 21,
                 periods_per_year: int = TRADING_DAYS,
                 gross: pd.DataFrame | None = None) -> WalkForward:
    """Walk-forward out-of-sample evaluation over a return matrix.

    ``returns``: daily net returns, one column per combination (columns = :func:`combo_key` of
    ``combos``). If ``combos`` is omitted the columns are parsed as JSON; with
    ``selection="plateau"`` the grid structure comes from those dicts (or ``grid``).

    Fold-boundary costs: each combination's returns already include its own trading costs, but
    stitching two combinations assumes the book jumps from one set of positions to the other for
    free. When the chosen combination changes, ``switch_cost_bps`` is subtracted from the first
    test-day return: a flat approximation of liquidating one book and building the other (the
    default 10 bps = 5 bps each way on gross exposure 1; raise it for books with gross > 1).
    Entering the first fold is not charged, as for a strategy started from scratch.

    ``gross`` (optional, same columns as ``returns``): each combination's daily gross exposure.
    When given, the switch cost scales with the books actually exchanged:
    ``switch_cost_bps / 2`` per unit of (outgoing gross on the last training-side day + incoming
    gross on the first test day), an upper bound on the turnover of the switch. Without it the
    flat charge assumes gross 1, which overstates the cost for books far below 1 (it can then
    dominate a low-exposure strategy's out-of-sample result) and understates it above 1.
    """
    if combos is None:
        combos = [json.loads(c) for c in returns.columns]
    keys = [combo_key(c) for c in combos]
    if selection == "plateau" and len(combos) and not isinstance(combos[0], dict):
        raise ValueError("plateau selection needs dict combinations")
    m = returns.reindex(columns=keys).sort_index().fillna(0.0)
    x, idx = m.to_numpy(dtype=float), m.index
    g = (gross.reindex(index=idx, columns=keys).fillna(0.0).to_numpy(dtype=float)
         if gross is not None else None)
    folds = make_folds(idx, train_years, test_years, expanding, embargo_days,
                       min_train_obs, min_test_obs)
    pieces, rows, prev = [], [], None
    for k, f in enumerate(folds):
        tr = _col_sharpes(x[f["train_lo"]:f["train_hi"]], periods_per_year)
        i, score = select(tr, combos, selection, grid, plateau_stat)
        te = m.iloc[f["test_lo"]:f["test_hi"], i].copy()
        switched = prev is not None and i != prev
        if switched and switch_cost_bps:
            if g is None:
                te.iloc[0] -= switch_cost_bps / 1e4
            else:
                lo = f["test_lo"]
                turn = g[max(lo - 1, 0), prev] + g[lo, i]
                te.iloc[0] -= switch_cost_bps / 2 / 1e4 * turn
        pieces.append(te)
        rows.append({"fold": k + 1,
                     "train_start": idx[f["train_lo"]], "train_end": idx[f["train_hi"] - 1],
                     "test_start": idx[f["test_lo"]], "test_end": idx[f["test_hi"] - 1],
                     "n_train": f["train_hi"] - f["train_lo"],
                     "n_test": f["test_hi"] - f["test_lo"],
                     "params": combos[i], "train_sharpe": float(tr[i]), "train_score": score,
                     "test_sharpe": annual_sharpe(te, periods_per_year), "switched": switched})
        prev = i
    oos = pd.concat(pieces).rename("oos") if pieces else pd.Series(dtype=float, name="oos")
    table = pd.DataFrame(rows)
    st = _stats(oos)
    summary = {
        **{f"oos_{k}": v for k, v in st.items()},
        "n_folds": len(rows),
        "share_positive_folds": float((table["test_sharpe"] > 0).mean()) if rows else None,
        "mean_train_sharpe": float(table["train_sharpe"].mean()) if rows else None,
        "mean_test_sharpe": float(table["test_sharpe"].mean()) if rows else None,
        "n_switches": int(table["switched"].sum()) if rows else 0,
        "n_distinct_params": len({combo_key(p) for p in table["params"]}) if rows else 0,
        "settings": {"train_years": train_years, "test_years": test_years,
                     "expanding": expanding, "embargo_days": embargo_days,
                     "selection": selection, "plateau_stat": plateau_stat,
                     "switch_cost_bps": switch_cost_bps,
                     "switch_cost_scaled_by_gross": gross is not None},
    }
    return WalkForward(returns=oos, folds=table, summary=json_safe(summary))


# --------------------------------------------------------------------- bootstrap

def _flat_top(t: np.ndarray) -> np.ndarray:
    a = np.abs(t)
    return np.where(a <= 0.5, 1.0, np.where(a <= 1.0, 2.0 * (1.0 - a), 0.0))


def politis_white_block(x: np.ndarray | pd.Series) -> float:
    """Optimal mean block length of the stationary bootstrap (Politis & White 2004, with the
    Patton, Politis & White 2009 correction), from the flat-top lag-window estimate."""
    x = np.asarray(pd.Series(x).dropna(), dtype=float)
    n = len(x)
    if n < 10:
        return 1.0
    e = x - x.mean()
    kn = max(5, int(np.log10(n)))
    m_max = int(np.ceil(np.sqrt(n))) + kn
    b_max = np.ceil(min(3 * np.sqrt(n), n / 3))
    acv = np.array([e[k:] @ e[:n - k] / n for k in range(m_max + 1)])
    if acv[0] <= 0:
        return 1.0
    rho = np.abs(acv[1:] / acv[0])
    cv = 2 * np.sqrt(np.log10(n) / n)
    mhat = None
    for m in range(len(rho) - kn + 1):  # first lag m after which kn lags are insignificant
        if np.all(rho[m:m + kn] < cv):
            mhat = m
            break
    if mhat is None:
        sig = np.nonzero(rho >= cv)[0]
        mhat = int(sig[-1]) + 1 if len(sig) else 1
    big_m = min(2 * max(mhat, 1), m_max)
    k = np.arange(-big_m, big_m + 1)
    w = _flat_top(k / big_m)
    g = acv[np.abs(k)]
    G = float(np.sum(w * np.abs(k) * g))
    g0 = float(np.sum(w * g))
    if g0 <= 0:
        return 1.0
    b = (2 * G ** 2 / (2 * g0 ** 2)) ** (1 / 3) * n ** (1 / 3)
    return float(np.clip(b, 1.0, b_max))


def auto_block_length(returns: pd.Series | np.ndarray) -> float:
    """Default mean block length for the Sharpe bootstrap: the larger of the Politis-White
    estimates on the returns (drives the mean) and on the squared demeaned returns (volatility
    clustering, drives the standard deviation)."""
    x = np.asarray(pd.Series(returns).dropna(), dtype=float)
    return max(politis_white_block(x), politis_white_block((x - x.mean()) ** 2))


def stationary_bootstrap_indices(n: int, n_boot: int, mean_block: float,
                                 rng: np.random.Generator) -> np.ndarray:
    """``(n_boot, n)`` resample indices: blocks start at uniform positions, have geometric
    lengths with mean ``mean_block`` and wrap around the end of the sample."""
    p = 1.0 / max(1.0, float(mean_block))
    start = rng.integers(0, n, size=(n_boot, n))
    new = rng.random((n_boot, n)) < p
    new[:, 0] = True
    ar = np.arange(n)
    last = np.maximum.accumulate(np.where(new, ar, 0), axis=1)
    return (np.take_along_axis(start, last, axis=1) + (ar - last)) % n


def sharpe_ci(returns: pd.Series | np.ndarray, *, n_boot: int = 2000,
              block_length: float | str | None = "auto", ci: float = 0.95, seed: int = 0,
              periods_per_year: int = TRADING_DAYS, chunk: int = 250) -> dict:
    """Stationary block bootstrap confidence interval for the annualised Sharpe ratio.

    Percentile interval over ``n_boot`` resamples. ``block_length`` is the mean block length in
    trading days (1 = i.i.d. bootstrap); ``"auto"``/None uses :func:`auto_block_length`.
    Returns the point estimate, CI bounds, the bootstrap standard error and the bootstrap
    probability that the Sharpe is <= 0. A site build remembers results (``stats_cache``).
    """
    x = np.asarray(pd.Series(returns).dropna(), dtype=float)
    return stats_cache.remembered(
        x, (n_boot, block_length, ci, seed, periods_per_year, chunk),
        lambda: _sharpe_ci(x, n_boot, block_length, ci, seed, periods_per_year, chunk))


def _sharpe_ci(x: np.ndarray, n_boot: int, block_length: float | str | None, ci: float,
               seed: int, periods_per_year: int, chunk: int) -> dict:
    n = len(x)
    auto = block_length in (None, "auto")
    out = {"sharpe": annual_sharpe(x, periods_per_year), "lo": None, "hi": None, "ci": ci,
           "se": None, "p_le_zero": None, "n_obs": n, "n_boot": n_boot, "block_length": None,
           "block_rule": "politis_white_max(r, r^2)" if auto else "fixed"}
    if n < 10 or x.std() == 0:
        return json_safe(out)
    b = auto_block_length(x) if auto else float(block_length)
    rng = np.random.default_rng(seed)
    sr = np.empty(n_boot)
    for s in range(0, n_boot, chunk):
        c = min(chunk, n_boot - s)
        xb = x[stationary_bootstrap_indices(n, c, b, rng)]
        sd = xb.std(axis=1, ddof=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            sr[s:s + c] = np.where(sd > 0, xb.mean(axis=1) / sd, 0.0) * np.sqrt(periods_per_year)
    a = (1 - ci) / 2
    out.update(lo=float(np.quantile(sr, a)), hi=float(np.quantile(sr, 1 - a)),
               se=float(sr.std(ddof=1)), p_le_zero=float((sr <= 0).mean()), block_length=b)
    return json_safe(out)


# ------------------------------------------------------- probabilistic / deflated Sharpe

def expected_max_sharpe(sr_var: float, n_trials: int) -> float:
    """Expected maximum of N Sharpe estimates under the null of zero skill (per period).

    Bailey & López de Prado (2014), eq. for SR0:
    sqrt(V) * ((1 - g) * Z^-1(1 - 1/N) + g * Z^-1(1 - 1/(N e))), g = Euler-Mascheroni.
    """
    if n_trials < 2 or sr_var <= 0:
        return 0.0
    return float(np.sqrt(sr_var) * ((1 - EULER) * norm.ppf(1 - 1 / n_trials)
                                    + EULER * norm.ppf(1 - 1 / (n_trials * np.e))))


def psr_from_stats(sr: float, n_obs: int, skewness: float, kurt: float,
                   sr_benchmark: float = 0.0) -> float:
    """Probabilistic Sharpe ratio from per-period statistics (``kurt`` is raw, normal = 3).

    PSR = Z[(SR - SR*) sqrt(T - 1) / sqrt(1 - g3 SR + (g4 - 1) / 4 SR^2)].
    """
    denom = np.sqrt(max(1e-12, 1 - skewness * sr + (kurt - 1) / 4 * sr ** 2))
    return float(norm.cdf((sr - sr_benchmark) * np.sqrt(n_obs - 1) / denom))


def probabilistic_sharpe(returns: pd.Series, sr_benchmark: float = 0.0,
                         periods_per_year: int = TRADING_DAYS) -> float | None:
    """P(true Sharpe > ``sr_benchmark``); the benchmark is annualised, the formula per period."""
    r = pd.Series(returns).dropna()
    if len(r) < 30 or r.std() == 0:
        return None
    return psr_from_stats(r.mean() / r.std(), len(r), skew(r), kurtosis(r, fisher=False),
                          sr_benchmark / np.sqrt(periods_per_year))


def deflated_sharpe(returns: pd.Series, trial_sharpes: list[float] | None = None, *,
                    n_trials: int | None = None, trial_sharpe_var: float | None = None,
                    periods_per_year: int = TRADING_DAYS) -> float | None:
    """Deflated Sharpe ratio: PSR against the expected best Sharpe of N skill-less trials.

    ``trial_sharpes`` are the annualised Sharpes of all trials (the selected one included);
    they give the variance across trials and, unless ``n_trials`` is set, N. ``n_trials``
    overrides N (e.g. to count earlier research sessions too); ``trial_sharpe_var`` overrides
    the variance (annualised units). Everything is converted to per-period Sharpe inside the
    formula, as in the paper. Variance across trials uses ddof=0 (as before the move here).

    Returns None (and logs why) when more than one trial is counted but nothing says how much the
    trials' Sharpes spread: with a variance of zero the formula would deflate nothing and return
    the plain probability that the Sharpe is above zero, under a name that promises more.
    """
    r = pd.Series(returns).dropna()
    if len(r) < 30 or r.std() == 0:
        return None
    srs = np.array([s for s in (trial_sharpes or []) if s is not None and np.isfinite(s)],
                   dtype=float) / np.sqrt(periods_per_year)
    n = int(n_trials) if n_trials is not None else len(srs)
    if trial_sharpe_var is not None:
        var = float(trial_sharpe_var) / periods_per_year
    else:
        var = float(srs.var()) if len(srs) > 1 else 0.0
    if n > 1 and not var > 0:
        log.warning("deflated Sharpe not computed: %d trials counted, but no spread of their "
                    "Sharpes (pass trial_sharpes or trial_sharpe_var)", n)
        return None
    sr0 = expected_max_sharpe(var, n)
    return psr_from_stats(r.mean() / r.std(), len(r), skew(r), kurtosis(r, fisher=False), sr0)


# ------------------------------------------------------------------------ validate

def validate(returns: pd.DataFrame | Callable[[dict], pd.Series], combos: list[dict] | None = None,
             *, grid: dict | None = None, chosen: dict | None = None,
             base_params: dict | None = None, n_trials: int | None = None,
             settings: dict | None = None, periods_per_year: int = TRADING_DAYS,
             gross: pd.DataFrame | None = None, **overrides) -> dict:
    """One compact, JSON-safe validation record for a strategy.

    ``returns`` is a return matrix (columns = :func:`combo_key`) or a callable
    ``params -> daily net returns`` (then ``grid`` is required, see :func:`returns_matrix`).
    ``chosen`` is the parameter set under review (e.g. the live config); default: the
    combination the selection rule picks on the full sample. ``n_trials`` is the number of
    trials for the deflated Sharpe (default: the grid size; pass more if earlier grids were
    tried too). Settings come from :func:`load_settings` unless given; keyword ``overrides``
    replace single settings. ``gross``: daily gross exposure per combination, scales the
    walk-forward switch cost (see :func:`walk_forward`).
    """
    cfg = {**(settings if settings is not None else load_settings()), **overrides}
    if callable(returns):
        if grid is None:
            raise ValueError("a callable needs a grid")
        returns, combos = returns_matrix(returns, grid, base_params)
    if combos is None:
        combos = [json.loads(c) for c in returns.columns]
    keys = [combo_key(c) for c in combos]
    m = returns.reindex(columns=keys).sort_index().fillna(0.0)
    full = _col_sharpes(m.to_numpy(dtype=float), periods_per_year)
    if chosen is None:
        i, _ = select(full, combos, cfg["selection"], grid, cfg["plateau_stat"])
        chosen_by = f"{cfg['selection']} (full sample)"
    else:
        sub = {k: chosen[k] for k in combos[0]} if combos else chosen
        i = keys.index(combo_key(sub))
        chosen_by = "given"
    chosen = combos[i]

    wf = walk_forward(m, combos, grid=grid, train_years=cfg["train_years"],
                      test_years=cfg["test_years"], expanding=cfg["expanding"],
                      embargo_days=cfg["embargo_days"], selection=cfg["selection"],
                      plateau_stat=cfg["plateau_stat"], switch_cost_bps=cfg["switch_cost_bps"],
                      min_train_obs=cfg["min_train_obs"], min_test_obs=cfg["min_test_obs"],
                      periods_per_year=periods_per_year, gross=gross)
    boot = sharpe_ci(wf.returns, n_boot=int(cfg["bootstrap_resamples"]),
                     block_length=cfg["block_length"], ci=float(cfg["ci"]),
                     seed=int(cfg["seed"]), periods_per_year=periods_per_year)
    trials = [{"params": c, "sharpe": s} for c, s in zip(combos, full, strict=True)]
    plateau = plateau_report(trials, "sharpe", chosen, grid)
    s = wf.summary
    return json_safe({
        "n_trials": n_trials if n_trials is not None else len(combos),
        "chosen": chosen, "chosen_by": chosen_by,
        "full_sample": _stats(m.iloc[:, i]),
        "deflated_sharpe": deflated_sharpe(m.iloc[:, i], list(full), n_trials=n_trials,
                                           periods_per_year=periods_per_year),
        "walk_forward": {k: s[k] for k in ("oos_sharpe", "oos_cagr", "oos_max_dd", "oos_n_obs",
                                           "oos_start", "oos_end", "n_folds",
                                           "share_positive_folds", "mean_train_sharpe",
                                           "mean_test_sharpe", "n_switches",
                                           "n_distinct_params")},
        "oos_bootstrap": boot,
        "oos_psr": probabilistic_sharpe(wf.returns, 0.0, periods_per_year),
        "folds": wf.folds[["fold", "test_start", "test_end", "params", "train_sharpe",
                           "test_sharpe"]] if len(wf.folds) else [],
        "plateau": plateau,
        "settings": {**{k: cfg[k] for k in DEFAULTS},
                     "switch_cost_scaled_by_gross": gross is not None},
    })
