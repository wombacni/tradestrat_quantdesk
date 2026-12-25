"""What the readers are given as plain numbers and what they are asked: the range and its exit, the
move after it, relative returns, the forming patterns, buyer and seller balance.

``Known`` tables on row t use data to the close of t. ``Asked`` tables look ahead by construction;
``reach`` says for each column how many sessions after t its last price lies, and the walk-forward
keeps every column out of a fit whose reach passes the fit's last allowed session.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import rankdata
from tests_x_rs_short_map import data as sister
from tests_x_rs_short_map import evaluate as ev
from tests_x_rs_short_map.measures import lagged

from .data import Bars, K, large_outcome
from .levels import median_range
from .patterns import roll
from .settings import CONFIG

N, E, B, FORM = CONFIG["numbers"], CONFIG["exit"], CONFIG["balance"], CONFIG["formation"]
HORIZONS = CONFIG["horizons"]
SEVEN = [*CONFIG["rules"]["shapes"], *CONFIG["rules"]["candles"]]      # tested one by one
SHAPES = [*SEVEN, *CONFIG["rules"]["library"]]
FORMING = [*SHAPES, "in_range"]
UP, DOWN, NONE = 0, 1, 2
RETURNS = [f"return_{h}" for h in HORIZONS]
MOVES = [f"move_{h}" for h in E["after"]]
FORMED = [f"{p}_{w}" for w in FORM["windows"] for p in FORMING]
COLUMNS = [*RETURNS, "exit", *MOVES, *FORMED]
REACH = np.array([*(h + 1 for h in HORIZONS), E["cap"], *(E["cap"] + h for h in E["after"]),
                  *(w for w in FORM["windows"] for _ in FORMING)])


def ranked(x: np.ndarray, use: np.ndarray) -> np.ndarray:
    """Rank among the day's used stocks, scaled to mean 0 and variance 1 (uniform); NaN else.
    Equal values share their mean rank: the column order (a stock's label) says nothing."""
    out = np.full(x.shape, np.nan, dtype=np.float32)
    for t in np.flatnonzero(use.any(axis=1)):
        cols = np.flatnonzero(use[t] & np.isfinite(x[t]))
        if len(cols) > 1:
            r = rankdata(x[t, cols])
            out[t, cols] = ((r - 0.5) / len(cols) - 0.5) * np.sqrt(12)
    return out


# ------------------------------------------------------------------------------------ the range
@dataclass
class Range:
    """``length``: sessions of the range, 0 where the stock is in none. ``top``, ``bottom``: the
    highest and lowest close of the range (of the last 10 sessions where there is none), frozen at
    the close of t."""

    length: np.ndarray
    top: np.ndarray
    bottom: np.ndarray


def in_range(b: Bars) -> Range:
    """A stock is in a range at the close of t if, for an N of 40, 30, 20, 15, 10 (the longest
    counts), the highest of its last N closes lies at most 2 median daily ranges (60 sessions to
    t, log) above the lowest."""
    c, span = CONFIG["range"], median_range(b)
    short = min(c["lengths"])
    length = np.zeros(b.close.shape, dtype=int)
    top, bottom = (roll(b.close, short, k).copy() for k in ("max", "min"))
    for n in sorted(c["lengths"]):                          # the longest one is written last
        hi, lo = roll(b.close, n, "max"), roll(b.close, n, "min")
        with np.errstate(invalid="ignore", divide="ignore"):
            ok = np.log(hi / lo) <= c["width"] * span
        length[ok], top[ok], bottom[ok] = n, hi[ok], lo[ok]
    return Range(length, top, bottom)


def exits(level: np.ndarray, r: Range, last: np.ndarray | None = None
          ) -> tuple[np.ndarray, np.ndarray]:
    """(class, sessions to the exit). The exit is the first close after t outside the band that
    was frozen at the close of t: UP above its top, DOWN below its bottom, NONE if there is none in
    21 sessions. NaN where fewer than 21 sessions follow, even if an exit came earlier.
    ``last``: per stock the row of its last trade. After it there is no exit: a stock that stops
    trading within the 21 sessions without having left the band has no answer."""
    n, cap = len(level), E["cap"]
    kind = np.full(level.shape, float(NONE))
    left = np.full(level.shape, n) if last is None else last[None, :] - np.arange(n)[:, None]
    when = np.zeros(level.shape, dtype=int)
    for k in range(min(cap, n - 1), 0, -1):                 # the earliest is written last
        with np.errstate(invalid="ignore"):
            up = (level[k:] > r.top[: n - k]) & (left[: n - k] >= k)
            down = (level[k:] < r.bottom[: n - k]) & (left[: n - k] >= k)
        kind[: n - k][up], kind[: n - k][down] = UP, DOWN
        when[: n - k][up | down] = k
    known = np.isfinite(r.top) & ((left >= cap) | (when > 0))
    known[max(0, n - cap):] = False
    return np.where(known, kind, np.nan), when


def after_exit(level: np.ndarray, when: np.ndarray, kind: np.ndarray, sessions: int) -> np.ndarray:
    """Return from the close of the exit day over the next ``sessions``; NaN without an exit."""
    t, i = np.nonzero((when > 0) & np.isfinite(kind))
    s = t + when[t, i]
    ok = s + sessions < len(level)
    t, i, s = t[ok], i[ok], s[ok]
    out = np.full(level.shape, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        out[t, i] = level[s + sessions, i] / level[s, i] - 1
    return out


def formed(hit: np.ndarray, window: int) -> np.ndarray:
    """1 if the signal fires on one of the sessions t+1 .. t+window, 0 if not, NaN where those
    sessions are not all there."""
    n = len(hit)
    total = np.concatenate([np.zeros((1, hit.shape[1])), np.cumsum(hit, axis=0)])
    out = np.full(hit.shape, np.nan)
    if n > window:
        out[: n - window] = total[window + 1:] - total[1: n - window + 1] > 0
    return out


# ------------------------------------------------------------------------------------- balance
def balance(b: Bars) -> dict[str, np.ndarray]:
    """Per session, from its half-hours, -1 to 1, 0 where not covered. up_down: volume of rising
    minus falling half-hours over their sum. place: volume-weighted place of the close inside each
    half-hour's range. late: up_down of the last two half-hours of the session."""
    zero = np.zeros(b.close.shape)
    if b.h_close is None:
        return {"up_down": zero, "place": zero, "late": zero}
    c, v = b.h_close.astype(float), b.h_volume.astype(float)
    last = np.concatenate([b.h_first[:, :, None], c[:, :, :-1]], axis=2)
    with np.errstate(invalid="ignore", divide="ignore"):
        sign = np.nan_to_num(np.sign(c - last))
        span = b.h_high.astype(float) - b.h_low
        place = np.nan_to_num(np.where(span > 0, (2 * c - b.h_high - b.h_low) / span, 0.0))

        def share(x, w):
            return np.nan_to_num(np.where(w.sum(2) > 0, (x * w).sum(2) / w.sum(2), 0.0))

        traded = (v > 0).any(axis=1)                        # early closes: the day's last half-hour
        end = np.where(traded.any(axis=1), K - np.argmax(traded[:, ::-1], axis=1), K)
        k = np.arange(K)[None, :]
        late = ((k < end[:, None]) & (k >= end[:, None] - B["late"]))[:, None, :]
        return {"up_down": share(sign, v), "place": share(place, v), "late": share(sign, v * late)}


# ------------------------------------------------------------------------------------- numbers
NUMBERS, MORE = 6, 12                                       # columns of the two tables below


def returns_to(b: Bars, n: int) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        return b.close / lagged(b.close, n) - 1


def own_volatility(b: Bars) -> np.ndarray:
    return roll(returns_to(b, 1), N["volatility"], "std", N["volatility"] * 2 // 3)


def plain_numbers(b: Bars, use: np.ndarray) -> np.ndarray:
    """Day x stock x 6, ranked within the day, missing = 0: returns over 5, 21 and 60 sessions,
    volume of 5 sessions over 60, volatility, distance to the 60-session high."""
    with np.errstate(invalid="ignore", divide="ignore"):
        raw = [*(returns_to(b, n) for n in N["returns"]),
               roll(b.volume, N["volume"][0], "mean") / roll(b.volume, N["volume"][1], "mean", 40),
               own_volatility(b), b.close / roll(b.high, N["high"], "max", 40)]
    return np.nan_to_num(np.stack([ranked(x, use) for x in raw], axis=2))


def range_numbers(b: Bars, r: Range, span: np.ndarray, bal: dict, volume_at: np.ndarray,
                  use: np.ndarray) -> np.ndarray:
    """The plain numbers of the baseline E0 beyond those of L0: place of the close in the band,
    its width in median daily ranges, its length, the return over the 21 sessions into the band's
    last ten, the three balances (mean of 10 sessions, and against the 10 before), and how far the
    20-session volume lies above or below the close."""
    w = B["window"]
    with np.errstate(invalid="ignore", divide="ignore"):
        place = (b.close - r.bottom) / (r.top - r.bottom) - 0.5
        into = lagged(b.close, 10) / lagged(b.close, 31) - 1
        raw = [np.log(r.top / r.bottom) / span, into]
    for x in bal.values():
        mean = roll(x, w, "mean")
        raw += [mean, mean - lagged(mean, w)]
    m = volume_at.shape[2]
    raw.append(volume_at @ (np.arange(m) - m / 2 + 0.5))
    out = [np.nan_to_num(place) * 2, r.length / 20 - 1, (r.length > 0) * 1.0,
           *(ranked(x, use) for x in raw)]
    return np.nan_to_num(np.stack(out, axis=2)).astype(np.float32)


# --------------------------------------------------------------------------------- the targets
def outcomes(panel: sister.Panel) -> tuple[np.ndarray, dict]:
    """(the holder's level, {H: return from the close of t+1 over H sessions})."""
    level = ev.valued(panel)
    return level, {h: ev.forward(panel, level, h) for h in HORIZONS}


def asked(f: dict, use: np.ndarray, level: np.ndarray, r: Range, hits: dict,
          last: np.ndarray | None = None) -> np.ndarray:
    """Day x stock x COLUMNS, NaN where a question has no answer or the stock is not used."""
    out = np.full((*use.shape, len(COLUMNS)), np.nan, dtype=np.float32)
    put = {c: k for k, c in enumerate(COLUMNS)}
    for h in HORIZONS:
        out[:, :, put[f"return_{h}"]] = ranked(f[h], use)
    kind, when = exits(level, r, last)
    out[:, :, put["exit"]] = np.where(use, kind, np.nan)
    for h in E["after"]:
        out[:, :, put[f"move_{h}"]] = ranked(after_exit(level, when, kind, h), use)
    inside = r.length > 0
    for w in FORM["windows"]:
        for p in SHAPES:
            out[:, :, put[f"{p}_{w}"]] = np.where(use, formed(hits[p], w), np.nan)
        # a stock already in a range is not asked whether one will form
        out[:, :, put[f"in_range_{w}"]] = np.where(use & ~inside, formed(inside, w), np.nan)
    return out


def asked_large(b: Bars, use: np.ndarray) -> np.ndarray:
    """The pre-training set is asked for the relative returns only."""
    return np.stack([ranked(large_outcome(b, h), use) for h in HORIZONS], axis=2)
