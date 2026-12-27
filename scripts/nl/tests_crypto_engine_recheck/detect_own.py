"""Recheck of crypto_engine: five signals found again with own code, written from the plan's words.

Tight base, hammer, volume surge after a dry spell, accumulated buying, "enters thin air above" (its
volume by price from the 5-minute bars). Compared, bar by bar, with the run's detectors.

    python scripts/nl/tests_crypto_engine_recheck/detect_own.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from charts_own import FIRST, HOURS, WORK, Source, coins

U0 = 0.0263


def get(size: str, name: str) -> pd.DataFrame:
    return pd.DataFrame(np.load(WORK / size / f"{name}.npy", mmap_mode="r").astype(float))


def rules(size: str) -> dict:
    o, h, lo, c, q, b = (get(size, k) for k in ("open", "high", "low", "close", "quote", "buy"))
    v = (q / c).where(q > 0, 0.0)
    rng = np.log(h / lo)
    k = rng.rolling(60, min_periods=40).median().shift(1) / U0
    out = {}
    foot, body = np.minimum(o, c) - lo, (c - o).abs()
    shape = (h > lo) & (foot >= 2 * body) & (h - np.maximum(o, c) <= 0.1 * (h - lo)) & (
        rng >= rng.rolling(20).mean().shift(1))
    fell = np.log(c.shift(1) / c.rolling(21).max().shift(1)) <= k * np.log(0.9)
    out["hit_hammer"] = shape & fell & (lo <= lo.rolling(10).min())
    base = pd.DataFrame(False, c.index, c.columns)
    for n in (15, 20, 25, 30, 35, 40):
        top = h.rolling(n).max()
        width = np.log(top / lo.rolling(n).min())
        tight = width <= width.shift(1).rolling(126, min_periods=126).quantile(0.2)
        base |= tight.shift(1, fill_value=False) & (c > top.shift(1))
    out["hit_base"] = base
    usual = v.rolling(50).mean().shift(1)
    dry = v.rolling(5).mean().shift(1) <= 0.8 * usual
    out["mark_surge"] = (dry & (v >= 1.5 * usual)).astype(int).where(usual > 0, -1)
    net = (2 * b - q).rolling(10).sum().shift(1) / q.rolling(10).sum().shift(1)
    out["mark_accumulation"] = pd.DataFrame(np.select([net > 0, net < 0], [1, 0], -1))
    return {n: x.to_numpy() for n, x in out.items()}


def thin_air(size: str) -> np.ndarray:
    """The close of t in a bucket that opens three thin buckets above the busiest zone of the
    volume of the 20 bars to t-1."""
    cols, names, _ = coins()
    c, use = get(size, "close").to_numpy(), np.load(WORK / size / "use.npy")
    rng = np.log(get(size, "high") / get(size, "low"))
    width = 0.5 * rng.rolling(60, min_periods=40).median().to_numpy()
    per, out = HOURS[size] * 12, np.zeros(use.shape, bool)
    n = 20 * per
    for a in range(0, len(cols), 8):
        x = Source(cols[a: a + 8], names[a: a + 8]).load(FIRST * 12, FIRST * 12 + len(c) * per)
        for j in range(x["close"].shape[1]):
            i = a + j
            with np.errstate(all="ignore"):
                price = np.log((x["high"][:, j].astype(float) + x["low"][:, j] + x["close"][:, j])
                               / 3)
                units = np.where(x["quote"][:, j] > 0, x["quote"][:, j] / x["close"][:, j], 0.0)
                now = np.r_[np.nan, np.log(c[1:, i] / c[:-1, i])] / np.r_[np.nan, width[:-1, i]]
            for t in np.flatnonzero((now >= 1) & (now < 10) & np.r_[False, use[:-1, i]]):
                s = slice(t * per - n, t * per)
                if s.start < 0:
                    continue
                w = (price[s] - np.log(c[t - 1, i])) / width[t - 1, i]
                ok = np.isfinite(w)
                z = np.floor(np.where(ok, w, 99)) + 12
                ok &= (z >= 0) & (z < 24)
                vol = np.bincount(z[ok].astype(int), weights=units[s][ok], minlength=24)
                peak, at, to = vol.max(), int(vol.argmax()), 12 + int(np.floor(now[t]))
                if not peak > 0:
                    continue
                top = at
                while top < 23 and vol[top + 1] >= 0.5 * peak:
                    top += 1
                thin = vol < 0.2 * peak
                if to <= top or to + 3 > 24 or thin[12] or not thin[to: to + 3].all():
                    continue
                out[t, i] = (~thin[to + 3:]).any()
    return out


if __name__ == "__main__":
    for size in ("d1", "h4"):
        own = rules(size) | {"hit_air_above": thin_air(size)}
        use = np.load(WORK / size / "use.npy")
        for name, x in own.items():
            y = np.load(WORK / size / f"{name}.npy")
            if name.startswith("mark"):
                print(size, name, f"used coin-bars {use.sum()}, different "
                      f"{int(((x != y) & use).sum())}")
            else:
                print(size, name, f"own {int((x & use).sum())}, run {int((y & use).sum())}, both "
                      f"{int((x & y & use).sum())}", flush=True)
