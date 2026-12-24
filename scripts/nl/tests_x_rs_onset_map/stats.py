"""Month means, the circular block bootstrap, Benjamini-Hochberg, payoff figures (plan, section 5).

A series with fewer than ``least_months`` months gets no interval and p = 1: it cannot be tested.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from .core import CONFIG

SEED = CONFIG["bootstrap"]["seed"]
DRAWS = CONFIG["bootstrap"]["draws"]
LEAST = CONFIG["bootstrap"]["least_months"]


def block_length(horizon: int) -> int:
    return horizon // 21 + 1


@lru_cache(maxsize=40)
def weights(n: int, block: int, draws: int = DRAWS) -> np.ndarray:
    """draws x n: how often each of n months in time order is drawn (circular blocks)."""
    rng = np.random.default_rng([SEED, n, block])
    block = min(block, n)
    pieces = -(-n // block)
    start = rng.integers(0, n, size=(draws, pieces))
    at = (start[:, :, None] + np.arange(block)[None, None, :]).reshape(draws, -1)[:, :n] % n
    flat = (at + np.arange(draws)[:, None] * n).ravel()
    return np.bincount(flat, minlength=draws * n).reshape(draws, n).astype(np.float32)


def month_means(values: np.ndarray, month: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(months with a value, their means), in time order; NaN values are left out."""
    ok = np.isfinite(values)
    values, month = values[ok], month[ok]
    if not len(values):
        return np.array([], dtype=int), np.array([])
    low = month.min()
    n = np.bincount(month - low)
    total = np.bincount(month - low, weights=values)
    at = np.flatnonzero(n)
    return at + low, total[at] / n[at]


def estimate(series: np.ndarray, block: int, draws: int = DRAWS) -> dict:
    """Mean of a monthly series with interval, two-sided p and the one-sided p of its sign."""
    n = len(series)
    if n == 0:
        return {"mean": np.nan, "low": np.nan, "high": np.nan, "p": 1.0, "p_one": 1.0, "months": 0}
    mean = float(series.mean())
    if n < LEAST:
        return {"mean": mean, "low": np.nan, "high": np.nan, "p": 1.0, "p_one": 1.0, "months": n}
    boot = weights(n, block, draws) @ series.astype(np.float32) / n
    away = boot - mean
    side = away if mean >= 0 else -away
    low, high = np.quantile(boot, [0.025, 0.975])
    tiny = 1e-7
    return {"mean": mean, "low": float(low), "high": float(high), "months": n,
            "p": float((1 + (np.abs(away) >= abs(mean) - tiny).sum()) / (draws + 1)),
            "p_one": float((1 + (side >= abs(mean) - tiny).sum()) / (draws + 1))}


def benjamini_hochberg(p: np.ndarray, level: float) -> np.ndarray:
    p = np.asarray(p, dtype=float)
    if not len(p):
        return np.zeros(0, dtype=bool)
    order = np.argsort(p)
    good = p[order] <= level * np.arange(1, len(p) + 1) / len(p)
    out = np.zeros(len(p), dtype=bool)
    if good.any():
        out[order[:np.flatnonzero(good).max() + 1]] = True
    return out


def verdicts(p_search, sign_search, p_one_held, sign_held, family) -> tuple[np.ndarray, np.ndarray]:
    """(verdict, passes in the search half) per test."""
    p_search, family = np.asarray(p_search), np.asarray(family)
    passed = np.zeros(len(p_search), dtype=bool)
    for one in np.unique(family):
        at = family == one
        passed[at] = benjamini_hochberg(p_search[at], CONFIG["false_discovery"])
    same = (np.asarray(sign_search) == np.asarray(sign_held)) & (np.asarray(sign_search) != 0)
    held = np.asarray(p_one_held) <= CONFIG["held_p"]
    out = np.where(passed & same & held, "holds", np.where(passed & same, "hint", "noise"))
    return out, passed


# ------------------------------------------------------------------------------------- payoff
PAYOFF = ("hit_rate", "mean", "median", "mean_win", "mean_loss", "skew", "best_10_share",
          "mean_without_best_1", "mean_without_best_5")


def payoff_draws(values: np.ndarray, column: np.ndarray, w: np.ndarray) -> np.ndarray:
    """The payoff figures for every row of ``w`` (rows x columns: weight of each month, or any
    group, in ``column``)."""
    order = np.argsort(-values, kind="stable")
    v, col = values[order].astype(float), column[order]
    k = w.shape[1]

    def grouped(x):
        return w @ np.bincount(col, weights=x, minlength=k)

    n = grouped(np.ones(len(v)))
    total = grouped(v)
    win, lose = v > 0, v < 0
    n_win, n_lose = grouped(win.astype(float)), grouped(lose.astype(float))
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = total / n
        second = grouped(v * v) / n
        third = grouped(v ** 3) / n
        sd = np.sqrt(np.maximum(second - mean ** 2, 0))
        skew = (third - 3 * mean * second + 2 * mean ** 3) / sd ** 3
        out = [n_win / n, mean, None, grouped(np.where(win, v, 0)) / n_win,
               grouped(np.where(lose, v, 0)) / n_lose, skew]
        size = max(1, int(4e6 // max(len(v), 1)))
        tops = {q: np.empty(len(w)) for q in (0.10, 0.01, 0.05)}
        taken = {q: np.empty(len(w)) for q in tops}
        median = np.empty(len(w))
        for lo in range(0, len(w), size):
            part = slice(lo, lo + size)
            each = w[part][:, col].astype(np.float32)
            count = np.cumsum(each, axis=1, dtype=float)
            money = np.cumsum(each * v.astype(np.float32), axis=1, dtype=float)
            rows = np.arange(len(count))
            for q in tops:
                want = np.ceil(q * n[part] - 1e-9)
                at = np.minimum((count < want[:, None] - 1e-9).sum(axis=1), len(v) - 1)
                tops[q][part] = money[rows, at] - (count[rows, at] - want) * v[at]
                taken[q][part] = want
            half = n[part] / 2
            a = np.minimum((count < half[:, None] - 1e-9).sum(axis=1), len(v) - 1)
            b = np.minimum((count <= half[:, None] + 1e-9).sum(axis=1), len(v) - 1)
            median[part] = (v[a] + v[b]) / 2
        out[2] = median
        out.append(np.where(total > 0, tops[0.10] / total, np.nan))
        out += [(total - tops[q]) / (n - taken[q]) for q in (0.01, 0.05)]
    return np.column_stack(out)


def payoff(values: np.ndarray, month: np.ndarray, block: int, draws: int = DRAWS) -> dict:
    ok = np.isfinite(values)
    values, month = values[ok], month[ok]
    if len(values) < 2:
        return {}
    present, column = np.unique(month, return_inverse=True)
    point = payoff_draws(values, column, np.ones((1, len(present))))[0]
    out = {name: float(x) for name, x in zip(PAYOFF, point, strict=True)}
    if len(present) >= LEAST:
        boot = payoff_draws(values, column, weights(len(present), block, draws))
        for j, name in enumerate(PAYOFF):
            col = boot[:, j][np.isfinite(boot[:, j])]
            if len(col):
                out[f"{name}_low"], out[f"{name}_high"] = map(float,
                                                              np.quantile(col, [0.025, 0.975]))
    return {**out, "events": len(values), "months": len(present)}
