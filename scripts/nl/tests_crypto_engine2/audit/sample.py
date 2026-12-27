"""Step 3: the sample that is judged, fixed by seed before a chart was looked at, and the pictures'
data.

    python scripts/nl/tests_crypto_engine2/audit/sample.py          # draws, writes sample.parquet
    <python with Pillow> scripts/nl/tests_crypto_engine2/audit/render.py    # draws the sheets

Half of each type from every bar size where there are enough. Within a bar size the detections are
sorted by year, size class and the engine's probability and every k-th is taken from a random start:
all have the same chance, and years, classes and probabilities are spread evenly. Then the order is
shuffled; odd places are half A (on it the checklist may be corrected), even ones half B (on it the
corrected checklist is measured). Sheets show no coin, date, probability or verdict, and nothing
after bar t.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

NL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NL), str(NL / "data"), str(NL.parents[1])]
from tests_crypto_engine2.audit.data import (  # noqa: E402
    BANDS,
    CANDLES,
    CHART,
    CLASSES,
    FOLDER,
    LEVELS,
    NEUTRAL,
    SEED,
    TWIN,
    Panel,
)

EACH = {**dict.fromkeys((*CHART, *CANDLES, *LEVELS), 40), **dict.fromkeys(NEUTRAL, 24)}


def even(f: pd.DataFrame, n: int, rng) -> pd.DataFrame:
    """Every k-th row of the sorted table from a random start."""
    if len(f) <= n:
        return f
    g = f.assign(c=f["cls"].map({c: k for k, c in enumerate(CLASSES)}),
                 z=f["p_before"].fillna(-1), r=rng.random(len(f))).sort_values(
                     ["year", "c", "z", "r"])
    at = ((rng.random() + np.arange(n)) * len(g) / n).astype(int)
    return f.loc[g.index[at]]


def draw(found: dict[str, pd.DataFrame], each: dict, seed: int) -> pd.DataFrame:
    rng, out = np.random.default_rng(seed), []
    for name, n in each.items():
        own = {s: f[f["rule"] == name] for s, f in found.items()}
        few = min(own, key=lambda s: len(own[s]))
        take = {few: min(n // 2, len(own[few]))}
        more = next(s for s in own if s != few)
        take[more] = min(n - take[few], len(own[more]))
        got = pd.concat([even(own[s], take[s], rng) for s in sorted(own)])
        got = got.iloc[rng.permutation(len(got))].assign(place=np.arange(1, len(got) + 1))
        out.append(got)
    f = pd.concat(out, ignore_index=True)
    f["half"] = np.where(f["place"] % 2 == 1, "A", "B")
    f.insert(0, "id", f["rule"] + "_" + f["place"].map("{:02d}".format))
    return f


# ------------------------------------------------------------------------------ what is drawn
HIGH = {"left rim", "right rim", "top", "first high", "second high", "third high", "neck",
        "second neck", "left shoulder high", "head high", "right shoulder high", "pole start",
        "flag high"}


def strokes(p: Panel, r, a: int) -> list:
    """Lines as [bar, log price] pairs, bars counted from ``a``: what the engine means."""
    _, h, lo, c = (x[:, r.i] for x in p.logs)
    t, out = r.t, []

    def at(name, v):
        return [int(v) - a, float((h if name in HIGH else lo)[v])]
    if r.rule in BANDS:
        s, n = t - int(r.n), int(r.n)
        return [[[s - a, v], [t - a, v + g * n]] for v, g in ((r.u0, r.us), (r.l0, r.ls))]
    k = {} if not isinstance(r.anchors, str) else json.loads(r.anchors)
    k = {n: v for n, v in k.items() if n != "signal"}
    same = TWIN.get(r.rule, r.rule)
    if r.rule == "base":
        s, w = k["start"], slice(k["start"], t)
        return [[[s - a, float(h[w].max())], [t - a, float(h[w].max())]],
                [[s - a, float(lo[w].min())], [t - a, float(lo[w].min())]]]
    pts = sorted(at(n, v) for n, v in k.items())
    if same in ("double_bottom", "triple_bottom", "cup", "rounding_bottom", "flag", "pennant"):
        out.append([*pts, [t - a, float(c[t])]])
        low = same in ("double_bottom", "triple_bottom")
        if low:                                               # the neck
            x = h if r.rule == same else lo
            v = list(k.values())
            s, e = min(v), sorted(v)[-1]
            top = x[s + 1: e].max() if x is h else x[s + 1: e].min()
            out.append([[s - a, float(top)], [t - a, float(top)]])
    elif same == "inverse_head_shoulders":
        out.append([*pts, [t - a, float(c[t])]])
        (na, va), (nb, vb) = (at(n, v) for n, v in k.items() if "neck" in n)
        g = (vb - va) / (nb - na)
        s = min(k.values()) - a
        out.append([[s, va + g * (s - na)], [t - a, va + g * (t - a - na)]])
    elif same == "triangle":
        x, u, y, v = (at(n, q) for n, q in k.items())
        g = (v[1] - u[1]) / (v[0] - u[0])
        out += [[x, y, [t - a, y[1]]], [u, [t - a, u[1] + g * (t - a - u[0])]]]
    return out


def window(p: Panel, r, bars: int | None = None) -> dict:
    """One chart, log prices against the close of t in usual bar ranges; volume against its mean."""
    k = list(json.loads(r.anchors).values()) if isinstance(r.anchors, str) else [r.t]
    first = r.t - int(r.n) if r.rule in BANDS else min(k)
    long_ = r.t - first
    back = bars or int(np.clip(long_ + max(25, 0.6 * long_), 60, 200))
    a = max(0, r.t - back)
    u, now = float(p.get("span")[r.t - 1, r.i]), float(p.logs[3][r.t, r.i])
    if not np.isfinite(u):                                    # a young coin: its few bars so far
        u = float(np.nanmedian((p.logs[1] - p.logs[2])[a: r.t + 1, r.i]))
    out = {q: np.round((x[a: r.t + 1, r.i] - now) / u, 3).tolist()
           for q, x in zip("ohlc", p.logs, strict=True)}
    q = np.nan_to_num(p.get("quote")[a: r.t + 1, r.i].astype(float))
    out["v"] = np.round(q / max(q.mean(), 1e-9), 3).tolist()
    out["lines"] = [[[b, round((y - now) / u, 3)] for b, y in s] for s in strokes(p, r, a)]
    if r.rule in ("break", "break_down", "rejection", "bounce"):
        from tests_crypto_engine2.audit.checklist import zone_of

        z = zone_of(p, r.rule, r.t, r.i)
        if z:
            e = sorted(z if r.rule in ("break", "rejection") else (-z[1], -z[0]))
            out["zone"] = [round((v - now) / u, 3) for v in e]
    if r.rule in ("leave_zone", "air_above"):
        out["profile"] = np.round(p.get("volume_at")[r.t - 1, r.i].astype(float), 4).tolist()
        out["profile_at"] = round((float(p.logs[3][r.t - 1, r.i]) - now) / u, 3)
    return out


def sheets(f: pd.DataFrame, panels: dict, folder: Path, group: str = "rule") -> None:
    """The data of the contact sheets: 12 charts a sheet, 24 for patterns of a few candles."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, own in f.groupby(group, sort=False):
        small = name in (*CANDLES, *NEUTRAL)
        per = 24 if small else 12
        for s in range(0, len(own), per):
            part = own.iloc[s: s + per]
            cells = [{"label": str(r.place), **window(panels[r.size], r, 40 if small else
                                                      75 if name in LEVELS else None)}
                     for r in part.itertuples()]
            (folder / f"{name}_{s // per + 1}.json").write_text(json.dumps(
                {"title": name.replace("_", " "), "columns": 6 if small else 4, "rows": 4 if small
                 else 3, "cells": cells}))


if __name__ == "__main__":
    found = {s: pd.read_parquet(FOLDER / f"detections_{s}.parquet") for s in ("h4", "d1")}
    f = draw(found, EACH, SEED)
    path = FOLDER / "sample.parquet"
    if path.exists():
        assert pd.read_parquet(path)["day"].tolist() == f["day"].tolist(), "another sample"
    f.to_parquet(path, index=False)
    print(f.groupby("rule", sort=False)["size"].value_counts().unstack().to_string())
    sheets(f, {s: Panel(s) for s in found}, FOLDER / "sheets" / "completed")
