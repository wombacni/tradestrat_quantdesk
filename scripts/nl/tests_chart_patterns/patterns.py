"""Part R: the hand-written patterns, exactly.

Every table is day x stock and True on the signal day t: the close of t is above the upper edge of
a pattern whose body ends at t-1. Row t uses data to the close of t only. Windows with a missing
bar inside the body hold no pattern. Thresholds: ``config/research/chart_patterns.yaml``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_x_rs_short_map.measures import lagged

from .data import Bars
from .settings import CONFIG

P, VOLUME, CANDLE = CONFIG["patterns"], CONFIG["volume_rule"], CONFIG["candle_rule"]


# ----------------------------------------------------------------------------------- helpers
def roll(x: np.ndarray, n: int, what: str, least: int | None = None) -> np.ndarray:
    return getattr(pd.DataFrame(x).rolling(n, min_periods=least or n), what)().to_numpy()


def before(x: np.ndarray, n: int, what: str, least: int | None = None) -> np.ndarray:
    """The rolling figure of the n sessions that end at t-1."""
    return lagged(roll(x, n, what, least), 1)


def daily_range(b: Bars) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.log(b.high / b.low)


def usual_range(b: Bars) -> np.ndarray:
    return before(daily_range(b), P["usual_range"], "mean")


def smoother(n: int, bandwidth: float) -> np.ndarray:
    """Kernel regression on the session number: row k holds the weights of the smoothed value k.
    The window ends on the last known session, so its right end leans on earlier sessions only."""
    k = np.arange(n)
    w = np.exp(-0.5 * ((k[:, None] - k[None, :]) / bandwidth) ** 2)
    return w / w.sum(axis=1, keepdims=True)


def turning_points(log_close: np.ndarray, bandwidth: float) -> tuple[np.ndarray, np.ndarray]:
    """(maxima, minima): bool, window x session, of the smoothed series. The first and the last
    session are never turning points."""
    s = log_close @ smoother(log_close.shape[1], bandwidth).T
    d = np.diff(s, axis=1)
    top, low = np.zeros(s.shape, dtype=bool), np.zeros(s.shape, dtype=bool)
    with np.errstate(invalid="ignore"):
        top[:, 1:-1] = (d[:, :-1] > 0) & (d[:, 1:] <= 0)
        low[:, 1:-1] = (d[:, :-1] < 0) & (d[:, 1:] >= 0)
    return top, low


def snapped(x: np.ndarray, top: bool) -> np.ndarray:
    """The highest (lowest) raw value within ``snap`` sessions of each session of the window."""
    out = x.copy()
    pick = np.fmax if top else np.fmin
    for s in range(1, P["turning"]["snap"] + 1):
        out[:, s:] = pick(out[:, s:], x[:, :-s])
        out[:, :-s] = pick(out[:, :-s], x[:, s:])
    return out


def windows(x: np.ndarray, t: np.ndarray, i: np.ndarray, n: int, last: int = 1) -> np.ndarray:
    """Rows x n: the sessions t-last-n+1 .. t-last of stock i."""
    return x[t[:, None] + np.arange(-n - last + 1, -last + 1)[None, :], i[:, None]]


def breakouts(b: Bars, high_of: int, history: int) -> tuple[np.ndarray, np.ndarray]:
    """(t, i) where the close is above every high of the ``high_of`` sessions before."""
    with np.errstate(invalid="ignore"):
        hit = b.close > before(b.high, high_of, "max")
    hit[:history] = False
    return np.nonzero(hit)


def cooled(hit: np.ndarray, quiet: int | None = None) -> np.ndarray:
    """A signal counts only if the same rule gave none in that stock in the ``quiet`` sessions
    before (counted signals only)."""
    quiet = P["cool_down"] if quiet is None else quiet
    out = np.zeros(hit.shape, dtype=bool)
    last = np.full(hit.shape[1], -quiet - 1)
    for t in np.flatnonzero(hit.any(axis=1)):
        ok = hit[t] & (t - last > quiet)
        out[t] = ok
        last[ok] = t
    return out


# ----------------------------------------------------------------------------- the five shapes
def base(b: Bars, lengths: list | None = None) -> np.ndarray:
    """Tight base: for a length n of the list, the range (highest high over lowest low) of the
    sessions t-n..t-1 is among the narrowest fifth of the same range over the 126 windows before,
    and the close of t is above the base's highest high."""
    c, out = P["base"], np.zeros(b.close.shape, dtype=bool)
    with np.errstate(invalid="ignore", divide="ignore"):
        for n in lengths or c["lengths"]:
            top, low = roll(b.high, n, "max"), roll(b.low, n, "min")
            width = np.log(top / low)
            edge = (pd.DataFrame(width).shift(1).rolling(c["own_past"], min_periods=c["own_past"])
                    .quantile(c["narrow"]).to_numpy())
            out |= lagged(np.where(width <= edge, top, np.inf), 1) < b.close
    return out


