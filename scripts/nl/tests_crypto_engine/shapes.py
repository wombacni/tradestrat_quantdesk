"""The parent's patterns with percent thresholds in units of the coin's own bar range.

The plan multiplies the logarithm of every percent threshold by k = u / u0 (u: the coin's median bar
range of 60 bars to t-1, u0: that of the made-up stocks the thresholds were set on). That is the
same as reading the parent's rule on a chart stretched by 1/k about the close of t:

    x'  =  close(t) * (x / close(t)) ^ (1 / k)

So the parent's own functions decide on stretched windows. Rules without a percent threshold (base,
candles, volume surge, levels) are the parent's functions as they are. The stretch is another one at
every t, therefore the parent's loops over candidate bars are repeated here; ``test_shapes`` checks
each hit against the parent's detector on the whole chart stretched for that one bar.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
from tests_chart_patterns import library as lib
from tests_chart_patterns import patterns as pt
from tests_chart_patterns import targets as tg
from tests_chart_patterns.data import Bars
from tests_chart_patterns.levels import L, Zones, median_range
from tests_chart_patterns.settings import CONFIG as PARENT

from .settings import CONFIG

P, LIB = pt.P, lib.C
SHAPES = [k for k in tg.SHAPES if k not in CONFIG["dropped"]]           # 34
AHEAD = PARENT["exit"]["cap"]


def stretch(b: Bars, u0: float | None = None) -> np.ndarray:
    """k on every bar; NaN while the usual range is not known (no pattern then)."""
    k = pt.lagged(median_range(b), 1) / (u0 or CONFIG["u0"])
    return np.where(k > 0, k, np.nan)


class Reader:
    """Stretched windows of candidate bars. ``where``: the bars that are looked at at all."""

    def __init__(self, b: Bars, k: np.ndarray, where: np.ndarray | None = None):
        self.b, self.k = b, k
        self.ok = np.isfinite(k) if where is None else np.isfinite(k) & where

    def above(self, high_of: int, history: int) -> tuple[np.ndarray, np.ndarray]:
        t, i = pt.breakouts(self.b, high_of, history)
        keep = self.ok[t, i]
        return t[keep], i[keep]

    def of(self, x: np.ndarray, t, i, now, k) -> np.ndarray:
        """Prices ``x`` (rows of the candidates (t, i)) on the stretched chart."""
        shape = (-1,) + (1,) * (x.ndim - 1)
        now, k = now.reshape(shape), k.reshape(shape)
        with np.errstate(invalid="ignore", divide="ignore"):
            return now * np.exp(np.log(x / now) / k)

    def window(self, name: str, t, i, n: int, last: int = 1, at=None) -> np.ndarray:
        """``n`` bars that end ``last`` bars before ``at`` (default t), stretched about t."""
        at = t if at is None else at
        return self.of(pt.windows(getattr(self.b, name), at, i, n, last), t, i,
                       self.b.close[t, i].astype(float), self.k[t, i])


def flag(r: Reader, body_shape: str = "flag") -> np.ndarray:
    """``patterns.flag`` on the stretched chart (the pole against its own volatility is free of
    the stretch: both sides of that condition scale alike)."""
    b, c, pole = r.b, P["flag"], P["flag"]["pole"]
    vol = pt.roll(np.log(b.close / pt.lagged(b.close, 1)), P["usual_volatility"], "std", 50)
    t, i = r.above(c["shortest"], c["longest"] + pole + 52)
    out, n = np.zeros(b.close.shape, dtype=bool), c["longest"] + 1
    if not len(t):
        return out
    high = pt.windows(b.high, t, i, n)
    ok = np.isfinite(high).all(axis=1)
    t, i, high = t[ok], i[ok], high[ok]
    since = n - 1 - np.argmax(high, axis=1)
    for m in range(c["shortest"], c["longest"] + 1):
        j = np.flatnonzero(since == m)
        if not len(j):
            continue
        tt, ii, p = t[j], i[j], t[j] - 1 - m
        top = r.window("high", tt, ii, 1, 0, p)[:, 0]
        foot = r.window("low", tt, ii, pole, 1, p).min(axis=1)
        body = np.log(r.window("close", tt, ii, m))
        x = np.arange(m) - (m - 1) / 2
        highs, lows = r.window("high", tt, ii, m), r.window("low", tt, ii, m)
        low = lows.min(axis=1)
        leans = body @ x <= 0 if body_shape == "flag" else (highs @ x < 0) & (lows @ x > 0)
        with np.errstate(invalid="ignore", divide="ignore"):
            rise = np.log(top / foot) * r.k[tt, ii]
            good = ((top / foot - 1 >= c["advance"])
                    & (rise >= c["sigmas"] * vol[p - pole, ii] * np.sqrt(pole))
                    & ((top - low) / (top - foot) <= c["give_back"]) & leans
                    & (b.close[tt, ii] > pt.windows(b.high, tt, ii, m).max(axis=1)))
        out[tt[good], ii[good]] = True
    return out


def cup(r: Reader) -> np.ndarray:
    """``patterns.cup``: ``is_cup`` decides on the stretched window."""
    b, c = r.b, P["cup"]
    short, long_ = c["handle"]
    n = c["before"] + c["longest"] + long_ + 1
    out = np.zeros(b.close.shape, dtype=bool)
    t, i = r.above(short, n)
    if not len(t):
        return out
    high = pt.windows(b.high, t, i, long_ + 1)
    since = long_ - np.argmax(np.nan_to_num(high, nan=-1), axis=1)
    j = np.flatnonzero((since >= short) & np.isfinite(high).all(axis=1))
    span = c["longest"] - c["shortest"] + 1
    for m in range(short, long_ + 1):
        own = j[since[j] == m]
        if not len(own):
            continue
        tt, ii = t[own], i[own]
        right = b.high[tt - 1 - m, ii]
        left = pt.windows(b.high, tt - 1 - m, ii, span, c["shortest"]).max(axis=1)
        upper = pt.windows(b.high, tt, ii, m).max(axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            good = (np.abs(np.log(left / right)) <= c["rims"] * r.k[tt, ii]) & (
                b.close[tt, ii] > upper)
        tt, ii = tt[good], ii[good]
        if len(tt):
            h, lo, cl = (r.window(x, tt, ii, n) for x in ("high", "low", "close"))
            for a in np.flatnonzero(np.isfinite(cl).all(axis=1)):
                out[tt[a], ii[a]] = pt.is_cup(h[a], lo[a], cl[a], n - 1 - m) is not None
    return out


def _turning(r: Reader, least: int):
    """(t, i, stretched high, low, close, maxima, minima, close of t) of the candidate bars."""
    n, width = P["turning"]["window"], P["turning"]["bandwidth"]
    t, i = r.above(3, n)
    for part in np.array_split(np.arange(len(t)), max(1, len(t) // 20_000)):
        tt, ii = t[part], i[part]
        close = r.window("close", tt, ii, n)
        good = np.isfinite(close).all(axis=1)
        tt, ii, close = tt[good], ii[good], close[good]
        maxima, minima = pt.turning_points(np.log(close), width)
        some = minima.sum(axis=1) >= least
        tt, ii, close, maxima, minima = (x[some] for x in (tt, ii, close, maxima, minima))
        yield (tt, ii, r.window("high", tt, ii, n), r.window("low", tt, ii, n), close, maxima,
               minima, r.b.close[tt, ii].astype(float))


def by_turning_points(r: Reader) -> dict[str, np.ndarray]:
    """``patterns.by_turning_points`` and ``library.lows_in_threes`` in one pass."""
    names = ("double_bottom", "triangle", "triple_bottom", "inverse_head_shoulders")
    out = {k: np.zeros(r.b.close.shape, dtype=bool) for k in names}
    late = P["triangle"]["span"][0]
    for tt, ii, high, low, close, maxima, minima, now in _turning(r, 2):
        three = minima.sum(axis=1) >= 3
        fell = (low / np.maximum.accumulate(high, axis=1)).min(axis=1) <= 0.9 + 1e-9
        edge = now > high[:, -late:].max(axis=1)
        for a in range(len(tt)):
            w = high[a], low[a], close[a]
            if fell[a] and pt.is_double_bottom(*w, minima[a], now[a]):
                out["double_bottom"][tt[a], ii[a]] = True
            if edge[a] and pt.is_triangle(*w, maxima[a], minima[a], now[a]):
                out["triangle"][tt[a], ii[a]] = True
            if fell[a] and three[a]:
                if lib.is_triple_bottom(*w, minima[a], now[a]):
                    out["triple_bottom"][tt[a], ii[a]] = True
                if lib.is_inverse_head_shoulders(*w, minima[a], now[a]):
                    out["inverse_head_shoulders"][tt[a], ii[a]] = True
    return out


def rounding_bottom(r: Reader) -> np.ndarray:
    """``library.rounding_bottom``: the fit is free of the stretch, the depth is not."""
    b, c = r.b, LIB["rounding_bottom"]
    out = np.zeros(b.close.shape, dtype=bool)
    for n in c["lengths"]:
        t, i = r.above(n, n + 1)
        if not len(t):
            continue
        with np.errstate(invalid="ignore", divide="ignore"):
            y = np.log(pt.windows(b.close, t, i, n))
        ok = np.isfinite(y).all(axis=1)
        t, i, y = t[ok], i[ok], y[ok]
        if not len(t):
            continue
        x = np.linspace(-1, 1, n)
        basis = np.column_stack([np.ones(n), x, x * x])
        w = y @ np.linalg.pinv(basis).T
        rest = ((y - w @ basis.T) ** 2).sum(axis=1)
        whole = ((y - y.mean(axis=1, keepdims=True)) ** 2).sum(axis=1)
        rim = r.window("high", t, i, n)[:, : n // 3].max(axis=1)
        depth = 1 - r.window("low", t, i, n).min(axis=1) / rim
        with np.errstate(invalid="ignore", divide="ignore"):
            vertex = (-w[:, 1] / (2 * w[:, 2]) + 1) / 2
            good = ((w[:, 2] > 0) & (rest <= (1 - c["fit"]) * whole)
                    & (vertex >= c["vertex"][0]) & (vertex <= c["vertex"][1])
                    & (depth >= c["depth"][0]) & (depth <= c["depth"][1]))
        out[t[good], i[good]] = True
    return out


def bands(r: Reader) -> dict[str, np.ndarray]:
    """``library.bands``: only the largest width is a percent threshold."""
    b, c = r.b, LIB["bands"]
    out = {k: np.zeros(b.close.shape, dtype=bool) for k in lib.BANDS}
    usual = pt.usual_range(b)
    for n in c["lengths"]:
        t, i = r.above(1, n + 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            high = np.log(pt.windows(b.high, t, i, n))
            low = np.log(pt.windows(b.low, t, i, n))
        ok = np.isfinite(high).all(axis=1) & np.isfinite(low).all(axis=1)
        # the lines rest on the extremes: a window much wider than allowed cannot fit
        t, i, high, low = t[ok], i[ok], high[ok], low[ok]
        if not len(t):
            continue
        (u0, us), (l0, ls) = lib.edge(high, True), lib.edge(low, False)
        begin, end = u0 - l0, (u0 - l0) + (us - ls) * (n - 1)
        width, up, lo = (begin + end) / 2, us * (n - 1), ls * (n - 1)
        middle = (us + ls) / 2 * (n - 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            good = ((np.log(b.close[t, i]) > u0 + us * n) & (end + us - ls > 0)
                    & (width >= c["least_width"] * usual[t, i])
                    & (width <= c["most_width"] * r.k[t, i]))
            shrink, flat = end / begin, c["flat"] * width
            kinds = {
                "rectangle": (np.abs(up) <= flat) & (np.abs(lo) <= flat),
                "symmetrical_triangle": (up < 0) & (lo > 0) & (shrink <= c["shrinks"]),
                "falling_wedge": (up < 0) & (lo < 0) & (shrink <= c["shrinks"]),
                "channel_down": ((up < 0) & (lo < 0) & (shrink >= c["parallel"][0])
                                 & (shrink <= c["parallel"][1]) & (-middle >= c["tilt"] * width))}
        j = np.flatnonzero(good & np.logical_or.reduce(list(kinds.values())))
        if not len(j):
            continue
        near = c["touch"] * width[j]
        above = lib.touches(high[j], u0[j], us[j], near, c["apart"])
        below = lib.touches(low[j], l0[j], ls[j], near, c["apart"])
        held = (above[0] >= c["touches"]) & (below[0] >= c["touches"]) \
            & (above[0] + below[0] >= c["together"])
        for name, kind in kinds.items():
            own = held & kind[j]
            out[name][t[j[own]], i[j[own]]] = True
    return out


# ------------------------------------------------------------------------- candles after a move
def fell(ratio: np.ndarray, k: np.ndarray, share: float) -> np.ndarray:
    """A fall of ``share`` (a positive number) in stretched units."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.log(ratio) <= k * np.log(1 - share)


