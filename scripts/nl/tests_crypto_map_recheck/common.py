"""Shared pieces of the check: rows, readings, averages by unit, three chance figures. Own code."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

WORK = Path(os.environ["RECHECK_WORK"])
START = {"spot": pd.Timestamp("2017-08-01"), "um": pd.Timestamp("2020-01-01")}
UNIT_BLOCK = {"week": 4, "month": 3}


class Rows:
    """The signal rows of one market: every 4 hours, every hour, or every midnight."""

    def __init__(self, market: str, step: int, first: str):
        self.m, self.step = market, step
        self.d = np.load(WORK / f"{market}_days.npz")
        n = len(self.d["use"]) * 24
        t = np.arange(step - 1, n, step)
        time = START[market] + pd.to_timedelta(t + 1, "h")
        keep = (time >= pd.Timestamp(first)) & (time < pd.Timestamp("2025-01-01"))
        keep &= ~self.d["outage"][t]
        self.t, self.time = t[keep], time[keep]
        self.day = (self.t + 1) // 24 - 1
        self.use, self.cls = self.d["use"][self.day], self.d["cls"][self.day]
        self.beta, self.sigma = self.d["beta"][self.day], self.d["sigma"][self.day]
        self.btc = int(self.d["btc"])

    def hourly(self, name: str) -> np.ndarray:
        path = WORK / f"{self.m}_{name}.npy"
        if name[0] == "p" and self.m == "spot" and not path.exists():
            path = WORK / f"{self.m}_f{name[1:]}.npy"             # spot pays no funding
        return np.array(np.load(path, mmap_mode="r")[:, self.t]).T

    def units(self, kind: str) -> np.ndarray:
        if kind == "month":
            u = self.time.year * 12 + self.time.month
        else:
            u = (self.time.normalize() - pd.Timestamp("1970-01-05")).days // 7
        return np.asarray(u) - int(np.min(u))

    def small_years(self) -> np.ndarray:
        count = pd.Series((self.use & (self.cls == 2)).sum(axis=1), index=self.time.year)
        return (count.groupby(level=0).transform("mean") >= 10).to_numpy()


def mean(x: np.ndarray, k: np.ndarray) -> np.ndarray:
    k = k & np.isfinite(x)
    n = k.sum(axis=1)
    return np.where(n > 0, np.where(k, x, 0).sum(axis=1) / np.maximum(n, 1), np.nan)


def tile(x: np.ndarray, use: np.ndarray, n: int) -> np.ndarray:
    """0 .. n-1 from the lowest to the highest value of the row's used coins, -1 else."""
    v = pd.DataFrame(np.where(use, x, np.nan))
    r = v.rank(axis=1, method="first").to_numpy()
    k = np.isfinite(r).sum(axis=1)[:, None]
    return np.where(
        np.isfinite(r), np.floor((np.nan_to_num(r, nan=1) - 1) * n / np.maximum(k, 1)), -1
    ).astype(np.int8)


def others(f: np.ndarray, use: np.ndarray, group: np.ndarray, n: int, own: bool) -> np.ndarray:
    """Mean f of the row's used coins of the same group; ``own``: the coin itself included."""
    ok, out = use & np.isfinite(f), np.full(f.shape, np.nan)
    v = np.where(ok, f, 0.0)
    for g in range(n):
        k = ok & (group == g)
        s, c = (v * k).sum(axis=1, keepdims=True), k.sum(axis=1, keepdims=True)
        with np.errstate(all="ignore"):
            m = np.broadcast_to(s / c, f.shape) if own else (s - v * k) / (c - k)
        out = np.where(group == g, m, out)
    return out


def readings(r: Rows, f: np.ndarray, use: np.ndarray, past: np.ndarray | None) -> dict:
    out = {"raw": f, "e1": f - others(f, use, r.cls, 3, False)}
    out["eb"] = f - r.beta * mean(f, use)[:, None]
    if past is not None:
        out["e2"] = out["eb"] - others(out["eb"], use, tile(past, use, 5), 5, True)
    out["vol"] = f - others(f, use, tile(r.sigma, use, 5), 5, False)
    return out


def by_unit(unit: np.ndarray, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(mean, weight) per unit; the weight is the number of values, at most ten."""
    ok, size = np.isfinite(x), int(unit.max()) + 1
    n = np.bincount(unit[ok], minlength=size)
    s = np.bincount(unit[ok], weights=x[ok], minlength=size)
    return s / np.maximum(n, 1), np.minimum(n, 10).astype(float)


def average(unit: np.ndarray, x: np.ndarray, keep=None) -> float:
    if not len(x):
        return np.nan
    if keep is not None:
        x = np.where(keep, x, np.nan)
    m, w = by_unit(unit, x)
    return float((m * w).sum() / w.sum()) if w.sum() else np.nan


def bootstrap_p(parts: list, block: int, draws: int = 10000, seed: int = 7) -> tuple[float, float]:
    """(two-sided p, standard error) from circular blocks of units. ``parts``: one (mean, weight)
    or two whose difference counts."""
    size = len(parts[0][0])
    rng = np.random.default_rng(seed)
    first = rng.integers(0, size, (draws, -(-size // block)))
    at = ((first[:, :, None] + np.arange(block)) % size).reshape(draws, -1)[:, :size]
    est = 0.0
    for sign, (m, w) in zip((1, -1), parts, strict=False):
        with np.errstate(all="ignore"):
            est = est + sign * (m * w)[at].sum(axis=1) / w[at].sum(axis=1)
    est = est[np.isfinite(est)]
    p = min((1 + (est <= 0).sum()), (1 + (est >= 0).sum())) / (1 + len(est))
    return min(1.0, 2 * p), float(est.std())


def deals_p(unit, top, bottom, e, use, cls, runs: int = 2000, seed: int = 3) -> tuple[float, float]:
    """Picks dealt again among the coins of the same class at the same moment. Returns (share of
    deals at least as far out, twice; the same with a normal tail)."""
    rng = np.random.default_rng(seed)
    ok = use & np.isfinite(e)
    a, b = top & ok, bottom & ok
    na, nb = a.sum(axis=1), b.sum(axis=1)
    rows = np.flatnonzero((na > 0) & (nb > 0))
    m = np.where(ok, e, 0)
    x = (m * a).sum(axis=1)[rows] / na[rows] - (m * b).sum(axis=1)[rows] / nb[rows]
    n = np.bincount(unit[rows])
    w = np.minimum(n, 10)
    share = np.where(n > 0, w / np.maximum(n, 1), 0) / w.sum()
    est, dealt = float((x * share[unit[rows]]).sum()), np.zeros(runs)
    for i, t in enumerate(rows):
        for g in range(3):
            k = np.flatnonzero(ok[t] & (cls[t] == g))
            ka, kb = int(a[t, k].sum()), int(b[t, k].sum())
            if not ka + kb:
                continue
            v = e[t, k]
            pick = np.argpartition(
                rng.random((runs, len(k)), dtype=np.float32),
                np.unique(np.clip([ka - 1, ka + kb - 1], 0, len(k) - 1)),
                axis=1,
            )
            got = v[pick[:, :ka]].sum(axis=1) / na[t] - v[pick[:, ka : ka + kb]].sum(axis=1) / nb[t]
            dealt += got * share[unit[t]]
        del i
    from scipy.stats import norm

    lo, hi = (1 + (dealt <= est).sum()) / (1 + runs), (1 + (dealt >= est).sum()) / (1 + runs)
    return min(1.0, 2 * min(lo, hi)), float(2 * norm.sf(abs(est - dealt.mean()) / dealt.std()))