def flag(b: Bars, body_shape: str = "flag") -> np.ndarray:
    """Flag: the highest high of the 16 sessions to t-1 is the pole's top p, 5 to 15 sessions
    before t. The pole: from the lowest low of the 10 sessions before p to p's high at least 15%
    and three usual moves (daily volatility before the pole x root 10). The flag: sessions
    p+1..t-1 give back at most half of the pole and do not slope up (least squares, log close).
    The close of t is above the flag's highest high. ``body_shape`` "pennant" (library): instead
    of the slope of the closes, the line of the highs falls and that of the lows rises."""
    c, pole = P["flag"], P["flag"]["pole"]
    vol = roll(np.log(b.close / lagged(b.close, 1)), P["usual_volatility"], "std", 50)
    history = c["longest"] + pole + 2
    t, i = breakouts(b, c["shortest"], history + 50)
    out = np.zeros(b.close.shape, dtype=bool)
    if not len(t):
        return out
    n = c["longest"] + 1
    high = windows(b.high, t, i, n)
    ok = np.isfinite(high).all(axis=1)
    t, i, high = t[ok], i[ok], high[ok]
    since = n - 1 - np.argmax(high, axis=1)                 # sessions between p and t
    for m in range(c["shortest"], c["longest"] + 1):
        k = np.flatnonzero(since == m)
        if not len(k):
            continue
        tt, ii, p = t[k], i[k], t[k] - 1 - m
        top = b.high[p, ii]
        foot = windows(b.low, p, ii, pole).min(axis=1)
        body = np.log(windows(b.close, tt, ii, m))
        x = np.arange(m) - (m - 1) / 2
        highs, lows = windows(b.high, tt, ii, m), windows(b.low, tt, ii, m)
        low, upper = lows.min(axis=1), highs.max(axis=1)
        leans = body @ x <= 0 if body_shape == "flag" else (highs @ x < 0) & (lows @ x > 0)
        with np.errstate(invalid="ignore", divide="ignore"):
            rise = np.log(top / foot)
            good = ((top / foot - 1 >= c["advance"])
                    & (rise >= c["sigmas"] * vol[p - pole, ii] * np.sqrt(pole))
                    & ((top - low) / (top - foot) <= c["give_back"])
                    & leans & (b.close[tt, ii] > upper))
        out[tt[good], ii[good]] = True
    return out


def is_cup(high: np.ndarray, low: np.ndarray, close: np.ndarray, right: int):
    """One window that ends at t-1 and whose session ``right`` is the right rim: its anchor
    sessions, or None."""
    c = P["cup"]
    lo, hi = right - c["longest"], right - c["shortest"]
    if lo < c["before"]:
        return None
    left = lo + int(np.argmax(high[lo: hi + 1]))
    rim_l, rim_r = high[left], high[right]
    if not abs(np.log(rim_l / rim_r)) <= c["rims"]:
        return None
    if high[left + 1: right].max() > max(rim_l, rim_r):
        return None
    bottom = left + 1 + int(np.argmin(low[left + 1: right]))
    floor = low[bottom]
    if not c["depth"][0] <= 1 - floor / rim_l <= c["depth"][1]:
        return None
    if not c["bottom_at"][0] <= (bottom - left) / (right - left) <= c["bottom_at"][1]:
        return None
    rim = min(rim_l, rim_r)
    if np.mean(close[left: right + 1] <= floor + (rim - floor) / 3) < c["round_share"]:
        return None
    if low[right + 1:].min() < floor + c["handle_floor"] * (rim_r - floor):
        return None
    if rim_l / low[left - c["before"]: left].min() - 1 < c["advance"]:
        return None
    return {"left rim": left, "bottom": bottom, "right rim": right}


