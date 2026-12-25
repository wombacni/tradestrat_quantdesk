"""Price levels: support and resistance from the stock's own past, the volume traded per price,
round numbers. Row t of ``zones`` and ``profile`` is built from data to the close of t only; the
signals of day t use the zones and the profile of row t-1 and the bar of t.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from tests_x_rs_short_map.measures import lagged

from .data import Bars, K
from .patterns import (
    P,
    before,
    daily_range,
    engulfing_shape,
    hammer_shape,
    roll,
    snapped,
    turning_points,
    windows,
)
from .settings import CONFIG

L, F, R = CONFIG["levels"], CONFIG["profile"], CONFIG["round_numbers"]


def median_range(b: Bars) -> np.ndarray:
    """Median daily range (log, high over low) of the 60 sessions to t."""
    return roll(daily_range(b), L["range_window"], "median", L["range_window"] * 2 // 3)


# ------------------------------------------------------------------------------ own past levels
@dataclass
class Zones:
    """Day x stock x ``most``, log prices, NaN where there are fewer: ``low`` and ``high`` edge of
    each zone, nearest to the close first. ``side``: +1 resistance, -1 support, 0 none."""

    low: np.ndarray
    high: np.ndarray
    side: np.ndarray


def group(price: np.ndarray, touch: np.ndarray, width: np.ndarray, close: np.ndarray, side: int):
    """Zones of one side in every window. The touched prices are sorted; from the lowest upward a
    zone takes every price within ``width`` of its lowest one, then the next zone starts. It
    counts with at least three touches and if no close since the first touch lay beyond its far
    edge (above a resistance, below a support). Returns a list of (window, low, high)."""
    n, m = price.shape
    value = np.where(touch, price, np.nan)
    order = np.argsort(value, axis=1, kind="stable")        # NaN last
    value = np.take_along_axis(value, order, axis=1)
    most = int(touch.sum(axis=1).max()) if n else 0
    worst = close[:, ::-1]                                  # extreme close from a session on
    worst = (np.maximum if side > 0 else np.minimum).accumulate(worst, axis=1)[:, ::-1]
    row, start = np.arange(n), np.zeros(n, dtype=int)
    first, count = np.full(n, m), np.zeros(n, dtype=int)
    out = []

    def close_zone(k, stop):
        k = k[count[k] >= L["touches"]]
        low, high = value[k, start[k]], value[k, stop[k] - 1]
        w = worst[k, first[k]]
        ok = w <= high if side > 0 else w >= low
        out.append((k[ok], low[ok], high[ok]))

    for j in range(most + 1):
        here = value[:, j] if j < m else np.full(n, np.nan)
        with np.errstate(invalid="ignore"):
            same = (count > 0) & (here - value[row, start] <= width)
        ends = np.flatnonzero((count > 0) & ~same)
        close_zone(ends, np.full(n, j))
        fresh = ~same
        start[fresh], count[fresh], first[fresh] = min(j, m - 1), 0, m
        real = np.isfinite(here)
        count[real] += 1
        if j < m:
            first[real] = np.minimum(first[real], order[real, j])
    return out


def zones(b: Bars, use: np.ndarray, chunk: int = 100_000) -> Zones:
    """The zones at the close of every used stock-day, from the 60 sessions to it."""
    n, most = L["window"], L["most"]
    shape = (*b.close.shape, most)
    out = Zones(*(np.full(shape, np.nan, dtype=np.float32) for _ in range(2)),
                np.zeros(shape, dtype=np.int8))
    span = median_range(b)
    t, i = np.nonzero(use & np.isfinite(b.close) & np.isfinite(span))
    keep = t >= n - 1
    t, i = t[keep], i[keep]
    for a in range(0, len(t), chunk):
        tt, ii = t[a: a + chunk], i[a: a + chunk]
        close = np.log(windows(b.close, tt, ii, n, 0))
        ok = np.isfinite(close).all(axis=1)
        tt, ii, close = tt[ok], ii[ok], close[ok]
        if not len(tt):
            continue
        width = L["width"] * span[tt, ii]
        top, low = turning_points(close, P["turning"]["bandwidth"])
        found = []
        for side, touch, x in ((1, top, b.high), (-1, low, b.low)):
            price = snapped(np.log(windows(x, tt, ii, n, 0)), side > 0)
            for k, lo, hi in group(price, touch, width, close, side):
                found.append(np.column_stack([k, lo, hi, np.full(len(k), side)]))
        f = np.concatenate(found)
        k = f[:, 0].astype(int)
        now = close[k, -1]
        away = np.maximum(np.maximum(f[:, 1] - now, now - f[:, 2]), 0)
        order = np.lexsort((f[:, 1], away, k))
        f, k = f[order], k[order]
        rank = np.arange(len(k)) - np.searchsorted(k, k)
        s = rank < most
        at = (tt[k[s]], ii[k[s]], rank[s])
        out.low[at], out.high[at], out.side[at] = f[s, 1], f[s, 2], f[s, 3]
    return out


def level_signals(b: Bars, z: Zones) -> dict[str, np.ndarray]:
    """break: the close of t above the upper edge of a resistance of row t-1, the close of t-1 not
    above it, volume above the 50-session mean. rejection: the high of t reaches the zone from
    below, the close is back below it, the upper shadow is at least half of the range. bounce: the
    low of t reaches a support zone, the close of t-1 above it, the close of t above it, and t is a
    hammer or a bullish engulfing day."""
    low, high = (np.concatenate([np.full((1, *x.shape[1:]), np.nan), x[:-1]])
                 for x in (z.low, z.high))
    side = np.concatenate([np.zeros((1, *z.side.shape[1:]), dtype=np.int8), z.side[:-1]])
    with np.errstate(invalid="ignore", divide="ignore"):
        c, h, lo = (np.log(x)[:, :, None] for x in (b.close, b.high, b.low))
        c1 = lagged(np.log(b.close), 1)[:, :, None]
        busy = b.volume > L["break_volume"] * before(b.volume, CONFIG["volume_rule"]["usual"],
                                                     "mean")
        shadow = (b.high - np.maximum(b.open, b.close)
                  >= L["rejection_shadow"] * (b.high - b.low)) & (b.high > b.low)
        broke = ((side > 0) & (c > high) & (c1 <= high)).any(axis=2)
        turned = ((side > 0) & (c1 < low) & (h >= low) & (c < low)).any(axis=2)
        held = ((side < 0) & (c1 > high) & (lo <= high) & (c > high)).any(axis=2)
    return {"break": broke & busy, "rejection": turned & shadow,
            "bounce": held & (hammer_shape(b) | engulfing_shape(b))}


# ----------------------------------------------------------------------------- volume by price
def profile(b: Bars, use: np.ndarray, chunk: int = 50_000) -> np.ndarray:
    """Day x stock x buckets: the share of the volume of the last 20 sessions traded in each price
    bucket. Buckets are half a median daily range wide and centred on the close of t (bucket
    ``buckets``/2 starts at the close); a half-hour counts at the mean of its high, low and close;
    what lies outside is left out of the buckets but not of the total. Zero everywhere: not
    enough covered sessions."""
    n, m = F["sessions"], F["buckets"]
    out = np.zeros((*b.close.shape, m), dtype=np.float32)
    if b.h_close is None:
        return out
    span = median_range(b)
    enough = roll(b.covered.astype(float), n, "mean") >= F["covered"]
    with np.errstate(invalid="ignore", divide="ignore"):
        price = np.log((b.h_close + b.h_high + b.h_low) / 3)
    t, i = np.nonzero(use & enough & np.isfinite(b.close) & (span > 0))
    for a in range(0, len(t), chunk):
        tt, ii = t[a: a + chunk], i[a: a + chunk]
        p = windows(price, tt, ii, n, 0).reshape(len(tt), n * K)
        v = windows(b.h_volume, tt, ii, n, 0).reshape(len(tt), n * K).astype(float)
        v = np.where(np.isfinite(p), v, 0.0)
        now = np.log(b.close[tt, ii])[:, None]
        with np.errstate(invalid="ignore"):
            k = np.floor((p - now) / (F["width"] * span[tt, ii])[:, None]) + m // 2
        ok = np.isfinite(k) & (k >= 0) & (k < m)
        flat = (np.arange(len(tt))[:, None] * m + np.where(ok, k, 0)).astype(int)
        total = np.bincount(flat[ok], weights=v[ok], minlength=len(tt) * m).reshape(-1, m)
        whole = v.sum(axis=1, keepdims=True)
        out[tt, ii] = np.divide(total, whole, out=np.zeros_like(total), where=whole > 0)
    return out


def profile_signals(b: Bars, volume_at: np.ndarray) -> dict[str, np.ndarray]:
    """From the profile of row t-1 (centred on the close of t-1). The busiest zone: the run of
    buckets around the busiest one that hold at least half of its volume. leave_zone: the close of
    t-1 inside that zone, the close of t above it. air_above: the close of t lies above the busiest
    zone in a bucket that starts a gap of at least 3 thin buckets (under 20% of the peak) with a
    bucket that is not thin further up, and the close of t-1 was not in a thin bucket."""
    m, gap = F["buckets"], F["gap"]
    out = {k: np.zeros(b.close.shape, dtype=bool) for k in ("leave_zone", "air_above")}
    span = median_range(b)
    t, i = np.nonzero((volume_at[:-1] > 0).any(axis=2) & np.isfinite(b.close[1:]))
    t = t + 1
    v = volume_at[t - 1, i]
    peak = v.max(axis=1)
    busy = v >= F["zone"] * peak[:, None]
    thin = v < F["thin"] * peak[:, None]
    row, at = np.arange(len(t)), v.argmax(axis=1)
    top, bottom = at.copy(), at.copy()
    for _ in range(m):
        up = (top + 1 < m) & busy[row, np.minimum(top + 1, m - 1)]
        down = (bottom > 0) & busy[row, np.maximum(bottom - 1, 0)]
        if not (up.any() or down.any()):
            break
        top, bottom = top + up, bottom - down
    with np.errstate(invalid="ignore", divide="ignore"):
        step = np.log(b.close[t, i] / b.close[t - 1, i]) / (F["width"] * span[t - 1, i])
    now = np.where(np.isfinite(step), np.floor(step) + m // 2, -1).astype(int)
    was = m // 2                                            # the bucket the close of t-1 opens
    inside = (bottom <= was) & (was <= top)
    out["leave_zone"][t, i] = inside & (now > top)
    fits = (now > top) & (now + gap <= m) & (now > was) & ~thin[:, was]
    padded = np.concatenate([thin, np.zeros((len(t), gap), dtype=bool)], axis=1)
    air = np.ones(len(t), dtype=bool)
    for j in range(gap):
        air &= padded[row, np.clip(now, 0, m - 1) + j]
    last_full = np.where((~thin).any(axis=1), m - 1 - np.argmax(~thin[:, ::-1], axis=1), -1)
    out["air_above"][t, i] = fits & air & (last_full >= now + gap)
    return out


# ------------------------------------------------------------------------------ round numbers
def round_step(price: np.ndarray) -> np.ndarray:
    """The smallest step of the list that is at least 4% of the price."""
    steps = np.array(R["steps"], dtype=float)
    k = np.searchsorted(steps, np.nan_to_num(price) * R["least"])
    return steps[np.minimum(k, len(steps) - 1)]


def round_signals(b: Bars) -> dict[str, np.ndarray]:
    """The traded close of t at or above a multiple of the step (chosen at the close of t-1) that
    all five closes before were below. Days on which the traded price and the level moved
    differently (splits, large dividends) give no signal. With a volume surge, and without."""
    raw, raw1 = b.raw, lagged(b.raw, 1)
    step = round_step(raw1)
    with np.errstate(invalid="ignore", divide="ignore"):
        same = np.abs(raw / raw1 - b.close / lagged(b.close, 1)) <= R["same_basis"]
        same = roll(np.where(same, 1.0, 0.0), R["below"], "min") == 1
        level = np.floor(raw / step + 1e-9) * step
        crossed = same & (level > 0) & (before(raw, R["below"], "max") < level - 1e-9)
        usual = before(b.volume, CONFIG["volume_rule"]["usual"], "mean")
        surge = b.volume >= CONFIG["volume_rule"]["surge"] * usual
    known = np.isfinite(usual) & (usual > 0)
    return {"round_surge": crossed & surge & known, "round_quiet": crossed & ~surge & known}


def signals(b: Bars, z: Zones, volume_at: np.ndarray) -> dict[str, np.ndarray]:
    return {**level_signals(b, z), **profile_signals(b, volume_at), **round_signals(b)}
