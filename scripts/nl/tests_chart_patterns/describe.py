"""Descriptions without verdicts: which past charts a model ranks highest, how often the
hand-written patterns are among them, and which shapes the engine tells apart."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import torch

from . import evaluate as pe
from . import targets as tg
from .models import Reader
from .patterns import windows
from .pictures import filled, write_png
from .settings import CONFIG
from .study import SHAPES_AND_LEVELS, Study
from .walk import World, test_rows

C, SEEN, X = CONFIG["cluster"], CONFIG["seen"], CONFIG["explain"]
DAYS = CONFIG["sequence"]["days"]


def shape_of(s: Study, t: np.ndarray, i: np.ndarray) -> dict:
    """Mean window of the samples: closes against the close of t in median daily ranges, high-low
    range against the median one, volume against the mean of the window, by session."""
    full = filled(s.bars.close)
    with np.errstate(invalid="ignore", divide="ignore"):
        path = np.log(windows(full, t, i, DAYS, 0) / s.bars.close[t, i][:, None])
        path /= s.span[t, i][:, None]
        spread = np.log(windows(s.bars.high, t, i, DAYS, 0) / windows(s.bars.low, t, i, DAYS, 0))
        spread /= s.span[t, i][:, None]
        volume = windows(s.bars.volume, t, i, DAYS, 0)
        volume = volume / volume.mean(axis=1, keepdims=True)
    return {"n": len(t), "close": np.nanmean(path, 0).tolist(),
            "range": np.nanmean(spread, 0).tolist(), "volume": np.nanmean(volume, 0).tolist()}


def recent(s: Study, name: str, back: int = 5) -> np.ndarray:
    """The rule gave a signal on one of the last ``back`` sessions, t included."""
    hit = pd.DataFrame(s.hits[name].astype(float))
    return hit.rolling(back, min_periods=1).max().to_numpy() > 0


def highest_ranked(s: Study, w: World, name: str, z: np.ndarray, folder: Path) -> dict:
    """The windows of the test sessions that the model puts into its top 1%, against all windows
    and against its lowest 1%. Averages only, never one stock's bars."""
    rows, use = test_rows(w.days), w.use & np.isfinite(z)
    out = {"model": name}
    groups = {"top": pe.top_mask(z, rows, use, SEEN["top"]),
              "bottom": pe.top_mask(z, rows, use, SEEN["top"], sign=-1)}
    every = np.zeros(use.shape, dtype=bool)
    every[rows] = use[rows]
    groups["all"] = every
    for g, m in groups.items():
        t, i = np.nonzero(m)
        if len(t) < SEEN["groups"]:
            continue
        if len(t) > 20_000:
            k = np.random.default_rng(CONFIG["seed"]).choice(len(t), 20_000, replace=False)
            t, i = t[k], i[k]
        out[g] = shape_of(s, t, i)
        out[g]["patterns"] = {k: float(recent(s, k)[t, i].mean()) for k in SHAPES_AND_LEVELS}
        out[g]["in_range"] = float((s.range.length[t, i] > 0).mean())
        if g != "all":
            spec, mean = CONFIG["picture"]["large"], 0
            for a in range(0, len(t), 512):
                tt, ii = (torch.as_tensor(v[a: a + 512], device=w.tape.where) for v in (t, i))
                mean = mean + w.tape.picture(tt, ii, spec).sum(0)[0].cpu().numpy()
            write_png(folder / f"seen_{name}_{g}.png", mean / len(t))
    return out


# --------------------------------------------------------------------- what the engine tells apart
def embed(reader: Reader, net, w: World, t: np.ndarray, i: np.ndarray) -> np.ndarray:
    net.eval()
    out = []
    with torch.no_grad():
        for a in range(0, len(t), 2048):
            tt, ii = (torch.as_tensor(v[a: a + 2048], device=w.tape.where) for v in (t, i))
            out.append(net.embed(*reader.inputs(w.tape, tt, ii)).float().cpu().numpy())
    x = np.concatenate(out)
    return (x - x.mean(0)) / np.maximum(x.std(0), 1e-6)


def clusters(s: Study, w: World, x: np.ndarray, t: np.ndarray, i: np.ndarray, draws: int) -> dict:
    """k-means on the embedding of the test windows. For each cluster its mean shape and what
    followed, with month-block intervals. A description: nothing here is tested, and the clusters
    were formed on the same windows whose outcomes are shown."""
    from sklearn.cluster import KMeans

    rng = np.random.default_rng(CONFIG["seed"])
    some = rng.choice(len(x), min(len(x), C["fit_on"]), replace=False)
    k = min(C["k"], len(some) // 10)
    model = KMeans(k, n_init=4, random_state=CONFIG["seed"]).fit(x[some])
    label = model.predict(x)
    kind = w.y[:, :, tg.COLUMNS.index("exit")][t, i]
    inside = s.range.length[t, i] > 0
    out = []
    for c in range(k):
        m = label == c
        one = {"cluster": c, **shape_of(s, t[m], i[m]), "share": float(m.mean()),
               "in_range": float(inside[m].mean()),
               "patterns": {p: float(recent(s, p)[t[m], i[m]].mean()) for p in tg.SHAPES}}
        e = kind[m & inside & np.isfinite(kind)]
        one["exits"] = {n: float((e == v).mean()) if len(e) else None
                        for n, v in (("up", tg.UP), ("down", tg.DOWN), ("none", tg.NONE))}
        for h in CONFIG["horizons"]:
            r = s.readings["e1c", h][t[m], i[m]]
            weekly = pd.Series(r).groupby(t[m]).mean()
            got = pe.series_test(weekly.to_numpy(), s.month[weekly.index], h, draws, rng)
            one[f"e1_{h}"] = {n: got[n] for n in ("mean", "low", "high", "weeks")}
        out.append(one)
    return {"note": "description, no verdict: clusters and outcomes come from the same windows",
            "clusters": out, "label": label}
