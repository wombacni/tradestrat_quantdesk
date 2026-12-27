"""Recheck of crypto_models: stored forecasts, readings, books and chance figures. Own code.

Forecasts come from the shelf of finished fits, file by file. The shelf holds one number for each
row the run had; which coin and moment that is stands in the run's ``forecasts.npz``. Rows count
here if own eligibility (``prep.py``) has them too; ``Data.apart`` says how many do not.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

WORK = Path(os.environ["RECHECK_WORK"])
SHELF = Path(os.environ["QUANTDESK_STORE"]).joinpath(
    "nl_results/crypto_models/run/fits/a6a8ae4c58_4284c263")
HOLDS = (4, 24, 168)
MAP = Path(__file__).resolve().parents[1] / "tests_crypto_map_recheck"
MAP_WORK = Path(os.environ.get("RECHECK_MAP", "."))
RUN = SHELF.parents[1] / "forecasts.npz"
FEE = 0.0010
MONTHS = {"monthly": 1, "quarterly": 3, "yearly": 12}
UNIT = {4: "week", 24: "week", 168: "month"}
BLOCK = {"week": 4, "month": 3}


class Data:
    def __init__(self):
        self.d = np.load(WORK / "decisions.npz")
        self.t, self.day = self.d["t"], self.d["day"]
        self.time = pd.DatetimeIndex(self.d["time"])
        self.use, self.cls = self.d["use"], self.d["cls"]
        self.beta, self.vol = self.d["beta"].astype(float), self.d["vol"].astype(float)
        self.names = self.d["names"]
        self.midnight = np.asarray(self.time.hour == 0)
        run = np.load(RUN)
        at = pd.DatetimeIndex(run["times"]).get_indexer(self.time)
        if (at < 0).any() or (np.diff(at) != 1).any():
            raise SystemExit("own decisions are not those of the run")
        column = {n: j for j, n in enumerate(self.names)}
        col = np.array([column[n] for n in run["names"]])
        mine = run["m"] >= at[0]
        self.row, self.col = run["m"][mine] - at[0], col[run["i"][mine]]
        its = np.zeros_like(self.use)
        its[self.row, self.col] = True
        self.apart = {"rows": int(its.sum()), "only_own": int((self.use & ~its).sum()),
                      "only_run": int((its & ~self.use).sum())}
        self.extra = np.argwhere(self.use & ~its)
        self.use = self.use & its
        self._keep: dict = {}

    def __getitem__(self, k):
        if k not in self._keep:
            self._keep[k] = self.d[k].astype(float)
        return self._keep[k]

    def at(self, h: int) -> np.ndarray:
        return np.arange(len(self.t)) if h < 24 else np.flatnonzero(self.midnight)


# -------------------------------------------------------------------------------- forecasts
def shelf() -> dict:
    """(model, seed, first row) -> [(holding time or None, last row, file)]."""
    out: dict = {}
    for p in SHELF.glob("*.pt"):
        a = re.match(r"fit_(M[01])_(\d+)_(\d+)_(\d+)", p.stem)
        b = re.match(r"(fit|update)_(M2|MF)_s(\d+)_(\d+)_(\d+)", p.stem)
        if a:
            out.setdefault((a[1], 0, int(a[3])), []).append((int(a[2]), int(a[4]), p))
        elif b:
            out.setdefault((f"{b[2]} {b[1]}", int(b[3]), int(b[4])), []).append(
                (None, int(b[5]), p))
    return out


def forecasts(x: Data, schedule: str = "monthly", seeds=(1, 2, 3, 4, 5), models=("M0", "M1", "M2")
              ) -> dict:
    """model -> decisions x coins x holding times."""
    import torch

    files, out = shelf(), {}
    key = np.asarray(x.time.year * 12 + x.time.month - 1) // MONTHS[schedule]
    first = np.flatnonzero(np.r_[True, np.diff(key) != 0])
    spans = list(zip(first, [*first[1:], len(key)], strict=True))
    row, col = x.row, x.col
    for m in models:
        own = np.zeros((*x.use.shape, 3))
        many = seeds if m in ("M2", "MF") else (0,)
        for s in many:
            z = np.full((len(row), 3), np.nan)
            for a, b in spans:
                kind = m if m in ("M0", "M1") else (
                    f"{m} update" if schedule == "monthly" and x.time[a].month != 1 else f"{m} fit")
                for hold, last, path in files[kind, s, int(x.t[a])]:
                    got = torch.load(path, weights_only=True)["z"].numpy()
                    mine = np.flatnonzero((row >= a) & (x.t[row] <= last))
                    if len(got) != len(mine):
                        raise SystemExit(f"{path.name}: {len(got)} forecasts, {len(mine)} rows")
                    k = row[mine] < b
                    if hold is None:
                        z[mine[k]] = got[k]
                    else:
                        z[mine[k], HOLDS.index(hold)] = got[k]
            wide = np.full((*x.use.shape, 3), np.nan)
            wide[row, col] = z
            own += wide / len(many)
        out[m] = own
    if all(m in out for m in ("M0", "M1", "M2")):
        out["M3"] = np.stack([np.mean([rank(out[m][:, :, c]) for m in ("M0", "M1", "M2")], axis=0)
                              for c in range(3)], axis=2)
    return out


# --------------------------------------------------------------------------------- readings
def rank(x: np.ndarray) -> np.ndarray:
    """-1 to 1 in each row, equal values alike."""
    f = pd.DataFrame(x)
    n = f.notna().sum(axis=1).to_numpy()[:, None]
    return (2 * (f.rank(axis=1).to_numpy() - 1) / np.maximum(n - 1, 1) - 1)


def order(x: np.ndarray, seed: int = 5) -> np.ndarray:
    """Place from 0 in each row, equal values in a drawn order; NaN stays NaN."""
    noise = np.random.default_rng(seed).random(x.shape)
    r = pd.DataFrame(x).rank(axis=1).to_numpy() + 0.4 * noise
    return pd.DataFrame(r).rank(axis=1).to_numpy() - 1


def fifth(x: np.ndarray, seed: int = 5) -> np.ndarray:
    p = order(x, seed)
    n = np.isfinite(p).sum(axis=1)[:, None]
    return np.where(np.isfinite(p), np.floor(np.nan_to_num(p) * 5 / np.maximum(n, 1)), -1)


def average(e: np.ndarray, k: np.ndarray) -> np.ndarray:
    k = k & np.isfinite(e)
    n = k.sum(axis=1)
    return np.where(n > 0, np.where(k, e, 0).sum(axis=1) / np.maximum(n, 1), np.nan)


def readings(f, use, cls, beta) -> dict:
    """e1: against the other coins of the class. eb: net of beta times the mean of all coins."""
    ok = use & np.isfinite(f)
    v, e1 = np.where(ok, f, 0.0), np.full(f.shape, np.nan)
    for c in range(3):
        k = ok & (cls == c)
        total, n = v[:, :].copy() * k, k.sum(axis=1)[:, None]
        with np.errstate(all="ignore"):
            other = (total.sum(axis=1)[:, None] - total) / (n - k)
        e1 = np.where(use & (cls == c), f - other, e1)
    return {"e1": e1, "eb": f - beta * average(f, use)[:, None]}


def flat(z, vol, beta, use) -> np.ndarray:
    """What the ranks of volatility, its square and beta do not explain of the forecast's rank."""
    y = rank(np.where(use, z, np.nan)) + 1e-6 * np.random.default_rng(3).random(z.shape)
    v, b = (np.nan_to_num(rank(np.where(use, q, np.nan))) for q in (vol, beta))
    out = np.full(z.shape, np.nan)
    for t in range(len(z)):
        k = np.isfinite(y[t])
        if k.sum() < 5:
            continue
        a = np.column_stack([np.ones(k.sum()), v[t, k], v[t, k] ** 2, b[t, k]])
        out[t, k] = y[t, k] - a @ np.linalg.lstsq(a, y[t, k], rcond=None)[0]
    return out


