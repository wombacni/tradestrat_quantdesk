"""Step 10: do detections a reader accepts behave differently afterwards? One table, fixed here
before its first run on 27 December 2026. The years 2020 to 2024 were seen by the first engine:
this describes and proves nothing.

    python scripts/nl/tests_crypto_engine2/audit/after.py

Rows: families of patterns (below), each split by the checklist into valid and the rest, by bar
size. Beside them a plain break: a close beyond the extreme of the 20 bars before, no pattern asked.
  hit     from the close of bar t the price goes 2 usual bar ranges in the pattern's direction
          before it goes 2 against it, within 20 bars; neither: half a hit. Minus ``base``, the
          same for every bar of the same coin, year and side.
  move    over ten bars from the close of t+1, in the pattern's direction, in usual bar ranges,
          minus the mean of the same coin, year and side.
  bp      the same ten bars against the mean of the other used coins of the size class, in basis
          points; ``net``: after two fees of 10 bp and the half-spreads of both fills.
  dealt   the first figure (hit minus base) on the shuffled charts.
Errors: by week (4 hours) or month (daily), since coins move together.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

NL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NL), str(NL / "data"), str(NL.parents[1])]
from tests_crypto_engine2.audit.data import (  # noqa: E402
    CANDLES,
    CHART,
    FLAGS,
    FOLDER,
    LOWS,
    TWIN,
    Panel,
    cooled,
)

CHANNELS = ("channel_up", "channel_down")
FAMILIES = {"all chart patterns": CHART, "channels": CHANNELS,
            "triangles, wedges, rectangles, bases": tuple(
                n for n in CHART if n not in (*FLAGS, *LOWS, *CHANNELS, "cup", "rounding_bottom")),
            "head and shoulders, double, triple": LOWS, "flags and pennants": FLAGS,
            "bowls": ("cup", "rounding_bottom"), "candles after a move": CANDLES}
AWAY, WITHIN, HOLD, FEE = 2.0, 20, 10, 0.0010


def first_way(p: Panel) -> np.ndarray:
    """1 the price rises ``AWAY`` ranges first, 0 falls first, 0.5 neither within ``WITHIN``."""
    _, h, lo, c = p.logs
    u = np.vstack([np.full((1, c.shape[1]), np.nan), p.get("span")[:-1].astype(float)])
    up, down, n = c + AWAY * u, c - AWAY * u, len(c)
    out = np.full(c.shape, 0.5)
    open_ = np.isfinite(up) & (u > 0)
    known = open_.copy()
    known[n - WITHIN:] = False
    for k in range(1, WITHIN + 1):
        with np.errstate(invalid="ignore"):
            a = open_[: n - k] & (h[k:] >= up[: n - k])
            b = open_[: n - k] & (lo[k:] <= down[: n - k])
        both = a & b
        out[: n - k][a & ~both], out[: n - k][b & ~both] = 1.0, 0.0
        open_[: n - k] &= ~(a | b)
    return np.where(known, out, np.nan)


def moves(p: Panel) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(ten-bar move from the close of t+1 in usual ranges, the same as a return against the size
    class, cost of the round trip)."""
    c = pd.DataFrame(p.logs[3]).ffill(limit=5).to_numpy()
    out, n = np.full(c.shape, np.nan), len(c)
    out[: n - 1 - HOLD] = c[1 + HOLD:] - c[1: n - HOLD]
    u = np.vstack([np.full((1, c.shape[1]), np.nan), p.get("span")[:-1].astype(float)])
    f, use, cls = np.expm1(out), p.get("use"), p.world["cls"]
    rel = np.full(c.shape, np.nan)
    for g in range(3):
        m = use & (cls == g) & np.isfinite(f)
        x = np.where(m, f, 0.0)
        k = m.sum(axis=1, keepdims=True)
        with np.errstate(invalid="ignore", divide="ignore"):
            rel = np.where(m & (k > 3), f - (x.sum(axis=1, keepdims=True) - x) / (k - 1), rel)
    hs = np.nan_to_num(p.get("hs").astype(float))
    cost = np.full(c.shape, np.nan)
    cost[: n - 1 - HOLD] = 2 * FEE + hs[1: n - HOLD] + hs[1 + HOLD:]
    with np.errstate(invalid="ignore", divide="ignore"):
        return out / u, rel, cost


def usual(x: np.ndarray, use: np.ndarray, year: np.ndarray) -> np.ndarray:
    """Mean of the used bars of the same coin and year."""
    out = np.full(x.shape, np.nan)
    for y in np.unique(year):
        k = year == y
        with np.errstate(invalid="ignore"):
            m = np.where(use[k] & np.isfinite(x[k]), x[k], np.nan)
            n = np.isfinite(m).sum(axis=0)
            out[k] = np.where(n > 0, np.nansum(m, axis=0) / np.maximum(n, 1), np.nan)
    return out


def estimate(v: np.ndarray, unit: np.ndarray) -> tuple[float, float, int]:
    """(mean, its standard error by unit, number)."""
    k = np.isfinite(v)
    v, unit = v[k], unit[k]
    if len(v) < 30:
        return np.nan, np.nan, len(v)
    m = v.mean()
    s = np.bincount(np.unique(unit, return_inverse=True)[1], weights=v - m)
    return float(m), float(np.sqrt((s ** 2).sum()) / len(v)), len(v)


