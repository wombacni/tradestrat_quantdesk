"""The pattern library beyond the seven patterns that are tested one by one: labels for the
engine's formation head, markers in the explanation records, members of the four group tests.

Every table is day x stock and True on the signal day t. The body of a pattern ends at t-1 and row
t uses data to the close of t only. Thresholds: ``library`` in the config.

Bearish twins are the bullish rule read on the inverted chart, 1/price (``inverted``): a double top
is a double bottom there, a bear flag a flag. A threshold of a rise of 15% is then a fall of 13%.
"""

from __future__ import annotations

import numpy as np

from . import patterns as pt
from .data import Bars
from .settings import CONFIG

C, P = CONFIG["library"], CONFIG["patterns"]
TWINS = {"head_shoulders": "inverse_head_shoulders", "double_top": "double_bottom",
         "triple_top": "triple_bottom", "descending_triangle": "triangle", "bear_flag": "flag",
         "rising_wedge": "falling_wedge", "channel_up": "channel_down",
         "evening_star": "morning_star", "shooting_star": "hammer",
         "bearish_engulfing": "engulfing", "buying_climax": "selling_climax"}
BANDS = ("rectangle", "symmetrical_triangle", "falling_wedge", "channel_down")
SWAP = {"low": "high", "high": "low", "top": "bottom", "bottom": "top", "upper": "lower",
        "lower": "upper", "foot": "pole start", "neck": "neck low",
        "falling": "rising"}


def inverted(b: Bars) -> Bars:
    with np.errstate(divide="ignore"):
        return Bars(b.days, 1 / b.open, 1 / b.low, 1 / b.high, 1 / b.close, b.volume, 1 / b.raw)


# -------------------------------------------------------------------------- turning-point shapes
def is_triple_bottom(high, low, close, minima, now: float):
    """Three smoothed lows, neighbours 8 to 30 sessions apart, their raw lows within 4%; the two
    highs between them at least 6% above; a fall of 10% before the first; nothing lower since; no
    close above the higher of the two highs (the neck) since the third; the close of t above it."""
    c = C["triple_bottom"]
    at = np.flatnonzero(minima)
    if len(at) < 3:
        return None
    deep = pt.snapped(low[None, :], top=False)[0]
    n = len(close)
    for z in at[::-1]:
        if n - z < c["since_low"]:
            continue
        for y in at[(at <= z - c["apart"][0]) & (at >= z - c["apart"][1])]:
            for x in at[(at <= y - c["apart"][0]) & (at >= y - c["apart"][1])]:
                three = deep[[x, y, z]]
                mean = three.mean()
                if three.max() / three.min() - 1 > c["lows"]:
                    continue
                one, two = high[x + 1: y].max(), high[y + 1: z].max()
                neck = max(one, two)
                if min(one, two) / mean - 1 < c["peak"] or now <= neck:
                    continue
                if close[z:].max() > neck or low[x + 1:].min() < three.min() * (1 - 1e-12):
                    continue
                if deep[x] / high[: x + 1].max() - 1 <= -c["fall"]:
                    return {"first low": x, "second low": y, "third low": z,
                            "neck": x + 1 + int(np.argmax(high[x + 1: z]))}
    return None