def spread(n: np.ndarray, e: np.ndarray) -> np.ndarray:
    q = fifth(n)
    return average(e, q == 4) - average(e, q == 0)


def hold(z: np.ndarray, use: np.ndarray, slices: int, day: np.ndarray, stay: int = 3) -> np.ndarray:
    q = fifth(np.where(use, z, np.nan))
    out, now = np.zeros(use.shape, bool), np.zeros((slices, use.shape[1]), bool)
    for t in range(len(q)):
        s = day[t] % slices
        now[s] = (q[t] == 4) | (now[s] & (q[t] >= stay))
        out[t] = now[s]
    return out


def costs(held, f, hs, slices: int, day, fee: float = FEE) -> tuple[np.ndarray, np.ndarray]:
    """(paid, traded) at each decision, on what is traded from the drifted weights."""
    w = held / np.maximum(held.sum(axis=1, keepdims=True), 1)
    f, hs, old = np.nan_to_num(f), np.nan_to_num(hs), {}
    paid, traded = np.zeros(len(w)), np.zeros(len(w))
    for t in range(len(w)):
        s = day[t] % slices
        d = np.abs(w[t] - old.get(s, 0.0))
        paid[t], traded[t] = d @ (fee + hs[t]), d.sum()
        old[s] = w[t] * (1 + f[t]) / (1 + w[t] @ f[t])
    return paid, traded


# ------------------------------------------------------------------------------ chance figures
def by_unit(x: np.ndarray, time: pd.DatetimeIndex, kind: str) -> tuple[np.ndarray, np.ndarray]:
    """(mean, weight) of every calendar week or month; a unit counts with at most ten values."""
    u = (time.normalize() - pd.Timestamp("1970-01-05")).days // 7 if kind == "week" else (
        time.year * 12 + time.month)
    g = pd.Series(x).groupby(np.asarray(u))
    return g.mean().to_numpy(), g.count().clip(upper=10).to_numpy().astype(float)


def verdict(x: np.ndarray, time, kind: str, draws: int = 10000, seed: int = 99) -> dict:
    """Mean over units, one-sided p: the larger of a moving-block bootstrap and Newey-West."""
    from scipy.stats import t as student

    m, w = by_unit(x, time, kind)
    keep = w > 0
    m, w = m[keep], w[keep]
    n, b = len(m), BLOCK[kind]
    est = float((m * w).sum() / w.sum())
    rng = np.random.default_rng(seed)
    at = (rng.integers(0, n, (draws, int(np.ceil(n / b))))[:, :, None] + np.arange(b)) % n
    at = at.reshape(draws, -1)
    boot = (m[at] * w[at]).sum(axis=1) / w[at].sum(axis=1)
    d = m - m.mean()
    var = d @ d + 2 * sum((1 - j / (b + 1)) * (d[j:] @ d[:-j]) for j in range(1, b + 1))
    nw = m.mean() / np.sqrt(var) * n if var > 0 else 0.0
    p_boot, p_nw = float((1 + (boot <= 0).sum()) / (1 + draws)), float(
        student.sf(nw, int(np.ceil(n / b)) - 1))
    return {"estimate": est, "p": max(p_boot, p_nw), "p_boot": p_boot, "p_nw": p_nw,
            "low": float(np.quantile(boot, 0.025)), "high": float(np.quantile(boot, 0.975)),
            "sd": float(boot.std())}