class Readings:
    def __init__(self, size: str, kind: str = ""):
        p = Panel(size, kind)
        self.p, use = p, p.get("use")
        self.hit = first_way(p)
        self.base = usual(self.hit, use, p.year)
        d = p.days - pd.Timestamp("1970-01-05")
        self.unit = np.asarray(d.days // 7) if size == "h4" else np.asarray(
            p.days.year * 12 + p.days.month)
        if not kind:
            self.move, self.rel, self.cost = moves(p)
            self.drift = usual(self.move, use, p.year)

    def row(self, t, i, side) -> dict:
        """``side``: +1 up, -1 down, of every detection."""
        u = self.unit[t]
        flip = side < 0
        hit, base = self.hit[t, i], self.base[t, i]
        hit, base = np.where(flip, 1 - hit, hit), np.where(flip, 1 - base, base)
        m, e, n = estimate(hit - base, u)
        out = {"n": n, "hit": float(np.nanmean(hit)) if n else np.nan, "hit_over_base": m,
               "hit_error": e}
        if hasattr(self, "move"):
            a, b, _ = estimate(side * (self.move[t, i] - self.drift[t, i]), u)
            c, d, _ = estimate(1e4 * side * self.rel[t, i], u)
            f, g, _ = estimate(1e4 * (side * self.rel[t, i] - self.cost[t, i]), u)
            out |= {"move": a, "move_error": b, "bp": c, "bp_error": d, "net": f, "net_error": g}
        return out


def plain_breaks(p: Panel) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    _, h, lo, c = p.logs
    top = pd.DataFrame(h).shift(1).rolling(20).max().to_numpy()
    low = pd.DataFrame(lo).shift(1).rolling(20).min().to_numpy()
    with np.errstate(invalid="ignore"):
        up, down = (np.nonzero(cooled(m & p.get("use"))) for m in (c > top, c < low))
    side = np.r_[np.ones(len(up[0]), int), -np.ones(len(down[0]), int)]
    return np.r_[up[0], down[0]], np.r_[up[1], down[1]], side


def table(size: str) -> pd.DataFrame:
    real, dealt, rows = Readings(size), Readings(size, "shuffled"), []
    f, g = (pd.read_parquet(FOLDER / f"read_{size}{k}.parquet") for k in ("", "_shuffled"))
    for name, own in FAMILIES.items():
        for word, good in (("valid", True), ("not valid", False)):
            a, b = (x[x["rule"].isin(own) & ((x["code"] == "valid") == good)] for x in (f, g))
            r = {"size": size, "family": name, "checklist": word}
            for q, x in (("", a), ("dealt_", b)):
                side = np.where(x["rule"].isin(list(TWIN)), -1, 1)
                got = (dealt if q else real).row(x["t"].to_numpy(), x["i"].to_numpy(), side)
                r |= {q + k: v for k, v in got.items() if not q or k in ("n", "hit_over_base",
                                                                         "hit_error")}
            rows.append(r)
    r = {"size": size, "family": "plain break of 20 bars", "checklist": "no pattern asked"}
    r |= real.row(*plain_breaks(real.p))
    r |= {"dealt_" + k: v for k, v in dealt.row(*plain_breaks(dealt.p)).items()}
    return pd.DataFrame([*rows, r])


def apart(size: str) -> pd.DataFrame:
    """Valid minus not valid, the question itself, with the error of the difference (both sides
    share weeks and months). Added after the first look; the table itself was not changed."""
    p = Readings(size)
    f, rows = pd.read_parquet(FOLDER / f"read_{size}.parquet"), []
    for name, own in FAMILIES.items():
        x = f[f["rule"].isin(own)]
        t, i, good = x["t"].to_numpy(), x["i"].to_numpy(), (x["code"] == "valid").to_numpy()
        side, r = np.where(x["rule"].isin(list(TWIN)), -1, 1), {"size": size, "family": name}
        for word, v in (("hit", side * (p.hit[t, i] - p.base[t, i])),
                        ("move", side * (p.move[t, i] - p.drift[t, i])),
                        ("bp", 1e4 * side * p.rel[t, i])):
            k = np.isfinite(v)
            a, b = good & k, ~good & k
            d = v[a].mean() - v[b].mean()
            w = np.where(a, (v - v[a].mean()) / a.sum(), 0) - np.where(b, (v - v[b].mean())
                                                                       / b.sum(), 0)
            s = np.bincount(np.unique(p.unit[t], return_inverse=True)[1], weights=np.nan_to_num(w))
            r |= {word: d, f"{word}_error": float(np.sqrt((s ** 2).sum()))}
        rows.append(r)
    return pd.DataFrame(rows)


def ranges(size: str) -> dict:
    """The run's "in a range" and what the engine foretells of it: how often the price leaves the
    band within 21 bars, and which way."""
    from tests_chart_patterns.targets import Range, exits

    out = {"size": size}
    for kind in ("", "shuffled"):
        p = Panel(size, kind)
        r = Range(p.get("length"), p.get("top").astype(float), p.get("bottom").astype(float))
        way, _ = exits(p.get("close").astype(float), r)
        k = p.get("use") & (r.length > 0) & np.isfinite(way)
        w = kind or "real"
        out |= {f"{w}_left_within_21": float((way[k] != 2).mean()),
                f"{w}_up_of_those": float((way[k] == 0).sum() / (way[k] != 2).sum()),
                f"{w}_in_a_range": float((r.length > 0)[p.get("use")].mean())}
    return out


if __name__ == "__main__":
    f = pd.concat([table(s) for s in ("h4", "d1")], ignore_index=True)
    f.to_csv(FOLDER / "after.csv", index=False)
    print(f.round(3).to_string())
    d = pd.concat([apart(s) for s in ("h4", "d1")], ignore_index=True)
    d.to_csv(FOLDER / "after_difference.csv", index=False)
    print(d.round(3).to_string())
    r = pd.DataFrame([ranges(s) for s in ("h4", "d1")])
    r.to_csv(FOLDER / "ranges.csv", index=False)
    print(r.round(3).T.to_string())
