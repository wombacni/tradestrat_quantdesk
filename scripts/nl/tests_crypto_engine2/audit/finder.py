"""Step 8: what does the engine miss? The checklist looks for patterns itself.

    python scripts/nl/tests_crypto_engine2/audit/finder.py

600 windows of 60 bars (300 for each bar size), drawn by seed over coins and time. In each one every
bar is tried as the bar of the break: swings of three sizes give the candidates (the last three or
five turning points for tops and bottoms; straight lines through the last swing highs and lows for
shapes between lines; the steepest run and what followed it for flags), the checklist judges them.
What passes as valid is compared with the engine's signals of the same name, and of any name, within
three bars. A search with several sizes and lengths finds more than one with fixed ones; the share
of the finds that a reader would accept is looked at on ``sheets/missed``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

NL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NL), str(NL / "data"), str(NL.parents[1])]
from tests_crypto_engine2.audit import checklist as cl  # noqa: E402
from tests_crypto_engine2.audit import sample as sm  # noqa: E402
from tests_crypto_engine2.audit.data import CHART, FOLDER, SEED, TWIN, Panel  # noqa: E402

SIZES = (1.5, 2.5, 4.0)                                  # of a swing, in usual bar ranges
WINDOWS, LONG, NEAR, BACK = 300, 60, 3, 150
BACKWARD = {v: k for k, v in TWIN.items()}
NAMES = {"double_bottom": ("first low", "neck", "second low"),
         "triple_bottom": ("first low", "second low", "third low", "neck"),
         "inverse_head_shoulders": ("left shoulder low", "neck", "head low", "second neck",
                                    "right shoulder low"),
         "triangle": ("first high", "first low", "second high", "second low"),
         "flag": ("foot", "top"), "pennant": ("foot", "top")}


def through(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """(value at 0, slope) of the least-squares line."""
    s = ((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum()
    return float(y.mean() - s * x.mean()), float(s)


def low_side(c: cl.Chart, u: float) -> list[tuple]:
    """Patterns broken upward at the last bar: (name, points or lines, items)."""
    out, t = [], c.t
    if not c.close[t] > c.high[t - 3: t].max():              # a break leaves the last bars behind
        return out
    for size in SIZES:
        z = cl.zigzag(c.high[:t], c.low[:t], size * u)
        if len(z) < 4:
            continue
        # a running high after the last low is no swing yet
        lows = [k for k, s in z if s < 0][-3:]
        highs = [k for k, s in z if s > 0]
        if len(lows) > 1:
            x, y = lows[-2:]
            m = x + 1 + int(np.argmax(c.high[x + 1: y])) if y - x > 2 else None
            if m:
                out.append(("double_bottom", (x, m, y), cl.double(c, x, m, y)))
        if len(lows) > 2 and min(np.diff(lows)) > 5:
            x, y, v = lows
            a, b = (p + 1 + int(np.argmax(c.high[p + 1: q])) for p, q in ((x, y), (y, v)))
            top = a if c.high[a] > c.high[b] else b
            out.append(("triple_bottom", (x, y, v, top), cl.triple(c, x, y, v)))
            if b > a:
                out.append(("inverse_head_shoulders", (x, a, y, b, v), cl.shoulders(c, x, a, y, b,
                                                                                   v)))
        if len(highs) > 1:
            x, y = highs[-2:]
            mid = [k for k in lows if x < k < y]
            late = [k for k in lows if k > y]
            if mid and late:
                out.append(("triangle", (x, mid[0], y, late[-1]), cl.triangle(c, x, mid[0], y)))
        for many in (2, 3, 4):
            hs, ls = ([k for k, s in z if s == side][-many:] for side in (1, -1))
            if len(hs) < 2 or len(ls) < 2:
                continue
            a = min(hs[0], ls[0])
            n = t - a
            if not 12 <= n <= 100:
                continue
            u0, us = through(np.array(hs) - a, c.high[hs])
            l0, ls_ = through(np.array(ls) - a, c.low[ls])
            begin, end = u0 - l0, u0 - l0 + (us - ls_) * (n - 1)
            if begin <= 0 or end <= 0:
                continue
            over = c.close[a: t] - (u0 + us * np.arange(n))
            under = (l0 + ls_ * np.arange(n)) - c.close[a: t]
            if max(over.max(), under.max()) > 0.10 * (begin + end) / 2:
                continue
            width, move = (begin + end) / 2, (us + ls_) / 2 * (n - 1)
            flat = 0.25 * width
            if abs(us) * (n - 1) <= flat and abs(ls_) * (n - 1) <= flat:
                name = "rectangle"
            elif us < 0 < ls_ and end <= 0.6 * begin:
                name = "symmetrical_triangle"
            elif us < 0 and ls_ < 0 and end <= 0.6 * begin:
                name = "falling_wedge"
            elif us < 0 and ls_ < 0 and 0.75 <= end / begin <= 1.33 and -move >= width:
                name = "channel_down"
            else:
                continue
            out.append((name, (n, u0, us, l0, ls_), cl.band(c, cl.KIND[name], n, u0, us, l0, ls_)))
    p = t - 21 + int(np.argmax(c.high[t - 21: t - 4]))
    foot = p - 12 + int(np.argmin(c.low[p - 12: p]))
    if p - foot >= 2 and t - 1 - p >= 5:
        for name in ("flag", "pennant"):
            out.append((name, (foot, p), cl.flag(c, foot, p, name == "pennant")))
    return out


def scan(p: Panel, t: int, i: int) -> list[dict]:
    """Valid patterns that break at bar t, one a name, the one with the highest score."""
    c, first = cl.cut(p, t, i, BACK)
    if len(c.close) < BACK or not np.isfinite(c.close).all() or not c.u > 0:
        return []
    best: dict = {}
    for turned in (False, True):
        with np.errstate(all="ignore"):
            for name, at, items in low_side(c.turned() if turned else c, c.u):
                if cl.verdict(items) != "valid":
                    continue
                if turned:
                    if name not in BACKWARD:
                        continue
                    name = BACKWARD[name]
                s = cl.score(items)
                if name not in best or s > best[name]["score"]:
                    best[name] = {"rule": name, "t": t, "i": i, "score": s, "turned": turned,
                                  "at": at, "first": first}
    return list(best.values())


def as_row(f: dict) -> dict:
    """In the form of the detections table, for the pictures."""
    same, out = TWIN.get(f["rule"], f["rule"]), {k: f[k] for k in ("rule", "t", "i", "score")}
    if same in NAMES:
        from tests_chart_patterns.library import SWAP

        names = NAMES[same]
        if f["turned"]:
            names = [" ".join(SWAP.get(w, w) for w in k.split()) for k in names]
        return out | {"anchors": json.dumps({k: int(v) + f["first"] for k, v in zip(
            names, f["at"], strict=True)}), "n": np.nan}
    n, u0, us, l0, ls = f["at"]
    if f["turned"]:
        u0, us, l0, ls = -l0, -ls, -u0, -us
    return out | {"anchors": None, "n": n, "u0": u0, "us": us, "l0": l0, "ls": ls}


def search(size: str, kind: str = "") -> tuple[pd.DataFrame, int]:
    p, rng = Panel(size, kind), np.random.default_rng(SEED + 11)
    use = p.get("use").copy()
    use[:BACK + LONG] = False
    a, b = np.nonzero(use)
    k = rng.choice(len(a), WINDOWS, replace=False)
    hits = {n: p.hit(n) for n in CHART}
    rows = []
    for t0, i in zip(a[k], b[k], strict=True):
        last: dict = {}
        for t in range(t0 - LONG + 1, t0 + 1):
            for f in scan(p, t, i):
                if t - last.get(f["rule"], -99) <= 10:       # the same pattern again
                    continue
                last[f["rule"]] = t
                near = slice(max(0, t - NEAR), t + NEAR + 1)
                rows.append(as_row(f) | {
                    "size": size, "same": bool(hits[f["rule"]][near, i].any()),
                    "any": bool(np.any([h[near, i].any() for n, h in hits.items()
                                        if (n in TWIN) == (f["rule"] in TWIN)]))})
    return pd.DataFrame(rows), WINDOWS * LONG


if __name__ == "__main__":
    got = [search(s)[0] for s in ("h4", "d1")]
    f = pd.concat(got, ignore_index=True)
    f.to_parquet(FOLDER / "found.parquet", index=False)
    t = f.groupby("rule").agg(found=("same", "size"), engine_same=("same", "mean"),
                              engine_any=("any", "mean"))
    print(t.round(2).to_string(), "\nall", len(f), f[["same", "any"]].mean().round(3).to_dict())
    for s in ("h4", "d1"):
        g, bars = search(s, "shuffled")
        print(s, "found in", bars, "bars: real", (f["size"] == s).sum(), "shuffled", len(g))
    miss = f[~f["any"]].sample(24, random_state=SEED).assign(place=np.arange(1, 25))
    miss.to_parquet(FOLDER / "missed_sample.parquet", index=False)
    panels, folder = {s: Panel(s) for s in ("h4", "d1")}, FOLDER / "sheets" / "missed"
    folder.mkdir(parents=True, exist_ok=True)
    for k in range(2):
        cells = [{"label": f"{r.place} {r.rule.replace('_', ' ')}", **sm.window(
            panels[r.size], SimpleNamespace(**r._asdict()))} for r in miss.iloc[12 * k: 12 * k + 12]
            .itertuples()]
        (folder / f"missed_{k + 1}.json").write_text(json.dumps({
            "title": "found by the checklist, not by the engine", "columns": 4, "rows": 3,
            "cells": cells}))