def after_decline(b: Bars, k: np.ndarray, days: int) -> np.ndarray:
    c = P["decline"]
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = pt.lagged(b.close, 1) / pt.before(b.close, c["window"], "max")
        low = pt.roll(b.low, days, "min") <= pt.roll(b.low, c["lowest_of"], "min")
    return fell(ratio, k, c["fall"]) & low


def morning_star(b: Bars, k: np.ndarray) -> np.ndarray:
    c = LIB["morning_star"]
    o2, c2, o1, c1 = (pt.lagged(x, n) for x, n in ((b.open, 2), (b.close, 2), (b.open, 1),
                                                   (b.close, 1)))
    middle = (o2 + c2) / 2
    with np.errstate(invalid="ignore", divide="ignore"):
        return ((np.log(o2 / c2) >= c["body"] * pt.usual_range(b))
                & (np.abs(o1 - c1) <= c["small"] * (o2 - c2)) & (np.maximum(o1, c1) <= middle)
                & (b.close > b.open) & (b.close > middle) & after_decline(b, k, 3))


def three_soldiers(b: Bars, k: np.ndarray) -> np.ndarray:
    """The parent's rule asks for three bodies and an earlier fall; the bodies alone come from it
    with its fall switched off, so only the fall is written here."""
    c = LIB["three_soldiers"]
    with np.errstate(invalid="ignore", divide="ignore"):
        good = ((np.log(b.close / b.open) >= c["body"] * pt.usual_range(b))
                & (b.high - b.close <= c["close_at"] * (b.high - b.low)))
        o1, c1 = pt.lagged(b.open, 1), pt.lagged(b.close, 1)
        follows = (b.open >= o1) & (b.open <= c1) & (b.close > c1)
        ratio = pt.lagged(b.close / pt.roll(b.close, c["window"], "max"), 3)

    def ago(x, n):
        y = np.zeros(x.shape, dtype=bool)
        y[n:] = x[:-n]
        return y
    return good & ago(good, 1) & ago(good, 2) & follows & ago(follows, 1) & fell(ratio, k,
                                                                                c["fall"])