def cup(b: Bars) -> np.ndarray:
    """Cup with handle: the right rim is the highest high of the 16 sessions to t-1, 5 to 15
    sessions before t; the left rim the highest high 30 to 120 sessions before it. Rims within 5%
    of each other, nothing higher between them, depth 12% to 35%, the bottom in the middle half,
    at least 40% of the closes in the lowest third of the cup (a V has a third), the handle in the
    upper half, an advance of 20% within the 60 sessions before the left rim, and the close of t
    above the handle's highest high."""
    c = P["cup"]
    short, long_ = c["handle"]
    n = c["before"] + c["longest"] + long_ + 1
    out = np.zeros(b.close.shape, dtype=bool)
    t, i = breakouts(b, short, n)
    if not len(t):
        return out
    high = windows(b.high, t, i, long_ + 1)
    since = long_ - np.argmax(np.nan_to_num(high, nan=-1), axis=1)
    k = np.flatnonzero((since >= short) & np.isfinite(high).all(axis=1))
    span = c["longest"] - c["shortest"] + 1
    for m in range(short, long_ + 1):
        own = k[since[k] == m]
        if not len(own):
            continue
        tt, ii = t[own], i[own]
        right = b.high[tt - 1 - m, ii]
        left = windows(b.high, tt - 1 - m, ii, span, c["shortest"]).max(axis=1)
        upper = windows(b.high, tt, ii, m).max(axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            good = (np.abs(np.log(left / right)) <= c["rims"]) & (b.close[tt, ii] > upper)
        for a, j in zip(tt[good], ii[good], strict=True):
            w = slice(a - n, a)
            h, lo, cl = b.high[w, j], b.low[w, j], b.close[w, j]
            out[a, j] = np.isfinite(cl).all() and is_cup(h, lo, cl, n - 1 - m) is not None
    return out


def is_double_bottom(high, low, close, minima, now: float):
    c = P["double_bottom"]
    at = np.flatnonzero(minima)
    n = len(close)
    deep = snapped(low[None, :], top=False)[0]
    for y in at[::-1]:
        if n - y < c["since_low"]:
            continue
        for x in at[at < y]:
            if not c["apart"][0] <= y - x <= c["apart"][1]:
                continue
            one, two = deep[x], deep[y]
            mean = (one + two) / 2
            if abs(one - two) / mean > c["lows"]:
                continue
            neck = high[x + 1: y].max()
            if neck / mean - 1 < c["peak"] or now <= neck:
                continue
            if close[y:].max() > neck or low[x + 1:].min() < min(one, two):
                continue
            first = max(0, x - c["before"])
            if x == 0 or low[first: x].min() < one * (1 - 1e-12):
                continue
            if one / high[: x + 1].max() - 1 <= -c["fall"]:
                return {"first low": x, "neck": x + 1 + int(np.argmax(high[x + 1: y])),
                        "second low": y}
    return None


def is_triangle(high, low, close, maxima, minima, now: float):
    c = P["triangle"]
    tops, lows = np.flatnonzero(maxima), np.flatnonzero(minima)
    n = len(close)
    peak, deep = snapped(high[None, :], top=True)[0], snapped(low[None, :], top=False)[0]
    for y in tops[::-1]:
        for x in tops[tops < y]:
            if not c["span"][0] <= n - x <= c["span"][1]:
                continue
            if abs(peak[x] / peak[y] - 1) > c["tops"] or now <= high[x:].max():
                continue
            edge = max(peak[x], peak[y])
            if close[x:].max() > edge:
                continue
            for u in lows[(lows > x) & (lows < y)]:
                if edge / deep[u] - 1 < c["height"]:
                    continue
                late = lows[lows > y]
                late = late[deep[late] >= deep[u] * (1 + c["rising"])]
                if (len(late)
                        and low[y + 1:].min() >= deep[u] * (1 + c["rising"])
                        and low[x + 1: y].min() >= deep[u] * (1 - 1e-12)):
                    return {"first high": x, "first low": u, "second high": y,
                            "second low": late[0]}
    return None


def by_turning_points(b: Bars) -> dict[str, np.ndarray]:
    """Double bottom and ascending triangle, both read from the 60 sessions to t-1.

    Double bottom: two smoothed lows 10 to 50 sessions apart, their raw lows within 3%; the
    highest high between them (the neck) at least 8% above; the first low the lowest of the 10
    sessions before it and at least 10% below an earlier high of the window; nothing lower since;
    the second low at least 3 sessions old; no close above the neck since; the close of t above it.

    Ascending triangle: two smoothed highs within 2%, the first 15 to 55 sessions before t; a low
    between them at least 5% under the edge; after the second high a smoothed low at least 2%
    higher than that one and nothing below it; no close above the edge since the first high; the
    close of t above every high since the first."""
    n, width = P["turning"]["window"], P["turning"]["bandwidth"]
    out = {k: np.zeros(b.close.shape, dtype=bool) for k in ("double_bottom", "triangle")}
    t, i = breakouts(b, P["double_bottom"]["since_low"], n)
    for part in np.array_split(np.arange(len(t)), max(1, len(t) // 50_000)):
        tt, ii = t[part], i[part]
        close = windows(b.close, tt, ii, n)
        good = np.isfinite(close).all(axis=1)
        tt, ii, close = tt[good], ii[good], close[good]
        high, low = windows(b.high, tt, ii, n), windows(b.low, tt, ii, n)
        maxima, minima = turning_points(np.log(close), width)
        now = b.close[tt, ii]
        for k in range(len(tt)):
            if minima[k].sum() < 2:
                continue
            if is_double_bottom(high[k], low[k], close[k], minima[k], now[k]):
                out["double_bottom"][tt[k], ii[k]] = True
            if now[k] > high[k, -P["triangle"]["span"][0]:].max() and is_triangle(
                    high[k], low[k], close[k], maxima[k], minima[k], now[k]):
                out["triangle"][tt[k], ii[k]] = True
    return out


# --------------------------------------------------------------------------- reversal candles
def hammer_shape(b: Bars) -> np.ndarray:
    """Lower shadow at least twice the body, upper shadow at most 10% of the range, range at
    least the usual one."""
    c = P["hammer"]
    span = b.high - b.low
    body, foot = np.abs(b.close - b.open), np.minimum(b.open, b.close) - b.low
    with np.errstate(invalid="ignore"):
        return ((span > 0) & (foot >= c["shadow"] * body)
                & (b.high - np.maximum(b.open, b.close) <= c["upper"] * span)
                & (daily_range(b) >= c["range"] * usual_range(b)))


def engulfing_shape(b: Bars) -> np.ndarray:
    """A rising body that covers the falling body of the day before and is at least half a usual
    range long."""
    o1, c1 = lagged(b.open, 1), lagged(b.close, 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return ((c1 < o1) & (b.close > b.open) & (b.open <= c1) & (b.close >= o1)
                & (np.log(b.close / b.open) >= P["engulfing"]["body"] * usual_range(b)))


def after_decline(b: Bars, days: int) -> np.ndarray:
    """The close of t-1 at least 10% below the highest close of the 21 sessions to t-1, and the
    lowest low of the last ``days`` sessions (1: today, 2: today or yesterday) the lowest of 10."""
    c = P["decline"]
    with np.errstate(invalid="ignore", divide="ignore"):
        fell = lagged(b.close, 1) / before(b.close, c["window"], "max") - 1 <= -c["fall"]
        low = roll(b.low, days, "min")
        return fell & (low <= roll(b.low, c["lowest_of"], "min"))


def candles(b: Bars) -> dict[str, np.ndarray]:
    return {"hammer": hammer_shape(b) & after_decline(b, 1),
            "engulfing": engulfing_shape(b) & after_decline(b, 2)}


# --------------------------------------------------------------------- volume and the candle
def confirmed_by_volume(b: Bars) -> np.ndarray:
    """Dry-up and surge: the mean volume of the 5 sessions before t is at most 0.8 of the mean of
    the 50 sessions before t, and the volume of t at least 1.5 times that mean."""
    usual = before(b.volume, VOLUME["usual"], "mean")
    with np.errstate(invalid="ignore"):
        return ((before(b.volume, VOLUME["dry_window"], "mean") <= VOLUME["dry"] * usual)
                & (b.volume >= VOLUME["surge"] * usual) & (usual > 0))


def confirmed_by_candle(b: Bars) -> np.ndarray:
    """The close in the top quarter of the day's range, and either a range of 1.5 times the usual
    one or a gap that holds (open above the high, low above the close of the day before)."""
    span = b.high - b.low
    with np.errstate(invalid="ignore", divide="ignore"):
        strong = (span > 0) & ((b.close - b.low) / span >= CANDLE["close_at"])
        wide = daily_range(b) >= CANDLE["wide"] * usual_range(b)
        gap = (b.open > lagged(b.high, 1)) & (b.low > lagged(b.close, 1))
    return strong & (wide | gap)


def shapes(b: Bars) -> dict[str, np.ndarray]:
    return {"base": base(b), "flag": flag(b), "cup": cup(b), **by_turning_points(b), **candles(b)}


# ------------------------------------------------------------------------------ anchor points
def one_stock(b: Bars, i: int, t: int) -> Bars:
    """The daily bars of one stock up to t."""
    def cut(x):
        return x[: t + 1, i: i + 1]
    return Bars(b.days[: t + 1], *(cut(x) for x in (b.open, b.high, b.low, b.close, b.volume,
                                                    b.raw)))


def anchors(b: Bars, name: str, t: int, i: int) -> dict[str, int]:
    """The sessions (row numbers) that define a signal of ``name`` in stock i on day t."""
    if name in CONFIG["rules"]["candles"]:
        return {"signal": t} if name == "hammer" else {"covered day": t - 1, "signal": t}
    if name == "base":
        one = one_stock(b, i, t)
        n = next(n for n in P["base"]["lengths"][::-1] if base(one, [n])[t, 0])
        w = slice(t - n, t)
        return {"start": t - n, "top": t - n + int(np.argmax(b.high[w, i])),
                "bottom": t - n + int(np.argmin(b.low[w, i])), "signal": t}
    if name in ("flag", "cup"):
        long_ = P["flag"]["longest"] if name == "flag" else P["cup"]["handle"][1]
        top = t - 1 - long_ + int(np.argmax(b.high[t - 1 - long_: t, i]))
        if name == "flag":
            pole = P["flag"]["pole"]
            return {"foot": top - pole + int(np.argmin(b.low[top - pole: top, i])), "top": top,
                    "flag low": top + 1 + int(np.argmin(b.low[top + 1: t, i])), "signal": t}
        n = P["cup"]["before"] + P["cup"]["longest"] + long_ + 1
        w = slice(t - n, t)
        found = is_cup(b.high[w, i], b.low[w, i], b.close[w, i], top - (t - n))
    else:
        n = P["turning"]["window"]
        w = slice(t - n, t)
        high, low, close = b.high[w, i], b.low[w, i], b.close[w, i]
        maxima, minima = turning_points(np.log(close)[None, :], P["turning"]["bandwidth"])
        found = (is_double_bottom(high, low, close, minima[0], b.close[t, i])
                 if name == "double_bottom" else
                 is_triangle(high, low, close, maxima[0], minima[0], b.close[t, i]))
    return {k: int(t - n + v) for k, v in found.items()} | {"signal": t}
