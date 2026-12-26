"""Volume at price: a coin's dollar volume of a window, spread between each bar's low and high, in
buckets of the log price; nodes are its local peaks. Used by the map (B5, geometry), and by the
models (distance to the nearest node).

One call handles one UTC day for many coins: for each of the day's 24 hours the profile of the
window that ends there. The bucket width is fixed at the midnight before.
"""

from __future__ import annotations

import numpy as np

MARGIN = 20                              # buckets: five median ranges


def day_profiles(high: np.ndarray, low: np.ndarray, quote: np.ndarray, width: np.ndarray,
                 window: int, per_hour: int = 1, most: int = 200
                 ) -> tuple[np.ndarray, np.ndarray]:
    """``high``, ``low``, ``quote``: bars x coin, (window + 24 hours) bars; the profile of hour h
    (0 to 24) covers the ``window`` bars before its end. Returns (hour x coin x bucket volumes, log
    price at the lower edge of bucket 0 per coin). The grid of buckets is laid out at midnight, from
    the window that has ended, with ``MARGIN`` buckets of room on both sides; what trades outside
    goes to the outermost buckets, which are never nodes. A range of more than ``most`` buckets is
    cut around the newest prices."""
    with np.errstate(invalid="ignore", divide="ignore"):
        lo, hi = np.log(low), np.log(high)
    none = ~(np.isfinite(lo) & np.isfinite(hi))
    lo, hi = np.where(none, np.nan, lo), np.where(none, np.nan, hi)
    seen = slice(0, window)
    empty = none[seen].all(axis=0)
    lo[0, empty], hi[0, empty] = 0.0, 0.0                    # no trade in the window: no profile
    none[0, empty] = False
    floor, top = np.nanmin(lo[seen], axis=0), np.nanmax(hi[seen], axis=0)
    start = np.floor(floor / width) * width - MARGIN * width
    need = np.ceil((top - start) / width) + MARGIN
    n = int(min(max(need.max(), 5), most))
    wide = need > n
    if wide.any():
        recent = np.where(none[seen], np.nan, hi[seen])[-window // 4:]
        some = np.isfinite(recent).any(axis=0)
        last = np.where(some, np.nanmax(np.where(some, recent, 0.0), axis=0), top)
        start = np.where(wide, np.floor(last / width) * width - (n // 2) * width, start)
    a = ((np.nan_to_num(lo) - start) / width).astype(np.float32)
    b = ((np.nan_to_num(hi) - start) / width).astype(np.float32)
    v = np.where(none, 0.0, quote).astype(np.float32)
    # share of the bar below each inner edge, times its volume; the bars of an hour are summed first
    slope = 1 / np.maximum(b - a, 1e-6)
    hours, rest, back = len(v) // per_hour, v.shape[1], window // per_hour
    cum = np.zeros((hours, rest, n + 1), dtype=np.float32)
    for k in range(1, n):
        part = np.clip((k - a) * slope, 0, 1) * v
        cum[:, :, k] = part if per_hour == 1 else part.reshape(hours, per_hour, rest).sum(axis=1)
    cum[:, :, n] = v if per_hour == 1 else v.reshape(hours, per_hour, rest).sum(axis=1)
    # the window rolls through the day: what it held at midnight, plus new hours, less old ones
    out = np.empty((hours - back + 1, rest, n + 1))
    out[0] = cum[:back].sum(axis=0)
    out[1:] = out[0] + np.cumsum(cum[back:] - cum[: hours - back], axis=0, dtype=np.float64)
    return np.maximum(np.diff(out, axis=2), 0.0).astype(np.float32), start


def nodes(profile: np.ndarray, factor: float = 1.5, smooth: int = 3) -> np.ndarray:
    """Marks the buckets that are nodes: local peaks of the profile smoothed over three buckets, at
    least ``factor`` times the median of the buckets with volume."""
    p = profile
    pad = np.concatenate([p[..., :1] * 0, p, p[..., :1] * 0], axis=-1)
    if smooth != 3:
        raise ValueError("the plan smooths over three buckets")
    s = (pad[..., :-2] + pad[..., 1:-1] + pad[..., 2:]) / 3
    filled = np.where(p > 0, s, np.nan)
    some = np.isfinite(filled).any(axis=-1)
    mid = np.full(p.shape[:-1], np.inf)
    if some.any():
        mid[some] = _median(filled[some])
    up = np.concatenate([np.ones_like(s[..., :1], dtype=bool), s[..., 1:] > s[..., :-1]], axis=-1)
    down = np.concatenate([s[..., :-1] >= s[..., 1:], np.ones_like(s[..., :1], dtype=bool)],
                          axis=-1)
    out = up & down & (s >= factor * mid[..., None]) & (p > 0)
    out[..., 0] = out[..., -1] = False                      # they hold what lies outside the grid
    return out


def _median(x: np.ndarray) -> np.ndarray:
    """Median of the finite values of each row (nanmedian, without its row-by-row loop)."""
    s = np.sort(np.where(np.isfinite(x), x, np.inf), axis=1)
    n = np.isfinite(x).sum(axis=1)
    r = np.arange(len(x))
    return (s[r, (n - 1) // 2] + s[r, n // 2]) / 2


def centres(start: np.ndarray, width: np.ndarray, n: int) -> np.ndarray:
    """Log price at the middle of every bucket: coin x bucket."""
    return start[:, None] + (np.arange(n) + 0.5)[None, :] * width[:, None]