def selling_climax(b: Bars, k: np.ndarray) -> np.ndarray:
    c = LIB["selling_climax"]
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = b.low / pt.before(b.close, c["window"], "max")
        return ((b.low <= pt.roll(b.low, c["window"], "min")) & fell(ratio, k, c["fall"])
                & (pt.daily_range(b) >= c["range"] * pt.usual_range(b))
                & (b.volume >= c["surge"] * lib.usual_volume(b))
                & (b.close >= (b.high + b.low) / 2))


# ------------------------------------------------------------------------------------ together
def bullish(b: Bars, k: np.ndarray, where: np.ndarray | None) -> dict[str, np.ndarray]:
    r = Reader(b, k, where)
    return {"flag": flag(r), "pennant": flag(r, "pennant"), **by_turning_points(r), **bands(r),
            "hammer": pt.hammer_shape(b) & after_decline(b, k, 1),
            "engulfing": pt.engulfing_shape(b) & after_decline(b, k, 2),
            "morning_star": morning_star(b, k), "selling_climax": selling_climax(b, k)}


def detect(b: Bars, k: np.ndarray | None = None, where: np.ndarray | None = None
           ) -> dict[str, np.ndarray]:
    """Every pattern of the plan, bars x coins, True on the signal bar."""
    k = stretch(b) if k is None else k
    up, below = bullish(b, k, where), bullish(lib.inverted(b), k, where)
    r = Reader(b, k, where)
    out = {**up, "base": pt.base(b), "cup": cup(r), "rounding_bottom": rounding_bottom(r),
           "three_soldiers": three_soldiers(b, k), "quiet_surge": lib.quiet_surge(b),
           **lib.small_candles(b), **{n: below[v] for n, v in lib.TWINS.items()}}
    out = {n: out[n] for n in SHAPES}
    return out if where is None else {n: v & where for n, v in out.items()}


