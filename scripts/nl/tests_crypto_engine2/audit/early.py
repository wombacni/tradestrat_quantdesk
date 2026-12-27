"""Step 7: the engine's early calls. How much of the pattern was there when it was called, and what
became of it?

    python scripts/nl/tests_crypto_engine2/audit/early.py

A strong early call of a rule: its probability "fires within ten bars" is among the highest 1% of
all used coin-bars of the test years (2022 to 2024) at that bar size, the rule has not fired in the
bar itself, and no such call stood in the ten bars before. Everything is counted by bar size.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

NL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NL), str(NL / "data"), str(NL.parents[1])]
from tests_crypto_engine2.audit import sample as sm  # noqa: E402
from tests_crypto_engine2.audit.data import (  # noqa: E402
    BANDS,
    CHART,
    FOLDER,
    SEED,
    TWIN,
    Panel,
    cooled,
)

TOP, AHEAD = 0.01, 10
SHOWN = ("head_shoulders", "channel_down", "triangle", "flag", "double_bottom")


def calls(p: Panel, name: str) -> tuple[np.ndarray, np.ndarray]:
    z = p.forecast(f"{name}_10")
    edge = np.nanquantile(z, 1 - TOP)
    with np.errstate(invalid="ignore"):
        return cooled((z >= edge) & ~p.hit(name)), z


def next_fire(hit: np.ndarray, t: np.ndarray, i: np.ndarray, ahead: int = AHEAD) -> np.ndarray:
    """Bars to the next signal within ``ahead`` bars, 0 where there is none."""
    out = np.zeros(len(t), dtype=int)
    for k in range(ahead, 0, -1):
        s = np.minimum(t + k, len(hit) - 1)
        out[hit[s, i] & (t + k < len(hit))] = k
    return out


def there(p: Panel, name: str, t: int, i: int, when: int, found: dict) -> float:
    """Share of the later pattern that stood at the call: of its bars (shapes between lines, bases)
    or of its defining points."""
    row = found.get((t + when, i))
    if row is None:
        return np.nan
    k = [v for n, v in json.loads(row.anchors).items() if n != "signal"]
    if name in BANDS or name == "base":
        n = int(row.n) if name in BANDS else row.t - k[0]
        return max(0.0, (n - when) / n)
    return float(np.mean([v <= t for v in k]))


def table(size: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    p = Panel(size)
    read = pd.read_parquet(FOLDER / f"read_{size}.parquet")
    usual = {n: np.nanquantile(p.forecast(f"{n}_10"), 1 - TOP) for n in CHART}
    every = {n: p.forecast(f"{n}_10") for n in CHART}
    bull = [n for n in CHART if n not in TWIN]
    side = {True: np.logical_or.reduce([p.hit(n) for n in bull]),
            False: np.logical_or.reduce([p.hit(n) for n in CHART if n in TWIN])}
    rows, kept = [], []
    known = np.isfinite(every[CHART[0]])
    known[-AHEAD:] = False
    for name in CHART:
        mark, z = calls(p, name)
        t, i = np.nonzero(mark & known)
        hit = p.hit(name)
        when = next_fire(hit, t, i)
        done = when > 0
        a, b = np.nonzero(known)
        base = (next_fire(hit, a, b) > 0).mean()
        found = {(r.t, r.i): r for r in read[read["rule"] == name].itertuples()}
        part = np.array([there(p, name, *x, found) for x in zip(t[done], i[done], when[done],
                                                               strict=True)])
        code = [getattr(found.get((x + w, y)), "code", None)
                for x, y, w in zip(t[done], i[done], when[done], strict=True)]
        code = pd.Series(code).dropna()
        names = sum((every[n][t, i] >= usual[n]).astype(int) for n in CHART)
        other = next_fire(side[name in TWIN], t, i) > 0
        rows.append({"size": size, "rule": name, "calls": len(t),
                     "said": float(np.nanmean(z[t, i])), "came": done.mean(), "usual": base,
                     "bars_ahead": float(when[done].mean()) if done.any() else np.nan,
                     "already_there": float(np.nanmean(part)) if len(part) else np.nan,
                     "came_and_valid": float(done.mean() * (code == "valid").mean())
                     if len(code) else np.nan,
                     "names_at_once": float(names.mean()),
                     "opposite_pattern_came": float(other.mean())})
        kept.append(pd.DataFrame({"size": size, "rule": name, "t": t, "i": i, "when": when,
                                  "said": z[t, i]}))
    return pd.DataFrame(rows), pd.concat(kept, ignore_index=True)


def drawn(kept: pd.DataFrame) -> pd.DataFrame:
    """Twelve strong calls each of five rules, six from every bar size, by seed: shown as they stood
    at the call, without a line and without a word on what came."""
    rng, out = np.random.default_rng(SEED + 7), []
    for name in SHOWN:
        for s in ("h4", "d1"):
            f = kept[(kept["rule"] == name) & (kept["size"] == s)]
            out.append(f.iloc[np.sort(rng.choice(len(f), 6, replace=False))])
        out[-2:] = [pd.concat(out[-2:]).sample(12, random_state=SEED).assign(
            place=np.arange(1, 13))]
    f = pd.concat(out, ignore_index=True)
    f["anchors"], f["n"] = None, np.nan
    return f


def sheets(f: pd.DataFrame, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    panels = {s: Panel(s) for s in ("h4", "d1")}
    for name, own in f.groupby("rule", sort=False):
        cells = []
        for r in own.itertuples():
            w = sm.window(panels[r.size], r._replace(rule="early"), 80)
            cells.append({"label": str(r.place), **w})
        (folder / f"early_{name}.json").write_text(json.dumps({
            "title": f"early call: {name.replace('_', ' ')}", "columns": 4, "rows": 3,
            "cells": cells}))


if __name__ == "__main__":
    got = [table(s) for s in ("h4", "d1")]
    f, kept = pd.concat([g[0] for g in got]), pd.concat([g[1] for g in got], ignore_index=True)
    f.to_csv(FOLDER / "early.csv", index=False)
    kept.to_parquet(FOLDER / "early_calls.parquet", index=False)
    show = drawn(kept)
    show.to_parquet(FOLDER / "early_sample.parquet", index=False)
    sheets(show, FOLDER / "sheets" / "early")
    print(f.round(3).to_string())
