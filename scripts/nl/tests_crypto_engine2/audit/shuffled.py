"""Step 5: charts without any pattern but chance, for every base rate of the audit.

Inside stretches of 20 days (4 hours) or 60 days (daily) every bar is replaced by one drawn at
random from the same coin and stretch (body, shadows, volume, side of the trades stay together), so
that a wild month stays wild. The stretch's own drift is taken out. What is left of a pattern on
such a chart is geometry. The run's own detectors read them.

The first version dealt the bars again without putting them back. Then a stretch ends where it ended
in truth, a fall is made good by the bars that are left, and reversal patterns "work" on made-up
charts (daily channels: 7 points). Its table is kept as ``after_first_shuffle.csv``.

    python scripts/nl/tests_crypto_engine2/audit/shuffled.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

NL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NL), str(NL / "data"), str(NL.parents[1])]
from tests_crypto_engine2.audit.data import FOLDER, LEVELS, SEED, Panel  # noqa: E402

STRETCH = {"h4": 120, "d1": 60}


def deal(p: Panel, rng) -> dict:
    """Bars drawn again; a coin's silent bars and its beginning stay where they are."""
    o, h, lo, c = p.logs
    out = {k: np.full(c.shape, np.nan) for k in ("open", "high", "low", "close")}
    more = {k: p.get(k).copy() for k in ("quote", "buy")}
    for i in range(c.shape[1]):
        ok = np.flatnonzero(np.isfinite(c[:, i]) & np.isfinite(o[:, i]))
        if len(ok) < 2:
            continue
        new, drift = ok.copy(), np.zeros(len(ok))
        last = np.r_[o[ok[0], i], c[ok[:-1], i]]                  # close before each bar
        step = c[ok, i] - last
        for a in range(0, len(ok), STRETCH[p.size]):
            one = slice(a, a + STRETCH[p.size])
            new[one] = rng.choice(ok[one], len(ok[one]))
            drift[one] = step[one].mean()
        at = np.empty(len(o), dtype=int)
        at[ok] = np.arange(len(ok))
        k = at[new]
        close = o[ok[0], i] + np.cumsum(step[k] - drift)
        before = np.r_[o[ok[0], i], close[:-1]]
        for name, x in (("open", o), ("high", h), ("low", lo), ("close", c)):
            out[name][ok, i] = before + (x[ok, i] - last)[k] - drift
        # volume in coins stays with its bar, at the new price
        for name, v in more.items():
            units = p.get(name)[ok, i] / np.exp(c[ok, i])
            v[ok, i] = units[k] * np.exp(close)
    return {k: np.exp(v).astype(np.float32) for k, v in out.items()} | more


def build(size: str) -> None:
    from tests_chart_patterns.data import Bars
    from tests_chart_patterns.levels import median_range
    from tests_chart_patterns.targets import in_range
    from tests_crypto_engine import shapes

    p, began = Panel(size), time.time()
    x = deal(p, np.random.default_rng(SEED + (size == "d1")))
    here = FOLDER / "inputs" / f"{size}_shuffled"
    here.mkdir(parents=True, exist_ok=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        v = np.nan_to_num(np.where(x["quote"] > 0, x["quote"] / x["close"], 0.0))
    b = Bars(p.days, *(x[k].astype(float) for k in ("open", "high", "low", "close")), v, x["close"])
    use = p.get("use")
    with np.errstate(all="ignore"):
        hits = shapes.one_by_one(b, use, 2)
        r = in_range(b)
        x |= {"span": median_range(b).astype(np.float32), "length": r.length.astype(np.int16),
              "top": r.top.astype(np.float32), "bottom": r.bottom.astype(np.float32)}
    for k, a in (x | {k: p.get(k) for k in ("use", "no_btc", "traded", "hs")}).items():
        np.save(here / f"{k}.npy", a)
    np.savez_compressed(here / "hits.npz", **hits, **{k: np.zeros_like(use) for k in LEVELS})
    np.savez(here / "world.npz", **p.world)
    print(size, f"{time.time() - began:.0f} s", {k: int(v.sum()) for k, v in hits.items()},
          flush=True)


if __name__ == "__main__":
    for s in ("d1", "h4"):
        build(s)