def is_inverse_head_shoulders(high, low, close, minima, now: float):
    """Three smoothed lows, neighbours 5 to 25 sessions apart: the middle one (the head) at least
    3% below both others (the shoulders), which lie within 5% of each other; the two highs between
    them within 5% and at least 3% above the shoulders; a fall of 10% before the left shoulder; the
    neckline runs through the two highs (log price); no close above it since the right shoulder;
    the close of t above it."""
    c = C["inverse_head_shoulders"]
    at = np.flatnonzero(minima)
    if len(at) < 3:
        return None
    deep = pt.snapped(low[None, :], top=False)[0]
    n = len(close)
    for z in at[::-1]:
        if n - z < c["since_low"]:
            continue
        for y in at[(at <= z - c["apart"][0]) & (at >= z - c["apart"][1])]:
            for x in at[(at <= y - c["apart"][0]) & (at >= y - c["apart"][1])]:
                left, head, right = deep[x], deep[y], deep[z]
                if (abs(np.log(left / right)) > c["shoulders"]
                        or head > min(left, right) * (1 - c["head"])):
                    continue
                a, b = x + 1 + int(np.argmax(high[x + 1: y])), y + 1 + int(np.argmax(
                    high[y + 1: z]))
                if (abs(np.log(high[a] / high[b])) > c["necks"]
                        or min(high[a], high[b]) / max(left, right) - 1 < c["peak"]):
                    continue
                slope = np.log(high[b] / high[a]) / (b - a)
                neck = np.log(high[b]) + slope * (np.arange(z, n + 1) - b)
                if np.log(now) <= neck[-1] or (np.log(close[z:]) > neck[:-1]).any():
                    continue
                if left / high[: x + 1].max() - 1 <= -c["fall"]:
                    return {"left shoulder low": x, "neck": a, "head low": y, "second neck": b,
                            "right shoulder low": z}
    return None


