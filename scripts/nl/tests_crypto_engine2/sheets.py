"""One chart as plain numbers: candles, volume, the drawn lines with the points they touch.

Prices are logarithms against the close of the last bar, in the coin's usual bar ranges; no coin, no
date, nothing after the decision bar. ``to_files`` writes contact sheets of 12 charts, drawn by
``render2.py`` (any Python with Pillow).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import detect2 as d2


def chart(s: d2.Series, t: int, points=(), lines=(), start: int | None = None,
          wide: bool = False) -> dict:
    """``points``: (what, bar, log price); ``lines`` as in :class:`detect2.Call`. ``wide``: more of
    what lies before the pattern, and the first bar's place in the series as ``from``."""
    start = t - 60 if start is None else int(start)
    t = int(t)
    long_ = t - start
    first = min([start, *(q["a"] for q in lines)])
    back = np.clip(2.4 * long_, 110, 230) if wide else np.clip(long_ + max(25, 0.6 * long_), 60,
                                                               200)
    a = max(0, min(t - int(back), first - 3))
    u, now = float(s.unit[t]), float(s.close[t])

    def y(v):
        return round((float(v) - now) / u, 3)
    w = slice(a, t + 1)
    out = {k: np.round((getattr(s, n)[w] - now) / u, 3).tolist()
           for k, n in zip("ohlc", ("open", "high", "low", "close"), strict=True)}
    v = s.volume[w]
    out["v"] = np.round(v / max(v.max(), 1e-12), 3).tolist()
    out["u"] = u
    if wide:
        out["from"] = a
    out["points"] = [[w_, int(k) - a, y(p)] for w_, k, p in points if k >= a]
    out["lines"] = []
    for q in lines:
        d = {"what": q["what"], "a": q["a"] - a, "pa": y(q["pa"]), "b": q["b"] - a,
             "pb": y(q["pb"])}
        g = (q["pb"] - q["pa"]) / max(q["b"] - q["a"], 1)
        d["touches"] = [[int(k) - a, y(q["pa"] + g * (k - q["a"]))] for k in q["touches"]]
        if "curve" in q:
            d["curve"] = [[k - a, y(p)] for k, p in q["curve"]]
        out["lines"].append(d)
    return out


def of_call(s: d2.Series, c: d2.Call) -> dict:
    return chart(s, c.t, c.points, c.lines, c.start)


def to_files(folder: Path, name: str, title: str, cells: list[dict], labels: list[str]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for k in range(0, len(cells), 12):
        (folder / f"{name}_{k // 12 + 1:02d}.json").write_text(json.dumps(
            {"title": title, "cells": [c | {"label": q} for c, q in
                                       zip(cells[k: k + 12], labels[k: k + 12], strict=True)]}))
