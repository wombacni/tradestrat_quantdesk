# ruff: noqa: E501
"""Parts of the search used by all stages: codes, single features, pairs, models, noise."""

from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd
from dlib import CUTS, HORIZONS, LEVELS, OUT, STARTS, Judge, Panel
from plan import CLIP, RIDGE, TRAIN_EVERY, TREES


def stage(name: str):
    p = Panel(CUTS[name], trades=False, start=STARTS.get(name, "2016-01-05"))
    folder = OUT / f"codes_{name}"
    z = np.load(folder / "_rows.npz")
    assert np.array_equal(z["di"], p.di) and np.array_equal(z["sj"], p.sj) and np.array_equal(z["names"], p.names)
    return p, folder, json.loads((folder / "_book.json").read_text())["features"]


def singles(j: Judge, folder, feats, ys: dict, tag: str = "") -> pd.DataFrame:
    """Every feature, both ends, both horizons, for each set of outcomes in ``ys`` {name: {h: vector or None}}."""
    rows, t0 = [], time.time()
    for i, f in enumerate(feats):
        c = np.load(folder / f"{f['name']}.npy")
        for name, y in ys.items():
            for h in HORIZONS:
                for end, s in j.ends(c, h, y[h]).items():
                    rows.append(dict(set=name, feature=f["name"], family=f["family"], end=end, h=h, mean=s["mean"], t=s["t"], p=s["p"], months=s["months"], names=s["names"], by=s["by"]))
        if i % 60 == 59:
            print(tag, i + 1, f"{time.time() - t0:.0f}s", flush=True)
    return pd.DataFrame(rows)


def turned(c, want):
    x = np.where(c == 255, np.nan, c.astype(np.float32))
    return x if want in ("high", "top") else LEVELS - 1 - x


def pair_code(p: Panel, folder, a, b):
    x = turned(np.load(folder / f"{a[0]}.npy"), a[1]) + turned(np.load(folder / f"{b[0]}.npy"), b[1])
    return p.code(x)


# ------------------------------------------------------------------------------------ noise
def shuffled_a(p: Panel, j: Judge, rng) -> dict:
    """Outcomes moved between the stocks of a day and list."""
    out = {}
    for h in HORIZONS:
        y = j.f[h][1]
        f = np.flatnonzero(j.use[h])
        g = p.g_list[f]
        o1 = np.lexsort((rng.random(len(f)), g))
        z = np.full(len(y), np.nan)
        z[f[np.argsort(g, kind="stable")]] = y[f[o1]]
        out[h] = z
    return out


def shuffled_b(p: Panel, j: Judge, rng) -> dict:
    """Whole histories swapped between stocks of a list for each month (stocks present on all its days)."""
    out = {h: np.full(len(p.di), np.nan) for h in HORIZONS}
    w = p.close.shape[1]
    row = np.full((len(p.days), w), -1, np.int32)
    row[p.di, p.sj] = np.arange(len(p.di))
    m_of = j.month
    for m in range(j.months):
        d = np.flatnonzero((m_of == m) & (np.arange(len(p.days)) >= j.a) & (np.arange(len(p.days)) < j.b))
        for k in range(4):
            s = np.flatnonzero(((p.lists[d] == k) & (row[d] >= 0)).all(0))
            if len(s) < 2:
                continue
            q = rng.permutation(s)
            to, fr = row[np.ix_(d, s)], row[np.ix_(d, q)]
            for h in HORIZONS:
                v = np.where(j.use[h][fr], j.f[h][1][fr], np.nan)
                out[h][to] = v - np.nanmean(v, axis=1, keepdims=True) if np.isfinite(v).any() else np.nan
    return out


# ------------------------------------------------------------------------------------ models
def matrix(folder, feats) -> np.ndarray:
    """Rows x features on disk (row by row), so that a fit reads only the rows it needs."""
    f = folder / "_matrix.npy"
    if not f.exists():
        n = len(np.load(folder / f"{feats[0]['name']}.npy", mmap_mode="r"))
        x = np.lib.format.open_memmap(f, "w+", np.uint8, (n, len(feats)))
        cols = [np.load(folder / f"{q['name']}.npy", mmap_mode="r") for q in feats]
        for a in range(0, n, 100_000):
            x[a: a + 100_000] = np.column_stack([c[a: a + 100_000] for c in cols])
        x.flush()
        del x
    return np.load(f, mmap_mode="r")


def slim(p: Panel, j: Judge | None = None) -> None:
    """Drop the tables a model stage does not need."""
    for k in ("open", "high", "low", "volume", "dollars", "dv", "level", "close", "price", "r", "ret", "split", "bad", "cik", "ind", "sec", "ok", "lists"):
        if hasattr(p, k):
            delattr(p, k)


def model_scores(p: Panel, x: np.ndarray, y: dict, months: list[str], kinds=("ridge", "trees"), horizons=HORIZONS) -> dict:
    """Walk forward: for each month a fit on every fifth session before it whose outcome is known at its start."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    out = {(k, h): np.full(len(p.di), np.nan, np.float32) for k in kinds for h in horizons}
    per = p.days.to_period("M")
    risk = p.risk if hasattr(p, "risk") else p.vol63[p.di, p.sj]
    first = int(p.days.searchsorted(pd.Timestamp("2016-04-04")))
    t0 = time.time()
    for m in months:
        d = np.flatnonzero(per == pd.Period(m))
        now = np.flatnonzero((p.di >= d[0]) & (p.di <= d[-1]))
        for h in horizons:
            tr = np.flatnonzero((p.di >= first) & ((p.di - first) % TRAIN_EVERY == 0) & (p.di + 1 + h < d[0]) & np.isfinite(y[h]))
            z = np.clip(y[h][tr] / (risk[tr] * np.sqrt(h)), -CLIP, CLIP)
            z = z - z.mean()
            if "ridge" in kinds:
                def flat(i):
                    v = x[i]
                    return np.where(v == 255, 0.0, (v.astype(np.float32) + 0.5) / LEVELS - 0.5).astype(np.float32)
                a = flat(tr)
                g = a.T @ a + RIDGE * len(tr) * np.eye(a.shape[1], dtype=np.float32)
                w = np.linalg.solve(g.astype(float), (a.T @ z.astype(np.float32)).astype(float))
                out["ridge", h][now] = flat(now) @ w.astype(np.float32)
                del a
            if "trees" in kinds:
                def holes(i):
                    v = x[i].astype(np.float32)
                    v[v == 255] = np.nan
                    return v
                t = HistGradientBoostingRegressor(**TREES).fit(holes(tr), z)
                out["trees", h][now] = t.predict(holes(now))
        print(m, len(tr), f"{time.time() - t0:.0f}s", flush=True)
    return out


def month_list(a: str, b: str) -> list[str]:
    return [str(x) for x in pd.period_range(a, b, freq="M")]