def _part(job) -> dict:
    with np.errstate(all="ignore"):
        return detect(*job)


def one_by_one(b: Bars, where: np.ndarray, processes: int = 1, size: int = 24) -> dict:
    """``detect`` in blocks of coins, on the bars near an eligible one: labels look ``AHEAD`` bars
    forward, records as far back."""
    near = spread(where, AHEAD + 1)
    jobs, parts = [], [np.arange(a, min(a + size, b.close.shape[1])) for a in range(
        0, b.close.shape[1], size)]
    for p in parts:
        jobs.append((Bars(b.days, *(getattr(b, x)[:, p] for x in ("open", "high", "low", "close",
                                                                  "volume", "raw"))), None,
                     near[:, p]))
    if processes > 1:
        with ProcessPoolExecutor(processes) as pool:
            got = list(pool.map(_part, jobs))
    else:
        got = [_part(j) for j in jobs]
    return {n: np.concatenate([g[n] for g in got], axis=1) for n in SHAPES}


def spread(mask: np.ndarray, n: int) -> np.ndarray:
    """The mask with ``n`` rows more on both sides of every True."""
    c = np.vstack([np.zeros((1, mask.shape[1]), dtype=np.int32), np.cumsum(mask, axis=0,
                                                                           dtype=np.int32)])
    row = np.arange(len(mask))
    return c[np.minimum(row + n + 1, len(mask))] - c[np.maximum(row - n, 0)] > 0