def lows_in_threes(b: Bars) -> dict[str, np.ndarray]:
    """Triple bottom and inverse head and shoulders in the 60 sessions to t-1."""
    n, width = P["turning"]["window"], P["turning"]["bandwidth"]
    rules = {"triple_bottom": is_triple_bottom,
             "inverse_head_shoulders": is_inverse_head_shoulders}
    out = {k: np.zeros(b.close.shape, dtype=bool) for k in rules}
    t, i = pt.breakouts(b, 3, n)
    for part in np.array_split(np.arange(len(t)), max(1, len(t) // 50_000)):
        tt, ii = t[part], i[part]
        close = pt.windows(b.close, tt, ii, n)
        good = np.isfinite(close).all(axis=1)
        tt, ii, close = tt[good], ii[good], close[good]
        _, minima = pt.turning_points(np.log(close), width)
        high, low = pt.windows(b.high, tt, ii, n), pt.windows(b.low, tt, ii, n)
        now = b.close[tt, ii]
        # cheap and necessary: three lows, and a fall of 10% somewhere in the window
        fell = (low / np.maximum.accumulate(high, axis=1)).min(axis=1) <= 0.9 + 1e-9
        for k in np.flatnonzero((minima.sum(axis=1) >= 3) & fell):
            for name, rule in rules.items():
                if rule(high[k], low[k], close[k], minima[k], now[k]):
                    out[name][tt[k], ii[k]] = True
    return out


def rounding_bottom(b: Bars, lengths: list | None = None) -> np.ndarray:
    """A bowl without a handle: over the 30, 45 or 60 sessions to t-1 a parabola fits the log closes
    (it explains at least 70% of their variance), opens upward, has its lowest point in the middle
    (0.3 to 0.7 of the window) and is 10% to 40% deep from the first third's highest high to the
    lowest low; the close of t is above every high of the window."""
    c, out = C["rounding_bottom"], np.zeros(b.close.shape, dtype=bool)
    for n in lengths or c["lengths"]:
        t, i = pt.breakouts(b, n, n + 1)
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
        rim = pt.windows(b.high, t, i, n)[:, : n // 3].max(axis=1)
        depth = 1 - pt.windows(b.low, t, i, n).min(axis=1) / rim
        with np.errstate(invalid="ignore", divide="ignore"):
            vertex = (-w[:, 1] / (2 * w[:, 2]) + 1) / 2
            good = ((w[:, 2] > 0) & (rest <= (1 - c["fit"]) * whole)
                    & (vertex >= c["vertex"][0]) & (vertex <= c["vertex"][1])
                    & (depth >= c["depth"][0]) & (depth <= c["depth"][1]))
        out[t[good], i[good]] = True
    return out


# -------------------------------------------------------------------- shapes between two lines
def edge(x: np.ndarray, top: bool, chunk: int = 4000) -> tuple[np.ndarray, np.ndarray]:
    """(level at the first session, slope a session) of the tightest straight line over (under) each
    row: of all lines that hold every value the one with the smallest area between. It rests on one
    value in each half of the row: of all such pairs the one whose line is highest (lowest) in the
    middle."""
    n = x.shape[1]
    centre, sign = (n - 1) / 2, 1.0 if top else -1.0
    i, j = (v.ravel() for v in np.meshgrid(np.arange(n // 2), np.arange(n - n // 2, n),
                                           indexing="ij"))
    a, b = (j - centre) / (j - i), (centre - i) / (j - i)
    start, slope = np.empty(len(x)), np.empty(len(x))
    for k in range(0, len(x), chunk):
        y = x[k: k + chunk]
        best = np.argmax(sign * (y[:, i] * a + y[:, j] * b), axis=1)
        row = np.arange(len(y))
        first, last = y[row, i[best]], y[row, j[best]]
        slope[k: k + chunk] = (last - first) / (j[best] - i[best])
        start[k: k + chunk] = first - slope[k: k + chunk] * i[best]
    return start, slope


def touches(x: np.ndarray, start, slope, near: np.ndarray, apart: int):
    """(count, first, last) of the separate touches: sessions within ``near`` of the line, counted
    again only ``apart`` sessions after the one before."""
    n = x.shape[1]
    close_by = np.abs(x - start[:, None] - slope[:, None] * np.arange(n)) <= near[:, None]
    count, last = np.zeros(len(x), dtype=int), np.full(len(x), -apart)
    first = np.full(len(x), -1)
    for k in range(n):
        new = close_by[:, k] & (k - last >= apart)
        first[new & (count == 0)] = k
        count[new] += 1
        last[new] = k
    return count, first, last


def bands(b: Bars, lengths: list | None = None, anchor: bool = False) -> dict:
    """Four shapes between two straight lines. Over the 20, 30, 40 or 50 sessions to t-1 the upper
    line is the tightest one over all log highs, the lower one the tightest under all log lows. Each
    has at least two touches (within 10% of the mean width, 5 sessions apart), both together six;
    the lines do not cross before t; the mean width is at least 2.5 usual ranges and at most 25%;
    the close of t is above the upper line, carried on to t.

    rectangle: both lines move by at most a quarter of the width over the window.
    symmetrical_triangle: the upper falls, the lower rises, the width shrinks to half or less.
    falling_wedge: both fall, the upper faster, the width shrinks to half or less.
    channel_down: both fall, the width stays within 80% and 125%, and the middle falls by at least
    one and a half widths. (Read on the inverted chart: rising wedge, channel up.)"""
    c = C["bands"]
    out = {k: np.zeros(b.close.shape, dtype=bool) for k in BANDS}
    found = {k: None for k in BANDS}
    usual = pt.usual_range(b)
    for n in lengths or c["lengths"]:
        t, i = pt.breakouts(b, 1, n + 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            high, low = np.log(pt.windows(b.high, t, i, n)), np.log(pt.windows(b.low, t, i, n))
        ok = np.isfinite(high).all(axis=1) & np.isfinite(low).all(axis=1)
        t, i, high, low = t[ok], i[ok], high[ok], low[ok]
        if not len(t):
            continue
        (u0, us), (l0, ls) = edge(high, True), edge(low, False)
        begin, end = u0 - l0, (u0 - l0) + (us - ls) * (n - 1)
        width, up, lo, middle = (begin + end) / 2, us * (n - 1), ls * (n - 1), (us + ls) / 2 * (
            n - 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            good = ((np.log(b.close[t, i]) > u0 + us * n) & (end + us - ls > 0)
                    & (width >= c["least_width"] * usual[t, i]) & (width <= c["most_width"]))
            shrink = end / begin
            flat = c["flat"] * width
            kinds = {
                "rectangle": (np.abs(up) <= flat) & (np.abs(lo) <= flat),
                "symmetrical_triangle": (up < 0) & (lo > 0) & (shrink <= c["shrinks"]),
                "falling_wedge": (up < 0) & (lo < 0) & (shrink <= c["shrinks"]),
                "channel_down": ((up < 0) & (lo < 0) & (shrink >= c["parallel"][0])
                                 & (shrink <= c["parallel"][1]) & (-middle >= c["tilt"] * width))}
        good &= np.logical_or.reduce(list(kinds.values()))
        k = np.flatnonzero(good)
        if not len(k):
            continue
        near = c["touch"] * width[k]
        above = touches(high[k], u0[k], us[k], near, c["apart"])
        below = touches(low[k], l0[k], ls[k], near, c["apart"])
        held = (above[0] >= c["touches"]) & (below[0] >= c["touches"]) \
            & (above[0] + below[0] >= c["together"])
        for name, kind in kinds.items():
            own = held & kind[k]
            out[name][t[k[own]], i[k[own]]] = True
            if anchor and own[-1] and t[k[-1]] == len(b.close) - 1:
                a = t[k[-1]] - n
                found[name] = {"upper start": a + above[1][-1], "upper end": a + above[2][-1],
                               "lower start": a + below[1][-1], "lower end": a + below[2][-1]}
    return found if anchor else out


# -------------------------------------------------------------------------------------- gaps
def up_gap(b: Bars) -> np.ndarray:
    """The low of t lies above the high of t-1 by at least a quarter of a usual range."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.log(b.low / pt.lagged(b.high, 1)) >= C["gap"]["size"] * pt.usual_range(b)


def usual_volume(b: Bars) -> np.ndarray:
    return pt.before(b.volume, CONFIG["volume_rule"]["usual"], "mean")


def breakaway_gap(b: Bars) -> np.ndarray:
    """An up gap that holds, over every high of the 20 sessions before, whose whole range was at
    most 6 usual ranges, on 1.5 times the usual volume."""
    c = C["breakaway_gap"]
    top, low = (pt.before(x, c["window"], k) for x, k in ((b.high, "max"), (b.low, "min")))
    with np.errstate(invalid="ignore", divide="ignore"):
        return (up_gap(b) & (b.low > top) & (np.log(top / low) <= c["quiet"] * pt.usual_range(b))
                & (b.volume >= c["surge"] * usual_volume(b)))


def exhaustion_gap(b: Bars) -> np.ndarray:
    """After an advance of 20% in the 21 sessions to t-1 the open jumps over the high of t-1, on 1.5
    times the usual volume, but the close is below the open and in the lower half of the range."""
    c = C["exhaustion_gap"]
    last = pt.lagged(b.close, 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return ((last / pt.before(b.close, c["window"], "min") - 1 >= c["advance"])
                & (b.open > pt.lagged(b.high, 1)) & (b.volume >= c["surge"] * usual_volume(b))
                & (b.close < b.open) & (b.close <= (b.high + b.low) / 2))


def filled_since(b: Bars) -> np.ndarray:
    """Sessions since the up gap that the low of t closes, 0 where it closes none: a gap of the last
    20 sessions, no low since had reached the high before it, the low of t does."""
    gap, out = up_gap(b), np.zeros(b.close.shape, dtype=int)
    floor = pt.lagged(b.high, 1)                             # the high before a gap on row t
    lowest = np.full(b.close.shape, np.inf)                 # of the sessions t-k .. t-1
    for k in range(1, C["gap"]["filled_within"] + 1):
        lowest = np.fmin(lowest, pt.lagged(b.low, k))
        had = np.zeros(gap.shape, dtype=bool)
        had[k:] = gap[:-k]
        with np.errstate(invalid="ignore"):
            hit = had & (lowest > pt.lagged(floor, k)) & (b.low <= pt.lagged(floor, k))
        out[hit & (out == 0)] = k
    return out


# ------------------------------------------------------------------------------------- candles
def small_candles(b: Bars) -> dict[str, np.ndarray]:
    """doji: a body of at most 10% of a range that is at least the usual one. inside_bar: high below
    and low above those of t-1. outside_bar: high above and low below. narrow_seven: the narrowest
    range of seven sessions."""
    span, wide = b.high - b.low, pt.daily_range(b)
    h1, l1 = pt.lagged(b.high, 1), pt.lagged(b.low, 1)
    with np.errstate(invalid="ignore"):
        return {"doji": ((span > 0) & (np.abs(b.close - b.open) <= C["doji"]["body"] * span)
                         & (wide >= C["doji"]["range"] * pt.usual_range(b))),
                "inside_bar": (b.high < h1) & (b.low > l1),
                "outside_bar": (b.high > h1) & (b.low < l1),
                "narrow_seven": wide < pt.before(wide, C["narrow"]["sessions"] - 1, "min")}


def morning_star(b: Bars) -> np.ndarray:
    """After a decline (as for the hammer): t-2 falls with a body of at least 0.7 usual ranges, t-1
    has a body of at most 30% of that one and lies in its lower half, t rises and closes above the
    middle of the body of t-2."""
    c = C["morning_star"]
    o2, c2, o1, c1 = (pt.lagged(x, k) for x, k in ((b.open, 2), (b.close, 2), (b.open, 1),
                                                   (b.close, 1)))
    middle = (o2 + c2) / 2
    with np.errstate(invalid="ignore", divide="ignore"):
        return ((np.log(o2 / c2) >= c["body"] * pt.usual_range(b))
                & (np.abs(o1 - c1) <= c["small"] * (o2 - c2)) & (np.maximum(o1, c1) <= middle)
                & (b.close > b.open) & (b.close > middle) & pt.after_decline(b, 3))


def three_soldiers(b: Bars) -> np.ndarray:
    """Three rising bodies in a row, each at least half a usual range, each opening inside the body
    before and closing above it in the upper 30% of its own range; the close before the first at
    least 5% below the highest close of the 21 sessions to it."""
    c = C["three_soldiers"]
    usual = pt.usual_range(b)
    with np.errstate(invalid="ignore", divide="ignore"):
        good = ((np.log(b.close / b.open) >= c["body"] * usual)
                & (b.high - b.close <= c["close_at"] * (b.high - b.low)))
        o1, c1 = pt.lagged(b.open, 1), pt.lagged(b.close, 1)
        follows = (b.open >= o1) & (b.open <= c1) & (b.close > c1)
        fell = pt.lagged(b.close / pt.roll(b.close, c["window"], "max") - 1, 3) <= -c["fall"]

    def ago(x, k):
        y = np.zeros(x.shape, dtype=bool)
        y[k:] = x[:-k]
        return y
    return good & ago(good, 1) & ago(good, 2) & follows & ago(follows, 1) & fell


# -------------------------------------------------------------------------------------- volume
def selling_climax(b: Bars) -> np.ndarray:
    """The low of t is the lowest of 21 sessions, at least 15% below their highest close before t;
    the range is at least twice the usual one, the volume three times; the close is in the upper
    half of the range."""
    c = C["selling_climax"]
    with np.errstate(invalid="ignore", divide="ignore"):
        return ((b.low <= pt.roll(b.low, c["window"], "min"))
                & (b.low / pt.before(b.close, c["window"], "max") - 1 <= -c["fall"])
                & (pt.daily_range(b) >= c["range"] * pt.usual_range(b))
                & (b.volume >= c["surge"] * usual_volume(b))
                & (b.close >= (b.high + b.low) / 2))


def quiet_surge(b: Bars) -> np.ndarray:
    """A high-volume up day after a quiet stretch: the mean volume of the 10 sessions before t at
    most 0.7 of the usual one, that of t at least twice it, the close up by at least one usual range
    and in the top quarter of the day."""
    c, usual = C["quiet_surge"], usual_volume(b)
    with np.errstate(invalid="ignore", divide="ignore"):
        return ((pt.before(b.volume, c["window"], "mean") <= c["quiet"] * usual)
                & (b.volume >= c["surge"] * usual) & (usual > 0)
                & (np.log(b.close / pt.lagged(b.close, 1)) >= c["move"] * pt.usual_range(b))
                & (b.close - b.low >= CONFIG["candle_rule"]["close_at"] * (b.high - b.low)))


# ------------------------------------------------------------------------------------ together
def bullish(b: Bars) -> dict[str, np.ndarray]:
    """The library's patterns that end in a close above something (or in a rising candle)."""
    return {**lows_in_threes(b), "rounding_bottom": rounding_bottom(b),
            "pennant": pt.flag(b, "pennant"), **bands(b), "morning_star": morning_star(b),
            "three_soldiers": three_soldiers(b), "selling_climax": selling_climax(b)}


def detect(b: Bars) -> dict[str, np.ndarray]:
    up, down = bullish(b), inverted(b)
    below = {**bands(down), **lows_in_threes(down), **pt.by_turning_points(down),
             **pt.candles(down), "flag": pt.flag(down), "morning_star": morning_star(down),
             "selling_climax": selling_climax(down)}
    out = {**up, **{k: below[v] for k, v in TWINS.items()}, "breakaway_gap": breakaway_gap(b),
           "exhaustion_gap": exhaustion_gap(b),
           "gap_filled": (filled_since(b) > 0) | (filled_since(down) > 0),
           "quiet_surge": quiet_surge(b), **small_candles(b)}
    return {k: out[k] for k in CONFIG["rules"]["library"]}


def anchors(b: Bars, name: str, t: int, i: int) -> dict[str, int]:
    """The sessions that define a signal of ``name`` in stock i on day t."""
    if name in TWINS:
        same, one = TWINS[name], inverted(pt.one_stock(b, i, t))
        got = (anchors if same in CONFIG["rules"]["library"] else pt.anchors)(one, same, t, 0)
        return {" ".join(SWAP.get(w, w) for w in k.split()): v for k, v in got.items()}
    one, end = pt.one_stock(b, i, t), {"signal": t}
    if name == "pennant":
        return pt.anchors(b, "flag", t, i)
    if name in BANDS:
        n = next(n for n in C["bands"]["lengths"][::-1] if bands(one, [n])[name][t, 0])
        return {k: int(v) for k, v in bands(one, [n], anchor=True)[name].items()} | end
    if name == "rounding_bottom":
        n = next(n for n in C["rounding_bottom"]["lengths"][::-1]
                 if rounding_bottom(one, [n])[t, 0])
        return {"left rim": t - n + int(np.argmax(b.high[t - n: t - n + n // 3, i])),
                "bottom": t - n + int(np.argmin(b.low[t - n: t, i]))} | end
    if name in ("triple_bottom", "inverse_head_shoulders"):
        n, w = P["turning"]["window"], slice(t - P["turning"]["window"], t)
        high, low, close = b.high[w, i], b.low[w, i], b.close[w, i]
        _, minima = pt.turning_points(np.log(close)[None, :], P["turning"]["bandwidth"])
        rule = is_triple_bottom if name == "triple_bottom" else is_inverse_head_shoulders
        found = rule(high, low, close, minima[0], b.close[t, i])
        return {k: int(t - n + v) for k, v in found.items()} | end
    if name == "gap_filled":
        up, down = filled_since(one)[t, 0], filled_since(inverted(one))[t, 0]
        return {"gap day": int(t - (up or down))} | end
    if name == "morning_star":
        return {"falling day": t - 2, "small day": t - 1} | end
    if name == "three_soldiers":
        return {"first day": t - 2, "second day": t - 1} | end
    if name == "inside_bar":
        return {"day before": t - 1} | end
    return end
