"""The real coins (2019-03 to 2024) and their shuffled twins as :class:`detect2.Series`.

Reads the audit's copy of the first engine's bars, which ends with 2024; a table that reached into
the locked years is refused. A trading halt cuts a coin into pieces; each piece starts anew.
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

NL = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(NL), str(NL / "data"), str(NL.parents[1])) if p not in sys.path]
from tests_crypto_engine2 import detect2 as d2  # noqa: E402
from tests_crypto_engine2.audit.data import CLASSES, LAST, STORE, Panel  # noqa: E402

FOLDER = STORE / "nl_results" / "crypto_engine2" / d2.RULES      # "marks1" or "stage1"
SEED = 20261228                                   # the audit used 20261227
WORKERS = 6
_panels: dict = {}


def panel(size: str, kind: str = "") -> Panel:
    if (size, kind) not in _panels:
        p = Panel(size, kind)
        assert p.days[-1] <= LAST and p.year.max() <= 2024, "a bar of the locked years"
        _panels[size, kind] = p
    return _panels[size, kind]


def pieces(size: str, i: int, kind: str = ""):
    """(row of the first bar, series, eligible bars) of every unbroken stretch of coin ``i``."""
    p = panel(size, kind)
    o, h, lo, c = (x[:, i] for x in p.logs)
    ok = np.isfinite(o) & np.isfinite(h) & np.isfinite(lo) & np.isfinite(c)
    edge = np.flatnonzero(np.diff(np.r_[False, ok, False].astype(int)))
    q, use = np.nan_to_num(p.get("quote")[:, i].astype(float)), p.get("use")[:, i]
    for a, b in zip(edge[::2].tolist(), edge[1::2].tolist(), strict=True):
        if b - a > d2.K["warm"] and use[a:b].any():
            w = slice(a, b)
            yield a, d2.Series.of(o[w], h[w], lo[w], c[w], q[w] / np.exp(c[w]), logs=True), use[w]


def piece_at(size: str, i: int, t: int, kind: str = ""):
    """The stretch of coin ``i`` that holds row ``t``."""
    return next(((a, s) for a, s, _ in pieces(size, i, kind) if a <= t < a + len(s)), None)


def _coin(job) -> list[dict]:
    size, i, kind, options = job
    p, rows = panel(size, kind), []
    for a, s, use in pieces(size, i, kind):
        for c in d2.scan(s, use, **options):
            t = c.t + a
            rows.append({"size": size, "i": i, "t": t, "year": int(p.year[t]),
                         "cls": CLASSES[p.world["cls"][t, i]], "row0": a, "call": c})
    return rows


def calls(size: str, kind: str = "", coins=None, **options) -> list[dict]:
    """Every call of the coins (default: all that were ever eligible), in the order of coins."""
    if coins is None:
        coins = np.flatnonzero(panel(size, kind).get("use").any(axis=0))
    jobs = [(size, int(i), kind, options) for i in coins]
    with ProcessPoolExecutor(WORKERS) as pool:
        return [r for part in pool.map(_coin, jobs, chunksize=2) for r in part]


def table(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame([{k: v for k, v in r.items() if k != "call"} | {
        "rule": r["call"].name, "side": r["call"].side, "complete": r["call"].complete,
        "quality": r["call"].quality, "k": r["call"].k, "n": r["call"].n, "step": r["call"].step,
        "bars": r["call"].t - r["call"].start, "others": len(r["call"].others)} for r in rows])