# -------------------------------------------------------------------------- a level that breaks
def break_down(b: Bars, z: Zones) -> np.ndarray:
    """The mirror of the parent's ``break``: the close of t below the lower edge of a support of
    row t-1, the close of t-1 not below it, volume above the 50-bar mean."""
    low = np.concatenate([np.full((1, *z.low.shape[1:]), np.nan, z.low.dtype), z.low[:-1]])
    side = np.concatenate([np.zeros((1, *z.side.shape[1:]), dtype=np.int8), z.side[:-1]])
    with np.errstate(invalid="ignore", divide="ignore"):
        c, c1 = np.log(b.close)[:, :, None], pt.lagged(np.log(b.close), 1)[:, :, None]
        busy = b.volume > L["break_volume"] * pt.before(
            b.volume, PARENT["volume_rule"]["usual"], "mean")
        return ((side < 0) & (c < low) & (c1 >= low)).any(axis=2) & busy


# ------------------------------------------------------------------------------ anchor points
BACK = 400                                                  # bars no pattern reaches beyond


def stretched(b: Bars, t: int, i: int, k: float, back: int = BACK) -> Bars:
    """The last bars of one coin to t on the chart stretched for t: here the parent's rules hold as
    written."""
    now, rows = float(b.close[t, i]), slice(max(0, t - back), t + 1)

    def f(x):
        with np.errstate(invalid="ignore", divide="ignore"):
            return now * np.exp(np.log(x[rows, i: i + 1].astype(float) / now) / k)
    return Bars(b.days[rows], f(b.open), f(b.high), f(b.low), f(b.close),
                b.volume[rows, i: i + 1], f(b.raw))


def anchors(b: Bars, name: str, t: int, i: int, k: float) -> dict[str, int]:
    """The bars that define a signal of ``name`` in coin i on bar t (row numbers)."""
    where, one = lib if name in PARENT["rules"]["library"] else pt, stretched(b, t, i, k)
    last = len(one.close) - 1
    return {w: v + t - last for w, v in where.anchors(one, name, last, 0).items()}
