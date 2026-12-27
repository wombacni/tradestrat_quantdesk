"""The reader's checklist: is a detection the pattern it is called?

For each pattern the conditions a careful technician would ask for, written from memory of Bulkowski
(Encyclopedia of Chart Patterns), Edwards and Magee (Technical Analysis of Stock Trends), Murphy
(Technical Analysis of the Financial Markets), Nison (candles) and O'Neil (cup with handle). Sizes
are asked in the coin's own usual bar range and in shares of the pattern itself, since coins differ
in noise. A bearish pattern is its twin read upside down. Nothing after bar t is looked at.

``read(...)`` returns a list of :class:`Item`. ``verdict`` turns it into valid, borderline or not a
pattern. Numbers: ``config/research/crypto_engine2.yaml``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

from .data import BANDS, TWIN

CONFIG = yaml.safe_load((Path(__file__).resolve().parents[4] / "config" / "research"
                         / "crypto_engine2.yaml").read_text())
C, NEAR = CONFIG["checklist"], CONFIG["near"]


@dataclass
class Item:
    """One condition. ``margin``: 1 or more is met; the share of the limit reached otherwise.
    ``needed`` False: usual in the books, not a condition."""

    key: str
    value: float
    margin: float
    needed: bool = True

    @property
    def met(self) -> bool:
        return self.margin >= 1


def least(key, value, limit, needed=True) -> Item:
    value = float(value)
    return Item(key, value, value / limit if np.isfinite(value) else 0.0, needed)


def most(key, value, limit, needed=True) -> Item:
    value = float(value)
    ok = np.isfinite(value)
    return Item(key, value, (limit / value if value > limit else 1.0) if ok else 0.0, needed)


def inside(key, value, limits, needed=True) -> Item:
    lo, hi = limits
    a, b = least(key, value, lo, needed), most(key, value, hi, needed)
    return a if a.margin < b.margin else b


def true(key, ok, needed=True) -> Item:
    return Item(key, float(bool(ok)), 1.0 if ok else 0.0, needed)


def verdict(items: list[Item]) -> str:
    """valid: every needed condition met. borderline: one or two narrowly missed, none by more."""
    miss = [x for x in items if x.needed and not x.met]
    if not miss:
        return "valid"
    return "borderline" if len(miss) <= 2 and min(x.margin for x in miss) >= NEAR else "not"


def score(items: list[Item]) -> float:
    """0 to 1: mean of the needed margins, a usual one at a third of the weight."""
    w = np.array([1.0 if x.needed else 1 / 3 for x in items])
    m = np.array([min(max(x.margin, 0.0), 1.0) for x in items])
    return float((w * m).sum() / w.sum())


# ------------------------------------------------------------------------------------ the chart
@dataclass
class Chart:
    """Bars 0 .. t of one coin (a cut of them), logs, turned upside down for a bearish pattern.
    ``u``: usual bar range at t-1. ``usual``: mean volume of the 50 bars before t."""

    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    volume: np.ndarray
    span: np.ndarray
    t: int

    @property
    def u(self) -> float:
        return float(self.span[self.t - 1])

    @property
    def usual(self) -> float:
        return float(np.mean(self.volume[max(0, self.t - 50): self.t])) or 1.0

    def turned(self) -> Chart:
        return Chart(-self.open, -self.low, -self.high, -self.close, self.volume, self.span, self.t)


def cut(p, t: int, i: int, back: int = 260) -> tuple[Chart, int]:
    """(chart of the last bars to t, row of its first bar)."""
    a = max(0, t - back)
    o, h, lo, c = (x[a: t + 1, i] for x in p.logs)
    q, px = (p.get(k)[a: t + 1, i].astype(float) for k in ("quote", "close"))
    with np.errstate(invalid="ignore", divide="ignore"):
        v = np.where(q > 0, q / px, 0.0)
    return Chart(o, h, lo, c, np.nan_to_num(v), p.get("span")[a: t + 1, i].astype(float), t - a), a


def zigzag(high: np.ndarray, low: np.ndarray, size: float) -> list[tuple[int, int]]:
    """Turning points (bar, +1 high or -1 low), in turn, each move at least ``size``. The last is
    the running extreme, not yet confirmed."""
    n, out = len(high), []
    if not n or not size > 0:
        return out
    top = bottom = 0
    side = 0
    for k in range(n):
        if side >= 0 and high[k] >= high[top]:
            top = k
        if side <= 0 and low[k] <= low[bottom]:
            bottom = k
        if side >= 0 and high[top] - low[k] >= size and k > top:
            out.append((top, 1))
            side, bottom = -1, k
        elif side <= 0 and high[k] - low[bottom] >= size and k > bottom:
            out.append((bottom, -1))
            side, top = 1, k
    if side:
        out.append((top, 1) if side > 0 else (bottom, -1))
    return out


def swings(c: Chart, a: int, b: int, size: float) -> tuple[np.ndarray, np.ndarray]:
    """Bars of the swing highs and swing lows of a .. b (both ends may be one)."""
    z = zigzag(c.high[a: b + 1], c.low[a: b + 1], size)
    return (np.array([k + a for k, s in z if s > 0], dtype=int),
            np.array([k + a for k, s in z if s < 0], dtype=int))


def settle(c: Chart, k: int, lo: int, hi: int) -> int:
    """The true low near ``k``: the engine marks the low of a smoothed line, often a bar off."""
    n = C["settle"]
    a, b = max(lo, k - n), min(hi, k + n)
    return a + int(np.argmin(c.low[a: b + 1]))


def new_low(c: Chart, x: int, height: float) -> Item:
    """No lower low in the ten bars before the first one, but for a quarter of the height."""
    under = float(c.low[x] - c.low[max(0, x - 10): x + 1].min())
    return most("first low is a new low", under / height, C["new_low"])


def came_from(c: Chart, first: int, level: float, bars: int) -> tuple[float, int]:
    """(how far above ``level`` the price stood in the bars before ``first``, that bar)."""
    n = max(bars, C["before"]["least_bars"])
    a = max(0, first - n)
    if a >= first:
        return np.nan, first
    k = a + int(np.nanargmax(c.high[a: first]))
    return float(c.high[k] - level), k


def drying(c: Chart, early: slice, late: slice) -> float:
    a, b = c.volume[early].mean(), c.volume[late].mean()
    return float(b / a) if a > 0 else np.nan


# ------------------------------------------------------------- patterns that turn (read as bottoms)
def double(c: Chart, x: int, neck: int, y: int) -> list[Item]:
    k, t = C["double"], c.t
    x, y = settle(c, x, 0, neck - 1), settle(c, y, neck + 1, t - 1)
    one, two, top = c.low[x], c.low[y], c.high[x + 1: y].max()
    height = top - (one + two) / 2
    before, _ = came_from(c, x, top, y - x)
    _, lows = swings(c, x, y, k["zigzag"] * height)
    return [
        least("prior trend", before / height, C["before"]["beyond"]),
        new_low(c, x, height),
        most("two lows on one level", abs(one - two) / height, k["level"]),
        least("lows far enough apart", y - x, k["apart"]),
        least("height against noise", height / c.u, C["size"]),
        most("two lows and no third", len(lows), 2),
        inside("neck in the middle", (neck - x) / (y - x), k["neck_at"]),
        most("break comes in time", (t - y) / (y - x), C["late"]),
        true("close beyond the neck", c.close[t] > top),
        least("second low held some bars", t - y, 2),
        most("volume lower at the second low", drying(c, slice(max(0, x - 2), x + 3),
                                                      slice(y - 2, y + 3)), 1.0, False),
        least("volume at the break", c.volume[t] / c.usual, 1.0, False)]


def triple(c: Chart, x: int, y: int, z: int) -> list[Item]:
    k, t = C["triple"], c.t
    x, y, z = settle(c, x, 0, y - 4), settle(c, y, x + 4, z - 4), settle(c, z, y + 4, t - 1)
    three = c.low[[x, y, z]]
    one, two = c.high[x + 1: y].max(), c.high[y + 1: z].max()
    top = max(one, two)
    height = top - three.mean()
    before, _ = came_from(c, x, top, z - x)
    _, lows = swings(c, x, z, k["zigzag"] * height)
    gaps = np.array([y - x, z - y], dtype=float)
    return [
        least("prior trend", before / height, C["before"]["beyond"]),
        new_low(c, x, height),
        most("three lows on one level", (three.max() - three.min()) / height, k["level"]),
        least("lows far enough apart", gaps.min(), k["apart"]),
        most("even spacing", gaps.max() / gaps.min(), k["spacing"]),
        least("both rallies between them", (min(one, two) - three.mean()) / height, k["inner"]),
        inside("three separate lows", len(lows), (3, 3)),
        least("height against noise", height / c.u, C["size"]),
        most("break comes in time", (t - z) / (z - y), C["late"]),
        true("close beyond the neck", c.close[t] > top),
        least("volume at the break", c.volume[t] / c.usual, 1.0, False)]


def shoulders(c: Chart, x: int, a: int, y: int, b: int, z: int) -> list[Item]:
    k, t = C["shoulders"], c.t
    x, y, z = settle(c, x, 0, a - 1), settle(c, y, a + 1, b - 1), settle(c, z, b + 1, t - 1)
    slope = (c.high[b] - c.high[a]) / (b - a)

    def neck(j):
        return c.high[a] + slope * (j - a)
    height = neck(y) - c.low[y]
    left, right = neck(x) - c.low[x], neck(z) - c.low[z]
    before, _ = came_from(c, x, neck(x), z - x)
    _, lows = swings(c, x, z, k["zigzag"] * height)
    gaps = np.array([y - x, z - y], dtype=float)
    return [
        least("prior trend", before / height, C["before"]["beyond"]),
        new_low(c, x, height),
        true("head is the lowest of all",
             c.low[max(0, x - (z - x)): t].min() >= c.low[y] - 0.05 * height),
        most("head stands out", max(left, right) / height, k["deepest"]),
        least("head clears the noise", (min(c.low[x], c.low[z]) - c.low[y]) / c.u, k["clear"]),
        least("both shoulders are swings", min(left, right) / height, k["least"]),
        most("shoulders alike", abs(left - right) / height, k["alike"]),
        most("time symmetry", gaps.max() / gaps.min(), k["time"]),
        least("long enough", z - x, k["bars"]),
        most("neckline not steep", abs(c.high[a] - c.high[b]) / height, k["neckline"]),
        inside("three separate lows", len(lows), (3, 3)),
        least("height against noise", height / c.u, C["size"]),
        least("right shoulder is finished", t - z, 2),
        most("break comes in time", (t - z) / (z - y), C["late"]),
        true("close beyond the neckline", c.close[t] > neck(t)),
        most("volume lower at the right shoulder", drying(
            c, slice(max(0, x - 2), y + 3), slice(z - 2, z + 3)), 1.0, False),
        least("volume at the break", c.volume[t] / c.usual, 1.0, False)]


# -------------------------------------------------------------------------- shapes between lines
KIND = {"rectangle": "rectangle", "symmetrical_triangle": "triangle", "falling_wedge": "wedge",
        "rising_wedge": "wedge", "channel_down": "channel", "channel_up": "channel"}


def in_turn(c: Chart, a: int, b: int, upper, lower, width: float) -> tuple:
    """Swings of a .. b that touch a line: (highs at the upper, lows at the lower, longest chain of
    touches that change sides)."""
    near = C["touch"] * width
    z = zigzag(c.high[a: b + 1], c.low[a: b + 1], C["zigzag"] * width)
    up = [k + a for k, s in z if s > 0 and upper(k + a) - c.high[k + a] <= near]
    lo = [k + a for k, s in z if s < 0 and c.low[k + a] - lower(k + a) <= near]
    order, turns, last = sorted([(k, 1) for k in up] + [(k, -1) for k in lo]), 0, 0
    for _, s in order:
        if s != last:
            turns, last = turns + 1, s
    return np.array(up, dtype=int), np.array(lo, dtype=int), turns


def band(c: Chart, kind: str, n: int, u0, us, l0, ls) -> list[Item]:
    """``u0``, ``us``: upper line at the first of the n bars before t, and its slope."""
    k, t, a = C["bands"], c.t, c.t - n
    begin, end = u0 - l0, (u0 - l0) + (us - ls) * (n - 1)
    width = (begin + end) / 2

    def upper(j):
        return u0 + us * (j - a)

    def lower(j):
        return l0 + ls * (j - a)
    up, lo, turns = in_turn(c, a, t - 1, upper, lower, width)
    first = max((x[0] - a) / n if len(x) else 1.0 for x in (up, lo))
    gap = max(np.diff(np.r_[a, x, t]).max() / n for x in (up, lo))
    tall = begin if kind in ("triangle", "wedge") else width
    out = [
        least("two touches on each line", min(len(up), len(lo)), k["each"]),
        least("five touches in all", len(up) + len(lo), k["together"]),
        least("price swings from side to side", turns, k["turns"]),
        most("both lines are touched early", first, k["first"]),
        most("no long stretch without a touch", gap, k["gap"]),
        least("long enough", n, k["bars"][kind]),
        least("height against noise", tall / c.u, k["size"][kind]),
        true("close beyond the line", c.close[t] > upper(t))]
    if kind == "rectangle":
        out.append(most("lines level", max(abs(us), abs(ls)) * (n - 1) / width, k["flat"]))
    elif kind == "channel":
        out += [inside("lines parallel", end / begin, k["parallel"]),
                least("channel slopes", abs(us + ls) / 2 * (n - 1) / width, k["tilt"])]
    else:
        out += [most("lines converge", end / begin, k["shrinks"]),
                inside("break before the tip", n * (ls - us) / begin, k["apex"])]
    dry = drying(c, slice(a, a + n // 2), slice(a + n // 2, t))
    return [*out, most("volume dries up", dry, 1.0, False),
            least("volume at the break", c.volume[t] / c.usual, 1.0, False)]


def triangle(c: Chart, x: int, u: int, y: int) -> list[Item]:
    """Level upper edge, rising lows."""
    k, t = C["triangle"], c.t
    edge = max(c.high[x], c.high[y])
    height = edge - c.low[u]
    tops, lows = swings(c, x, t - 1, C["zigzag"] * height)
    tops = tops[edge - c.high[tops] <= k["level"] * height]
    lows = lows[lows >= u - 2] if len(lows) else lows
    last = lows[-1] if len(lows) > 1 else u
    slope = (c.low[last] - c.low[u]) / max(last - u, 1)
    line = c.low[u] + slope * (np.arange(u, t) - u)
    under = float((line - c.low[u: t]).max())
    apex = u + height / slope if slope > 0 else np.inf      # bar at which the lines meet
    return [
        least("two touches of the edge", len(tops), 2),
        most("tops on one level", abs(c.high[x] - c.high[y]) / height, k["level"]),
        least("two lows in the triangle", len(lows), 2),
        least("lows rise", (c.low[last] - c.low[u]) / height, k["rising"]),
        most("lows on a line", under / height, k["line"]),
        least("long enough", t - x, k["bars"]),
        inside("break before the tip", (t - x) / max(apex - x, 1), k["apex"]),
        least("height against noise", height / c.u, C["size"]),
        true("close beyond the edge", c.close[t] > edge),
        most("volume dries up", drying(c, slice(x, (x + t) // 2), slice((x + t) // 2, t)), 1.0,
             False),
        least("volume at the break", c.volume[t] / c.usual, 1.0, False)]


def base(c: Chart, start: int, closes: bool = False) -> list[Item]:
    """Tight sideways stretch. ``closes``: a range of closes (the engine's "in a range")."""
    k, t = C["base"], c.t
    stop = t + 1 if closes else t
    n = stop - start
    h, lo = ((c.close, c.close) if closes else (c.high, c.low))
    top, bottom = h[start: stop].max(), lo[start: stop].min()
    height = max(top - bottom, 1e-9)
    x = np.arange(n) - (n - 1) / 2
    drift = (c.close[start: stop] @ x) / (x @ x) * (n - 1)
    part = Chart(c.open, h, lo, c.close, c.volume, c.span, c.t)
    tops, lows = swings(part, start, stop - 1, C["zigzag"] * height)
    usual = c.span[max(start - 1, 0)]
    out = [
        least("long enough", n, k["bars"]),
        most("goes sideways", abs(drift) / height, k["flat"]),
        most("tighter than chance", height / (1.07 * usual * np.sqrt(n)), k["tight"]),
        least("two touches of the top", (top - h[tops] <= k["level"] * height).sum(), k["touches"]),
        least("two touches of the bottom", (lo[lows] - bottom <= k["level"] * height).sum(),
              k["touches"]),
        least("height against noise", height / usual, k["size"])]
    if not closes:
        out.append(true("close beyond the top", c.close[t] > top))
    return [*out, most("volume dries up", drying(c, slice(max(0, start - n), start),
                                                 slice(start, t)), 1.0, False)]


# ------------------------------------------------------------------------------- flags and bowls
def flag(c: Chart, foot: int, p: int, converge: bool) -> list[Item]:
    k, t = C["flag"], c.t
    pole = c.high[p] - c.low[foot]
    way = c.close[foot: p + 1]
    straight = (way[-1] - way[0]) / max(np.abs(np.diff(way)).sum(), 1e-9) if p > foot else 0.0
    solid = c.close[max(p - 1, 0): p + 2].max() - c.close[max(foot - 1, 0): foot + 2].min()
    a = max(0, foot - k["rest_bars"])
    fell = c.high[a: foot + 1].max() - c.low[foot]
    m = t - 1 - p
    x = np.arange(m) - (m - 1) / 2
    h, lo, cl = c.high[p + 1: t], c.low[p + 1: t], c.close[p + 1: t]
    sh, sl, sc = (v @ x / (x @ x) for v in (h, lo, cl))
    rh, rl = (v - v.mean() - s * x for v, s in ((h, sh), (lo, sl)))
    width = (h - lo).mean() + rh.max() - rl.min()                      # of the parallel channel
    mean_width = max(h.mean() - lo.mean(), 1e-9)
    begin, end = mean_width - (sh - sl) * (m - 1) / 2, mean_width + (sh - sl) * (m - 1) / 2
    out = [
        least("pole against noise", pole / c.u, k["size"]),
        least("pole is a straight run", straight, k["straight"]),
        least("pole made of closes, not of a spike", solid / pole, k["solid"]),
        most("pole is no mere rebound", fell / pole, k["rebound"]),
        most("gives back at most half", (c.high[p] - lo.min()) / pole, k["give_back"]),
        inside("flag of 5 to 20 bars", m, k["bars"]),
        most("flag narrow against the pole", width / pole, k["width"]),
        true("close beyond the flag", c.close[t] > h.max()),
        true("pole and flag not longer than the pole's move",
             m <= 3 * max(p - foot, 1) + 5, False)]
    if converge:
        out += [true("highs fall, lows rise", sh < 0 < sl),
                most("lines converge", max(end, 0) / max(begin, 1e-9), k["converge"])]
    else:
        out += [most("drifts sideways or back", (sc * (m - 1)) / pole, 0.05),
                most("orderly, between two lines", max(rh.max() - rh.min(), rl.max() - rl.min())
                     / pole, k["residual"])]
    return [*out, most("volume dries up", drying(c, slice(foot, p + 1), slice(p + 1, t)), 1.0,
                       False), least("volume at the break", c.volume[t] / c.usual, 1.0, False)]


def bowl(c: Chart, a: int, b: int) -> tuple[float, float, float, float]:
    """(depth from the lower rim, share of closes in the lowest third, fit of a parabola that opens
    upward, place of the low) of the bars a .. b."""
    rim, floor = min(c.high[a], c.high[b]), c.low[a: b + 1].min()
    y = c.close[a: b + 1]
    x = np.linspace(-1, 1, len(y))
    w = np.polyfit(x, y, 2)
    rest = ((y - np.polyval(w, x)) ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-12)
    return (rim - floor, float((y <= floor + (rim - floor) / 3).mean()),
            float(1 - rest) if w[0] > 0 else 0.0,
            float(np.argmin(c.low[a: b + 1]) / max(b - a, 1)))


def cup(c: Chart, left: int, bottom: int, right: int) -> list[Item]:
    k, t = C["cup"], c.t
    depth, round_, fit, at = bowl(c, left, right)
    a = max(0, left - 60)
    rise = c.high[left] - c.low[a: left + 1].min()
    spikes = max(c.high[j] - c.close[max(j - 2, 0): j + 3].max() for j in (left, right))
    handle = c.high[right] - c.low[right + 1: t].min()
    return [
        least("prior advance", rise / depth, k["before"]),
        least("depth against noise", depth / c.u, k["size"]),
        most("rims are no single spikes", spikes / depth, k["spike"]),
        most("rims on one level", abs(c.high[left] - c.high[right]) / depth, k["rims"]),
        least("round, not a V", round_, k["round"]),
        least("a bowl fits", fit, k["fit"]),
        inside("bottom in the middle", at, k["bottom_at"]),
        most("handle shallow", handle / depth, k["handle"]),
        most("handle shorter than the cup", (t - right) / (right - left), k["handle_bars"]),
        true("nothing above the rims",
             c.high[left + 1: right].max() <= max(c.high[left], c.high[right]) + 0.05 * depth),
        true("close beyond the handle", c.close[t] > c.high[right + 1: t].max()),
        most("volume dries up", drying(c, slice(left, bottom), slice(bottom, t)), 1.0, False),
        least("volume at the break", c.volume[t] / c.usual, 1.0, False)]


def rounding(c: Chart, left: int) -> list[Item]:
    k, t = C["rounding"], c.t
    _, _, fit, _ = bowl(c, left, t - 1)
    w = np.polyfit(np.linspace(0, 1, t - left), c.close[left: t], 2)
    middle = -w[1] / (2 * w[0]) if w[0] > 0 else 0.0
    whole = c.high[left] - c.low[left: t].min()
    return [
        least("depth against noise", whole / c.u, k["size"]),
        least("a bowl fits", fit, k["fit"]),
        least("round, not a V", (c.close[left: t] <= c.low[left: t].min() + whole / 3).mean(),
              k["round"]),
        inside("bottom in the middle", middle, k["bottom_at"]),
        most("breaks near the left rim", abs(c.high[left] - c.close[t]) / whole, k["rim"]),
        true("close beyond the rim", c.close[t] > c.high[left: t].max()),
        least("volume at the break", c.volume[t] / c.usual, 1.0, False)]


# -------------------------------------------------------------------------------------- candles
def fall_before(c: Chart, last: int) -> float:
    """How far the close of ``last`` lies below the highest high of the ten bars to it, in u."""
    n = C["candles"]["trend_bars"]
    a = max(0, last - n)
    return float((c.high[a: last + 1].max() - c.close[last]) / c.u)


def candle(c: Chart, name: str) -> list[Item]:
    k, t, u = C["candles"], c.t, c.u
    o, h, lo, cl = c.open, c.high, c.low, c.close
    span = max(h[t] - lo[t], 1e-9)
    body, foot, head = abs(cl[t] - o[t]), min(o[t], cl[t]) - lo[t], h[t] - max(o[t], cl[t])
    lowest = lo[max(0, t - 9): t + 1].min()
    if name == "hammer":
        return [least("a fall came before", fall_before(c, t - 1), k["trend"]),
                true("at the low of the fall", lo[t] <= lowest),
                most("small body", body / span, k["body_small"]),
                least("long lower shadow", foot / max(body, 1e-9), k["shadow"]),
                most("no upper shadow", head / span, k["upper"]),
                least("bar of usual size", span / u, k["range"])]
    if name == "engulfing":
        first = o[t - 1] - cl[t - 1]
        return [least("a fall came before", fall_before(c, t - 1), k["trend"]),
                true("at the low of the fall", min(lo[t], lo[t - 1]) <= lowest),
                least("a falling body before", first / u, k["body_first"]),
                least("a strong rising body", (cl[t] - o[t]) / u, k["body_second"]),
                true("covers the body before", o[t] <= cl[t - 1] + 1e-9 and cl[t] >= o[t - 1])]
    if name == "morning_star":
        first = o[t - 2] - cl[t - 2]
        return [least("a fall came before", fall_before(c, t - 2), k["trend"]),
                true("at the low of the fall", lo[t - 2: t + 1].min() <= lowest),
                least("a long falling body", first / u, k["body_second"]),
                most("a small body in the middle", abs(o[t - 1] - cl[t - 1]) / max(first, 1e-9),
                     k["body_small"]),
                true("closes above the middle of the first", cl[t] > (o[t - 2] + cl[t - 2]) / 2),
                least("a strong rising body", (cl[t] - o[t]) / u, k["body_second"])]
    if name == "three_soldiers":
        bodies = (cl - o)[t - 2: t + 1]
        return [least("a fall or a rest came before", fall_before(c, t - 3), 1.0),
                least("three strong bodies", bodies.min() / u, k["soldiers_body"]),
                true("each closes higher", cl[t] > cl[t - 1] > cl[t - 2]),
                most("closes near the highs", ((h - cl) / np.maximum(h - lo, 1e-9))
                     [t - 2: t + 1].max(), 0.3)]
    if name == "selling_climax":
        usual = c.usual
        return [least("a long fall came before", fall_before(c, t - 1), k["climax_trend"]),
                true("new low", lo[t] <= lo[max(0, t - 20): t + 1].min()),
                least("very wide bar", span / u, k["climax_range"]),
                least("very heavy volume", c.volume[t] / usual, k["climax_volume"]),
                least("among the heaviest of 30 bars",
                      c.volume[t] / c.volume[max(0, t - 30): t + 1].max(), 0.6),
                least("closes off the low", (cl[t] - lo[t]) / span, 0.5)]
    if name == "quiet_surge":
        return [most("quiet before", c.volume[t - 10: t].mean() / c.usual, k["quiet"]),
                least("volume surge", c.volume[t] / c.usual, k["surge"]),
                least("a strong rising bar", (cl[t] - cl[t - 1]) / u, 1.0),
                least("closes near the high", (cl[t] - lo[t]) / span, 0.75),
                true("leaves the quiet range", cl[t] > h[t - 10: t].max())]
    if name == "doji":
        return [most("hardly a body", body / span, k["doji"]),
                least("bar of usual size", span / u, k["range"])]
    if name == "inside_bar":
        return [true("inside the bar before", h[t] < h[t - 1] and lo[t] > lo[t - 1])]
    if name == "outside_bar":
        return [true("covers the bar before", h[t] > h[t - 1] and lo[t] < lo[t - 1])]
    if name == "narrow_seven":
        r = (h - lo)[t - 6: t + 1]
        return [true("narrowest of seven", r[-1] <= r.min())]
    raise KeyError(name)


# --------------------------------------------------------------------------------------- levels
def level(c: Chart, name: str, zone: tuple | None, at: np.ndarray | None) -> list[Item]:
    """``zone``: the run's zone of row t-1 that the signal belongs to (low, high), turned as the
    chart is. ``at``: volume by price of row t-1, 24 buckets of half a range from the close."""
    k, t, u = C["levels"], c.t, c.u
    if name in ("leave_zone", "air_above"):
        peak, m = int(np.argmax(at)), len(at)
        near = at[max(0, peak - 2): peak + 3].sum()
        step = (c.close[t] - c.close[t - 1]) / (0.5 * u)
        now = int(np.clip(np.floor(step) + m // 2, 0, m - 1))
        out = [least("a busy zone stands out", near / max(at.sum(), 1e-9), k["node"]),
               least("leaves it clearly", (c.close[t] - c.close[t - 1]) / u, k["clear"])]
        if name == "leave_zone":
            return [*out, true("above the last ten closes", c.close[t] > c.close[t - 10: t].max())]
        over = at[now: now + 3].mean() / max(at.max(), 1e-9)
        return [*out, most("little volume above", over, 0.2)]
    if zone is None:
        return [true("a zone there", False)]
    low, high = zone                                          # a ceiling, read from below
    a = max(0, t - 60)
    top, _ = swings(c, a, t - 1, u)
    top = top[(c.high[top] >= low - 0.25 * u) & (c.high[top] <= high + 0.25 * u)]
    count, last = 0, -99
    for j in top:
        if j - last >= k["apart"]:
            count, last = count + 1, j
    over = int((c.close[max(0, t - 30): t] > high).sum())
    out = [least("three separate touches", count, k["touches"]),
           most("zone narrow", (high - low) / u, 1.0),
           most("not closed beyond before", over, 1)]
    if name == "break":
        return [*out, least("close clearly beyond", (c.close[t] - high) / u, k["beyond"]),
                least("volume at the break", c.volume[t] / c.usual, 1.0)]
    span = max(c.high[t] - c.low[t], 1e-9)                    # rejection at a ceiling
    shadow = (c.high[t] - max(c.open[t], c.close[t])) / span
    return [*out, true("reaches the zone", c.high[t] >= low),
            true("closes back below it", c.close[t] < low),
            least("long shadow into it" if name == "rejection" else "turns with a strong bar",
                  shadow if name == "rejection" else max(shadow, abs(
                      c.close[t] - c.open[t]) / span), k["shadow"])]


# ------------------------------------------------------------------------------------- one door
def zone_of(p, name: str, t: int, i: int) -> tuple | None:
    """The run's zone of row t-1 behind a level signal, as (low, high) of the chart read so that the
    zone is a ceiling."""
    low, high, side = (p.get(f"zone_{k}")[t - 1, i].astype(float) for k in ("low", "high", "side"))
    _, h, lo, c = (x[:, i] for x in p.logs)
    if name in ("break", "rejection"):
        ok = (side > 0) & ((c[t] > high) & (c[t - 1] <= high) if name == "break" else
                           (c[t - 1] < low) & (h[t] >= low) & (c[t] < low))
        k = np.flatnonzero(ok)
        return (low[k[0]], high[k[0]]) if len(k) else None
    ok = (side < 0) & ((c[t] < low) & (c[t - 1] >= low) if name == "break_down" else
                       (c[t - 1] > high) & (lo[t] <= high) & (c[t] > high))
    k = np.flatnonzero(ok)
    return (-high[k[0]], -low[k[0]]) if len(k) else None


def read(p, row) -> list[Item]:
    """The checklist of one detection. ``row``: a line of the detections table."""
    name, t, i = row.rule, int(row.t), int(row.i)
    c, first = cut(p, t, i)
    if name in ("break", "break_down", "rejection", "bounce", "leave_zone", "air_above"):
        flip = name in ("break_down", "bounce")
        what = "break" if name == "break_down" else name
        return level(c.turned() if flip else c, what, zone_of(p, name, t, i),
                     p.get("volume_at")[t - 1, i].astype(float))
    same = TWIN.get(name, name)
    c = c.turned() if name in TWIN else c
    at = [v - first for v in json.loads(row.anchors).values()]
    if name in BANDS:
        a, sign = c.t - int(row.n), -1 if name in TWIN else 1
        up, lo = (row.u0, row.us), (row.l0, row.ls)
        if sign < 0:
            up, lo = (-lo[0], -lo[1]), (-up[0], -up[1])
        assert a >= 0
        return band(c, KIND[name], int(row.n), *up, *lo)
    if same == "double_bottom":
        return double(c, at[0], at[1], at[2])
    if same == "triple_bottom":
        return triple(c, at[0], at[1], at[2])
    if same == "inverse_head_shoulders":
        return shoulders(c, *at[:5])
    if same == "triangle":
        return triangle(c, at[0], at[1], at[2])
    if name == "base":
        return base(c, at[0])
    if same in ("flag", "pennant"):
        return flag(c, at[0], at[1], same == "pennant")
    if name == "cup":
        return cup(c, *at[:3])
    if name == "rounding_bottom":
        return rounding(c, at[0])
    return candle(c, same)
