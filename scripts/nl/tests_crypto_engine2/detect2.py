"""Recognition, version 2: rules propose shapes, a strict reader's checklist judges them.

    calls = scan(Series.of(open, high, low, close, volume), use=mask)

1. *Swings* of several sizes (multiples of the coin's own usual bar range) from one pass over the
   bars; a swing counts from the bar on which it is confirmed.
2. *Candidates*: tops and bottoms from the last swings, shapes between two lines from every pair of
   swing highs with every pair of swing lows, flags from the steepest run, bowls from two rims.
3. *Checklist*: every condition gives a value, passed or not, and a margin. Tolerances, each as
   [limit, ideal], are in ``config/research/crypto_engine2.yaml`` under ``detect2``.
4. *Quality* 0 to 100: a condition just met counts 50, one at its ideal 100.
5. *Stage*: k of the n necessary conditions are met at this bar. What can still come (the break, a
   further touch, more bars) is open, not failed. "Complete" only on the bar that closes beyond.
6. *One break, one name*: the best clean shape names the break, the others are second readings;
   then the same side of the same coin is silent for ten bars.

A pattern broken downward is its twin read upside down. The call at bar t uses bars up to t only;
the shape itself is built from bars up to t-1, bar t can only break it.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
import yaml

ALL = yaml.safe_load((Path(__file__).resolve().parents[3] / "config" / "research"
                      / "crypto_engine2.yaml").read_text())
RULES = os.environ.get("ENGINE2_RULES", "marks1")              # "stage1": as measured in STAGE1.md


def laid_over(base: dict, more: dict) -> dict:
    """``base`` with the numbers of ``more`` in their places."""
    return base | {k: laid_over(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict)
                   else v for k, v in more.items()}


CONFIG = ALL["detect2"] if RULES == "stage1" else laid_over(ALL["detect2"], ALL[RULES])
K = CONFIG

# the bullish name -> the name of its twin upside down
TURNED = {"inverse_head_shoulders": "head_shoulders", "double_bottom": "double_top",
          "triple_bottom": "triple_top", "ascending_triangle": "descending_triangle",
          "falling_wedge": "rising_wedge", "channel_down": "channel_up", "flag": "bear_flag",
          "symmetrical_triangle": "symmetrical_triangle", "rectangle": "rectangle",
          "pennant": "pennant"}
# triangles and wedges broken against the books; read upward they have the other name
AGAINST = {"descending_triangle": "ascending_triangle", "rising_wedge": "falling_wedge"}
KINDS = ("head_shoulders", "inverse_head_shoulders", "double_top", "double_bottom", "triple_top",
         "triple_bottom", "ascending_triangle", "descending_triangle", "symmetrical_triangle",
         "falling_wedge", "rising_wedge", "channel_down", "channel_up", "rectangle", "flag",
         "bear_flag", "pennant", "cup", "rounding_bottom")


def mirrored(name: str) -> str | None:
    """The name of a shape, read upward, once the chart is turned back; None: it has no twin."""
    return TURNED.get(name) or AGAINST.get(name)


def usual_side(name: str) -> int:
    """The side on which the books expect the break: 1 up, -1 down, 0 either."""
    own, twin = TURNED.get(name), {v for k, v in TURNED.items() if k != v}
    return 0 if own == name else -1 if name in twin else 1


# ------------------------------------------------------------------------------------ conditions
@dataclass(frozen=True)
class Item:
    """One condition. ``margin``: 1 or more is met, else the share of the limit that is reached.
    ``grade``: 0.5 at the limit, 1 at the ideal; None for a yes-or-no condition.
    ``needed`` False: usual in the books, not necessary. ``open_``: not met, but may still come."""

    key: str
    value: float
    margin: float
    grade: float | None
    needed: bool = True
    open_: bool = False

    @property
    def met(self) -> bool:
        return self.margin >= 1

    @property
    def failed(self) -> bool:
        return self.needed and not self.met and not self.open_


def steady(v) -> float:
    """Nine decimals. Dot products differ in the last digits with the place of an array in memory;
    without this the same bars could give another figure when more bars lie behind them."""
    return round(float(v), 9)


def _grade(v: float, limit: float, ideal: float) -> float:
    return min(max(0.5 + 0.5 * (v - limit) / (ideal - limit), 0.0), 1.0)


def least(key, v, rule, needed=True, grows=False) -> Item:
    v, (limit, ideal) = steady(v), rule
    if not np.isfinite(v):
        return Item(key, v, 0.0, 0.0, needed, False)
    m = v / limit
    return Item(key, v, m, _grade(v, limit, ideal), needed, grows and m < 1)


def most(key, v, rule, needed=True, grows=False) -> Item:
    v, (limit, ideal) = steady(v), rule
    if not np.isfinite(v):
        return Item(key, v, 0.0, 0.0, needed, False)
    m = limit / v if v > limit else 1.0
    return Item(key, v, m, _grade(v, limit, ideal), needed, grows and m < 1)


def between(key, v, rule, needed=True, grows=False) -> Item:
    """``rule``: [low, high]; ideal is the middle. ``grows``: too little may still become enough."""
    lo, hi = rule
    mid = (lo + hi) / 2
    a, b = least(key, v, (lo, mid), needed, grows), most(key, v, (hi, mid), needed)
    return a if a.margin < 1 or (b.margin >= 1 and a.grade < b.grade) else b


def true(key, ok, needed=True, grows=False) -> Item:
    return Item(key, float(bool(ok)), 1.0 if ok else 0.0, None, needed, grows and not ok)


def quality(items: list[Item]) -> float:
    """0 to 100: mean grade; a usual condition at a third of the weight, open ones left out."""
    pairs = [(1.0 if x.needed else K["usual_weight"], x.grade) for x in items
             if x.grade is not None and not (x.open_ and not x.met)]
    w = sum(a for a, _ in pairs)
    return 100 * sum(a * g for a, g in pairs) / w if w else 0.0


def verdict(items: list[Item]) -> str:
    """clean: nothing failed. borderline: at most two narrow misses. dropped: anything else."""
    miss = [x for x in items if x.failed]
    if not miss:
        return "clean"
    return "borderline" if len(miss) <= 2 and min(x.margin for x in miss) >= K["near"] else (
        "dropped")


# --------------------------------------------------------------------------------- bars and swings
def usual_range(high: np.ndarray, low: np.ndarray, n: int = 60) -> np.ndarray:
    """Median bar range of the ``n`` bars BEFORE each bar (log). The coin's measure of noise."""
    out = np.full(len(high), np.nan)
    if len(high) > n:
        w = np.lib.stride_tricks.sliding_window_view(high - low, n)
        out[n:] = np.median(w, axis=1)[:-1]
    return out


@dataclass
class Swings:
    """Turning points of one size: bar, +1 high or -1 low, bar on which it was confirmed."""

    bar: np.ndarray
    side: np.ndarray
    known: np.ndarray


def swings_of(high, low, unit, size: float) -> Swings:
    """A high counts once the price has fallen ``size`` usual ranges below it, a low likewise."""
    h, lo, need = high.tolist(), low.tolist(), (size * unit).tolist()
    top = bottom = side = 0
    out = []
    for k in range(len(h)):
        if not need[k] > 0:                                    # the usual range is not known yet
            top = bottom = k + 1 if k + 1 < len(h) else k
            continue
        if side >= 0 and h[k] >= h[top]:
            top = k
        if side <= 0 and lo[k] <= lo[bottom]:
            bottom = k
        if side >= 0 and k > top and h[top] - lo[k] >= need[k]:
            out.append((top, 1, k))
            side, bottom = -1, k
        elif side <= 0 and k > bottom and h[k] - lo[bottom] >= need[k]:
            out.append((bottom, -1, k))
            side, top = 1, k
    a = np.array(out, dtype=int).reshape(-1, 3)
    return Swings(a[:, 0], a[:, 1], a[:, 2])


def turns_in(high, low, a: int, b: int, size: float) -> list[tuple[int, int]]:
    """Swings of the bars a .. b with a size fixed in log price; both ends may be swings."""
    h, lo = high[a: b + 1].tolist(), low[a: b + 1].tolist()
    if not h or not size > 0:
        return []
    top = bottom = side = 0
    out = []
    for k in range(len(h)):
        if side >= 0 and h[k] >= h[top]:
            top = k
        if side <= 0 and lo[k] <= lo[bottom]:
            bottom = k
        if side >= 0 and k > top and h[top] - lo[k] >= size:
            out.append((a + top, 1))
            side, bottom = -1, k
        elif side <= 0 and k > bottom and h[k] - lo[bottom] >= size:
            out.append((a + bottom, -1))
            side, top = 1, k
    if side:
        out.append((a + top, 1) if side > 0 else (a + bottom, -1))
    return out


@dataclass
class Series:
    """One coin: logarithms of the prices, volume, usual range. Bars without a gap."""

    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    volume: np.ndarray
    unit: np.ndarray
    swings: dict = field(default_factory=dict)

    @classmethod
    def of(cls, open_, high, low, close, volume, logs: bool = False) -> Series:
        o, h, lo, c = (np.asarray(x, dtype=float) for x in (open_, high, low, close))
        if not logs:
            o, h, lo, c = (np.log(x) for x in (o, h, lo, c))
        s = cls(o, h, lo, c, np.asarray(volume, dtype=float), usual_range(h, lo))
        s.swings = {m: swings_of(h, lo, s.unit, m) for m in K["swings"]}
        return s

    def __len__(self) -> int:
        return len(self.close)

    def turned(self) -> Series:
        return Series(-self.open, -self.low, -self.high, -self.close, self.volume, self.unit,
                      {m: replace(z, side=-z.side) for m, z in self.swings.items()})


class View:
    """The bars 0 .. t of a series. Nothing after t can be reached through it. ``early``: hopeless
    candidates are given up before the whole checklist is read (tests and reports switch it off)."""

    def __init__(self, s: Series, t: int, early: bool = True):
        self.early = early
        e = t + 1
        self.o, self.h, self.l, self.c, self.v = (
            s.open[:e], s.high[:e], s.low[:e], s.close[:e], s.volume[:e])
        self.t, self.u, self._s = t, float(s.unit[t]), s.swings
        self.usual_volume = float(np.mean(self.v[max(0, t - 50): t])) if t else 1.0

    def points(self, size: float, last: int = 24) -> list[tuple[int, int]]:
        """The last swings known at t-1, and the running extreme after the last of them."""
        z, s = self._s[size], self.t - 1
        n = int(np.searchsorted(z.known, s, side="right"))
        if not n:
            return []
        a = max(0, n - last)
        out = list(zip(z.bar[a:n].tolist(), z.side[a:n].tolist(), strict=True))
        b, side = out[-1]
        if s > b:
            x = self.h[b + 1: s + 1] if side < 0 else -self.l[b + 1: s + 1]
            out.append((b + 1 + int(np.argmax(x)), -side))
        return out


@dataclass
class Shape:
    """A judged candidate, read as a pattern that breaks upward."""

    name: str
    items: list[Item]
    points: list[tuple[str, int, float]]                     # (what it is, bar, log price)
    lines: list[dict]                                        # what is drawn
    start: int
    step: str

    @property
    def complete(self) -> bool:
        return next(x.met for x in self.items if x.key == "close beyond the line")

    def settled(self) -> Shape:
        """After the break nothing can still come: what is open then has failed."""
        if self.complete:
            self.items = [replace(x, open_=False) for x in self.items]
        return self

    @property
    def quality(self) -> float:
        return quality(self.items)

    @property
    def verdict(self) -> str:
        return verdict(self.items)


@dataclass
class Call:
    """What the engine says at the close of bar t."""

    t: int
    name: str
    side: int                                                # +1 broken (or to break) upward
    complete: bool
    verdict: str
    quality: float
    k: int
    n: int
    step: str
    start: int
    items: list[Item]
    points: list
    lines: list
    others: list                                             # second readings: (name, quality)

    def plain(self) -> dict:
        return {k: ([x.__dict__ for x in v] if k == "items" else v)
                for k, v in self.__dict__.items()}


def line(what: str, a: int, pa: float, b: int, pb: float, touches=()) -> dict:
    return {"what": what, "a": int(a), "pa": steady(pa), "b": int(b), "pb": steady(pb),
            "touches": [int(k) for k in touches]}


# ------------------------------------------------------------------------------ common conditions
def before(c: View, x: int, level: float, height: float, length: int, r) -> tuple[list[Item], int]:
    """The move into a bottom at x: it came from above ``level`` and x is its lowest point."""
    n = int(np.clip(length, *K["before"]["bars"]))
    a = max(0, x - n)
    if a >= x:
        return [least("prior move", 0.0, r["prior"])], x
    k = a + int(np.argmax(c.h[a: x]))
    back = max(15, int(K["before"]["low_of"] * length))
    under = float(c.l[x] - c.l[max(0, x - back): x + 1].min())
    return [least("prior move", (c.h[k] - level) / height, r["prior"]),
            most("starts at a new low", under / height, K["before"]["new_low"])], k


def broke(c: View, level_now: float, level_before: float, last: int, leg: float) -> list[Item]:
    """The close beyond the line, for the first time, in time. ``last``: bar of the last swing."""
    t = c.t
    beyond = steady((c.c[t] - level_now) / c.u)
    return [
        Item("close beyond the line", beyond, 1.0 if beyond >= K["break"]["beyond"] else 0.0,
             None, True, beyond < K["break"]["beyond"]),
        true("first close beyond", c.c[t - 1] <= level_before + K["break"]["beyond"] * c.u),
        most("break comes in time", (t - last) / max(leg, 1), K["break"]["late"]),
        least("volume at the break", c.v[t] / max(c.usual_volume, 1e-12), K["break"]["volume"],
              False, True)]


def drying(c: View, early: slice, late: slice) -> Item:
    a, b = float(np.mean(c.v[early])), float(np.mean(c.v[late]))
    return most("volume dries up", b / a if a > 0 else np.nan, K["break"]["drying"], False)


def spike(c: View, x: int, height: float) -> Item:
    """A low that is one shadow is no low a reader trusts."""
    return most("not a single spike", _wick(c, x) / height, K["before"]["spike"])


# ------------------------------------------------------------------------------- tops and bottoms
def double(c: View, x: int, m: int, y: int) -> Shape | None:
    r, t = K["double"], c.t
    one, two, top = float(c.l[x]), float(c.l[y]), float(c.h[m])
    height = top - (one + two) / 2
    if not height > 0:
        return None
    if c.early and (height < K["near"] * r["size"][0] * c.u or c.l[y: t].min() < two
                    or abs(one - two) > r["level"][0] / K["near"] * height):
        return None
    lows = [k for k, s in turns_in(c.h, c.l, x, y, r["zigzag"] * height) if s < 0]
    if "same_level" in r:                                      # one well above the two is no third
        lows = [k for k in lows if (float(c.l[k]) - (one + two) / 2) / height <= r["same_level"]]
    over = float((c.h[x: t].max() - top) / height)
    prior, k = before(c, x, top, height, y - x, r)
    items = [
        *prior,
        most("lows on one level", abs(one - two) / height, r["level"]),
        least("lows far enough apart", y - x, r["apart"]),
        least("height against noise", height / c.u, r["size"], grows=False),
        most("two lows and no third", len(lows), (2, 1)),
        most("no higher high skipped", over, r["over"]),
        most("no lower low skipped", (min(one, two) - float(c.l[x: t].min())) / height, r["over"]),
        between("neck in the middle", (m - x) / (y - x), r["neck_at"]),
        spike(c, x, height), spike(c, y, height),
        least("last low has held", t - y, K["held"], grows=True),
        *broke(c, top, top, y, y - x),
        drying(c, slice(max(0, x - 2), x + 3), slice(y - 2, min(y + 3, t)))]
    return Shape("double_bottom", items,
                 [("low", x, one), ("neck", m, top), ("low", y, two)],
                 [line("move", k, c.h[k], x, one), line("neck", x, top, t, top, [m]),
                  line("level", x, (one + two) / 2, y, (one + two) / 2, [x, y])],
                 x, "second low")


def triple(c: View, x: int, a: int, y: int, b: int, z: int) -> Shape | None:
    r, t = K["triple"], c.t
    three = c.l[[x, y, z]]
    one, two = float(c.h[a]), float(c.h[b])
    top, mean = max(one, two), float(three.mean())
    height = top - mean
    if not height > 0:
        return None
    if c.early and (height < K["near"] * r["size"][0] * c.u or c.l[z: t].min() < c.l[z]
                    or three.max() - three.min() > r["level"][0] / K["near"] * height):
        return None
    lows = [k for k, s in turns_in(c.h, c.l, x, z, r["zigzag"] * height) if s < 0]
    gaps = (y - x, z - y)
    prior, k = before(c, x, top, height, z - x, r)
    items = [
        *prior,
        most("lows on one level", (three.max() - three.min()) / height, r["level"]),
        least("lows far enough apart", min(gaps), r["apart"]),
        most("even spacing", max(gaps) / min(gaps), r["spacing"]),
        least("both rallies between them", (min(one, two) - mean) / height, r["inner"]),
        *([most("both rallies end on one level", abs(one - two) / height, r["necks"]),
           most("middle low reaches the level", (float(three[1]) - float(three[0] + three[2]) / 2)
                / height, r["middle"])] if "necks" in r else []),
        between("exactly three lows", len(lows), (2.9, 3.1)),
        least("height against noise", height / c.u, r["size"]),
        most("no higher high skipped", (c.h[x: t].max() - top) / height, r["over"]),
        most("no lower low skipped", (three.min() - float(c.l[x: t].min())) / height, r["over"]),
        spike(c, x, height), spike(c, y, height), spike(c, z, height),
        least("last low has held", t - z, K["held"], grows=True),
        *broke(c, top, top, z, z - y),
        drying(c, slice(max(0, x - 2), x + 3), slice(z - 2, min(z + 3, t)))]
    return Shape("triple_bottom", items,
                 [("low", x, float(c.l[x])), ("neck", a, one), ("low", y, float(c.l[y])),
                  ("neck", b, two), ("low", z, float(c.l[z]))],
                 [line("move", k, c.h[k], x, c.l[x]),
                  line("neck", x, top, t, top, [a if one >= two else b]),
                  line("level", x, mean, z, mean, [x, y, z])], x, "third low")


def shoulders(c: View, x: int, a: int, y: int, b: int, z: int | None) -> Shape | None:
    """Left shoulder x, head y, right shoulder z (None: not there yet), neckline through a and b."""
    r, t = K["shoulders"], c.t
    slope = float(c.h[b] - c.h[a]) / (b - a)

    def neck(j):
        return float(c.h[a]) + slope * (j - a)
    height = neck(y) - float(c.l[y])
    if not height > 0 or (c.early and height < K["near"] * r["size"][0] * c.u):
        return None
    left = neck(x) - float(c.l[x])
    end = z if z is not None else t - 1
    right = neck(end) - float(c.l[b: t].min())
    if c.early and left < K["near"] * r["least"][0] * height:
        return None
    if c.early and z is not None and (c.l[z: t].min() < c.l[z]
                                      or right < K["near"] * r["least"][0] * height):
        return None
    # a second head: a rally inside the head that comes close to the neckline again
    # (the first and the last high of the stretch are the two points of the neckline)
    inner = [k for k, s in turns_in(c.h, c.l, a, b, r["zigzag"] * height) if s > 0][1:-1]
    split = max(((float(c.h[k]) - float(c.l[y])) / (neck(k) - float(c.l[y])) for k in inner),
                default=0.0)
    bars = np.arange(x, t)
    poke = float((c.c[x: t] - (c.h[a] + slope * (bars - a))).max()) / height
    span = (z if z is not None else 2 * y - x) - x
    prior, k = before(c, x, neck(x), height, span, r)
    far = float(c.l[max(0, x - span // 2): t].min())
    items = [
        *prior,
        true("head is the lowest of all", far >= c.l[y] - 1e-12),
        most("neckline not steep", abs(slope) * (b - a) / height, r["neckline"]),
        most("price stays under the neckline", poke, r["poke"]),
        least("left shoulder is a swing", left / height, r["least"]),
        least("height against noise", height / c.u, r["size"]),
        most("one head and no second", split, r["split"]),
        spike(c, y, height)]
    if "wick" in r:                                            # a shoulder that is one shadow
        items.append(most("left shoulder is no mere shadow", _wick(c, x) / left, r["wick"]))
    done = z is not None
    skipped = float(c.l[x] - c.l[x: a + 1].min())              # a deeper low inside a shoulder
    if done:
        skipped = max(skipped, float(c.l[z] - c.l[b: t].min()))
    items.append(most("no lower low skipped", skipped / height, r["poke"]))
    items += [
        most("head stands out", max(left, right) / height, r["deepest"]),
        least("right shoulder is a swing", right / height, r["least"], grows=not done),
        Item("shoulders alike", *_alike(left, right, height, r["alike"]), True, False) if done
        else true("shoulders alike", False, grows=True)]
    if done:
        gaps = (y - x, z - y)
        if "clear" in r:                                       # in price, not from the neckline
            nearer = min(float(c.l[x]), float(c.l[z])) - float(c.l[y])
            items.append(least("head beyond both shoulders", nearer / height, r["clear"]))
        items += [
            most("time symmetry", max(gaps) / min(gaps), r["time"]),
            least("long enough", z - x, r["bars"]),
            least("both shoulders have a width", min(a - x, z - b), r["width"]),
            least("right shoulder takes its time", (t - b) / (z - x), r["last"], grows=True),
            spike(c, z, height),
            least("last low has held", t - z, K["held"], grows=True),
            *broke(c, neck(t), neck(t - 1), z, z - y),
            drying(c, slice(max(0, x - 2), y + 3), slice(z - 2, min(z + 3, t)))]
    else:
        items += [true(k_, False, grows=True) for k_ in (
            "time symmetry", "long enough", "both shoulders have a width",
            "right shoulder takes its time", "last low has held",
            "close beyond the line")]
        items += [true("first close beyond", c.c[t] <= neck(t)),
                  most("break comes in time", (t - y) / (y - x), K["break"]["late"])]
    pts = [("shoulder", x, float(c.l[x])), ("neck", a, float(c.h[a])), ("head", y, float(c.l[y])),
           ("neck", b, float(c.h[b]))] + ([("shoulder", z, float(c.l[z]))] if done else [])
    return Shape("inverse_head_shoulders", items, pts,
                 [line("move", k, c.h[k], x, c.l[x]),
                  line("neck", x, neck(x), t, neck(t), [a, b])],
                 x, "right shoulder" if done else "second trough")


def _wick(c: View, x: int) -> float:
    """How far the low at x lies under every close beside it."""
    return float(c.c[max(0, x - 2): min(x + 3, c.t)].min() - c.l[x])


def _alike(left, right, height, rule):
    q = most("", abs(left - right) / height, rule)
    return q.value, q.margin, q.grade


# -------------------------------------------------------------------------- shapes between lines
def _reach(c: View, z: list, u: tuple, w: tuple, near) -> tuple[list, list, int, int]:
    """(highs at the upper line, lows at the lower, swings in all, changes of side). ``u``, ``w``:
    (value at bar 0, slope) of the lines. The run into the break is no touch of the line it breaks,
    and a lone shadow far from every close is none either."""
    z = [(k, s) for k, s in z if not (s > 0 and k > c.t - 3)]
    far = K["bands"]["shadow"] / K["bands"]["touch"]
    up = [k for k, s in z if s > 0 and abs(c.h[k] - u[0] - u[1] * k) <= near(k)
          and c.h[k] - c.c[max(k - 1, 0): min(k + 2, c.t)].max() <= far * near(k)]
    lo = [k for k, s in z if s < 0 and abs(c.l[k] - w[0] - w[1] * k) <= near(k)
          and c.c[max(k - 1, 0): min(k + 2, c.t)].min() - c.l[k] <= far * near(k)]
    order, turns, last = sorted([(k, 1) for k in up] + [(k, -1) for k in lo]), 0, 0
    for _, s in order:
        turns, last = turns + (s != last), s
    return up, lo, len(z), turns


def _apart(at: list, gap: float) -> int:
    """How many touches, those closer than ``gap`` bars to the one before counted once."""
    n, last = 0, -np.inf
    for k in at:
        if k - last >= gap:
            n, last = n + 1, k
    return n


def _fit(x: list, y: np.ndarray) -> tuple[float, float]:
    """(value at bar 0, slope) of the least-squares line."""
    y = y.tolist()
    mx, my = sum(x) / len(x), sum(y) / len(y)
    s = sum((a - mx) * (b - my) for a, b in zip(x, y, strict=True)) / sum((a - mx) ** 2 for a in x)
    return steady(my - s * mx), round(s, 12)


def band_name(up: float, lo: float) -> str | None:
    """From the moves of both lines over the pattern, in shares of its opening width."""
    r = K["bands"]
    flat, shrink = r["flat"], 1 + up - lo
    if r["parallel"][0] <= shrink <= r["parallel"][1]:
        if max(abs(up), abs(lo)) <= flat:
            return "rectangle"
        return "channel_down" if min(-up, -lo) >= r["tilt_least"] else None
    if not 0 < shrink <= r["shrinks"][0] / K["near"]:
        return None
    if abs(up) <= flat and lo > flat:
        return "ascending_triangle"
    if up < -flat and lo > flat:
        return "symmetrical_triangle"
    if up < -flat and lo < -flat:
        return "falling_wedge"
    if K.get("either_side"):
        if up < -flat and abs(lo) <= flat:
            return "descending_triangle"
        if up > flat and lo > flat:
            return "rising_wedge"
    return None


def band(c: View, hs: tuple[int, int], ls: tuple[int, int]) -> Shape | None:
    """Two lines, first through two swing highs and two swing lows, then through all they touch."""
    r, t = K["bands"], c.t
    a = min(hs[0], ls[0])                                      # it starts at the first touch
    n = t - a
    if not K["shortest"] <= n <= K["longest"]:
        return None
    if c.early and abs(hs[0] - ls[0]) > r["first"][0] / K["near"] * n:
        return None                                            # one line begins far too late
    u0, us = _fit(hs, c.h[list(hs)])
    l0, sl = _fit(ls, c.l[list(ls)])
    w = (u0 - l0) + (us - sl) * (a + (n - 1) / 2)
    if not w > (K["near"] * r["size"]["channel_down"][0] * c.u * 0.8 if c.early else 0):
        return None
    z = turns_in(c.h, c.l, a, t - 1, r["zigzag"] * w)

    def near(k):                                               # a share of the width at that bar
        return max(r["touch"] * ((u0 - l0) + (us - sl) * k), r["touch_least"] * c.u)
    for _ in range(2):                                         # refit through what they touch
        up, lo, _, _ = _reach(c, z, (u0, us), (l0, sl), near)
        if len(up) < 2 or len(lo) < 2 or up[-1] - up[0] < 5 or lo[-1] - lo[0] < 5:
            if c.early:
                return None
            break
        u0, us = _fit(up, c.h[up])
        l0, sl = _fit(lo, c.l[lo])
    return between_lines(c, a, u0, us, l0, sl, z)


def between_lines(c: View, a: int, u0: float, us: float, l0: float, sl: float, z=None,
                  name: str | None = None) -> Shape | None:
    """The checklist of two given lines (values at bar 0 and slopes) from bar ``a`` on. ``name``:
    judge them as this shape, whatever they look like (for the lines of another engine)."""
    r, t = K["bands"], c.t
    n = t - a
    w = (u0 - l0) + (us - sl) * (a + (n - 1) / 2)

    def near(k):                                               # a share of the width at that bar
        return max(r["touch"] * ((u0 - l0) + (us - sl) * k), r["touch_least"] * c.u)
    z = turns_in(c.h, c.l, a, t - 1, r["zigzag"] * w) if z is None else z
    begin = (u0 + us * a) - (l0 + sl * a)
    end = begin + (us - sl) * (n - 1)
    if begin <= 0 or end <= 0 or not w > 0:
        return None
    name = name or band_name(us * (n - 1) / begin, sl * (n - 1) / begin)
    if name is None:
        return None
    twin = AGAINST.get(name, name)                             # whose limits it shares
    up, lo, many, turns = _reach(c, z, (u0, us), (l0, sl), near)
    if c.early and (len(up) < 2 or len(lo) < 2):
        return None
    x = np.arange(a, t)
    upper, lower = u0 + us * x, l0 + sl * x
    outside = max(float((c.c[a: t] - upper).max()), float((lower - c.c[a: t]).max())) / w
    poke = int(((c.h[a: t] - upper > r["poke_by"] * w) | (lower - c.l[a: t] > r["poke_by"] * w))
               .sum())
    if c.early and outside > r["outside"][0] / K["near"]:
        return None
    n_up, n_lo = (_apart(q, max(3, r["touch_gap"] * n)) for q in (up, lo))
    first = max(q[0] if q else t for q in (up, lo)) - a
    gap = max(np.diff([a, *q, t]).max() for q in (up, lo))
    tall = w if name in ("rectangle", "channel_down") else begin
    items = [
        least("both lines touched twice", min(n_up, n_lo), r["each"], grows=True),
        least("touches in all", n_up + n_lo, r["together"], grows=True),
        least("price swings from side to side", turns, r["turns"], grows=True),
        least("the swings reach the lines", (len(up) + len(lo)) / max(many, 1), r["reach"]),
        most("both lines touched early", first / n, r["first"], grows=True),
        most("no long stretch without a touch", gap / n, r["gap"]),
        most("closes stay inside", outside, r["outside"]),
        most("few shadows through the lines", poke, r["pokes"]),
        least("long enough", n, r["bars"][twin], grows=True),
        least("height against noise", tall / c.u, r["size"][twin])]
    if "far" in r:                                             # one shadow right across the shape
        items.append(most("no shadow far beyond the lines", max(
            float((c.h[a: t] - upper).max()), float((lower - c.l[a: t]).max())) / w, r["far"]))
    if name == "rectangle":
        items.append(most("lines level", max(abs(us), abs(sl)) * (n - 1) / w, r["level"]))
    elif name == "channel_down":
        items += [between("lines parallel", end / begin, r["parallel"]),
                  least("channel slopes", abs(us + sl) / 2 * (n - 1) / w, r["tilt"], grows=True)]
    else:
        items += [most("lines converge", end / begin, r["shrinks"], grows=True),
                  between("break before the tip", (n - 1) * (sl - us) / begin, r["apex"],
                          grows=True)]
        # the first touch ends the move into the shape; if the price had not come from the other
        # line, the first leg is that move and not part of the shape
        back = slice(max(0, a - max(5, n // 3)), a + 1)
        room = (float(c.h[back].max()) - (l0 + sl * a) if c.l[a] - (l0 + sl * a) <= near(a)
                else (u0 + us * a) - float(c.l[back].min())) / begin
        items.append(least("begins after the move into it", room, r["enters"]))
        if twin == "ascending_triangle":
            slope = sl if name == twin else -us
            items.append(least("lows rise", slope * (n - 1) / begin, r["rises"], grows=True))
    items += broke(c, u0 + us * t, u0 + us * (t - 1), max([a, *up, *lo]), 0.5 * n)
    items.append(drying(c, slice(a, a + n // 2), slice(a + n // 2, t)))
    pts = sorted([("touch", k, float(c.h[k])) for k in up] + [("touch", k, float(c.l[k]))
                                                             for k in lo], key=lambda q: q[1])
    return Shape(name, items, pts,
                 [line("upper", a, u0 + us * a, t, u0 + us * t, up),
                  line("lower", a, l0 + sl * a, t, l0 + sl * t, lo)], a, f"touch {n_up + n_lo}")


# ------------------------------------------------------------------------------- flags and bowls
def flag(c: View, foot: int, p: int, converge: bool, long_: bool = False) -> Shape | None:
    """``long_``: a run of up to ``pole_bars`` and a pause of several weeks, with limits of its
    own; a reader still calls it a flag, the books rather a channel or rectangle after a rise."""
    r, t = K["flag"] | (K["flag"]["long"] if long_ else {}), c.t
    pole = float(c.h[p] - c.l[foot])
    m = t - 1 - p
    if m < 3 or pole < K["near"] * r["size"][0] * c.u:
        return None
    h, lo, cl = c.h[p + 1: t], c.l[p + 1: t], c.c[p + 1: t]
    if float(c.h[p] - lo.min()) > r["give_back"][0] / K["near"] * pole or h.max() > c.h[p]:
        return None
    way = c.c[foot: p + 1]
    straight = float(way[-1] - way[0]) / max(float(np.abs(np.diff(way)).sum()), 1e-9)
    solid = float(c.c[max(p - 1, 0): p + 2].max() - c.c[max(foot - 1, 0): foot + 2].min())
    a = max(0, foot - r["rest_bars"])
    fell = float(c.h[a: foot + 1].max() - c.l[foot])
    x = np.arange(m) - (m - 1) / 2
    xx = float(x @ x)
    sh, sl, sc = (float(v @ x) / xx for v in (h, lo, cl))
    rh, rl = h - h.mean() - sh * x, lo - lo.mean() - sl * x
    mean = max(float(h.mean() - lo.mean()), 1e-9)
    begin, end = mean - (sh - sl) * (m - 1) / 2, mean + (sh - sl) * (m - 1) / 2
    tilt = min(-sh, sl) * (m - 1) / max(begin, 1e-9)           # both lines have to slope
    narrows = sh < 0 < sl and tilt >= r.get("tilt", [0.0])[0]
    if long_ and not 1 <= m / (p - foot) <= r["pause_to_pole"]:
        return None
    items = [
        least("pole against noise", pole / c.u, r["size"]),
        least("pole is a straight run", straight, r["straight"]),
        least("pole of closes, not of a spike", solid / pole, r["solid"]),
        least("pole is steep", pole / c.u / (p - foot), r["steep"]),
        most("pole is no mere rebound", fell / pole, r["rebound"]),
        most("gives back at most half", float(c.h[p] - lo.min()) / pole, r["give_back"]),
        between("pause neither short nor long", m, r["bars_pennant" if converge else "bars"],
                grows=True),
        most("flag narrow against the pole", (mean + float(rh.max() - rl.min())) / pole,
             r["width"]),
        most("orderly, between two lines", float(max(np.ptp(rh), np.ptp(rl))) / pole,
             r["residual"])]
    if converge:
        items += [true("highs fall and lows rise", narrows, grows=True),
                  most("lines converge", max(end, 0) / max(begin, 1e-9), r["converge"],
                       grows=True)]
    else:
        items.append(most("drifts sideways or back", sc * (m - 1) / pole, r["drift"]))
        items.append(true("not a pennant", not (narrows and end <= r["converge"][0] * begin)))
        if long_:                                              # weeks of pause need two lines
            z = turns_in(c.h, c.l, p, t - 1, 0.5 * mean)
            ups, los = (sum(s == side for _, s in z) for side in (1, -1))
            items.append(least("price swings from side to side", min(ups, los), r["swings"],
                               grows=True))
    at = float(h.mean()) + float(rh.max()), float(lo.mean()) + float(rl.min())
    e0, e1 = -(m - 1) / 2, (m + 1) / 2
    level = max(at[0] + sh * e1, float(h[-r["leaves"]:].max()))   # the line and the last bars
    items += broke(c, level, level, p, r["bars"][1])
    items.append(drying(c, slice(foot, p + 1), slice(p + 1, t)))
    name = "pennant" if converge and not K.get("pennant_is_flag") else "flag"
    return Shape(name, items,
                 [("foot", foot, float(c.l[foot])), ("top", p, float(c.h[p]))],
                 [line("pole", foot, c.l[foot], p, c.h[p]),
                  line("upper", p + 1, at[0] + sh * e0, t, at[0] + sh * e1,
                       [p + 1 + int(np.argmax(rh))]),
                  line("lower", p + 1, at[1] + sl * e0, t, at[1] + sl * e1,
                       [p + 1 + int(np.argmin(rl))])], foot,
                 f"pause of {m} bars" + (", narrowing" if converge and name == "flag" else ""))


def _bowl(c: View, a: int, b: int, rim: float) -> tuple[float, float, float]:
    """(share of closes in the lowest third, fit of a parabola open to the top, its low's place)."""
    y = c.c[a: b + 1]
    x = np.linspace(-1, 1, len(y))
    w = np.polyfit(x, y, 2)
    rest = float(((y - np.polyval(w, x)) ** 2).sum()) / max(float(((y - y.mean()) ** 2).sum()),
                                                            1e-12)
    floor = float(c.l[a: b + 1].min())
    return (float((y <= floor + (rim - floor) / 3).mean()), 1 - rest if w[0] > 0 else 0.0,
            float(-w[1] / (2 * w[0]) + 1) / 2 if w[0] > 0 else 0.0)


def _curve(c: View, a: int, b: int) -> dict:
    """The bowl as it is drawn."""
    x = np.arange(a, b + 1)
    w = np.polyfit(x - a, c.c[a: b + 1], 2)
    at = np.unique(np.linspace(a, b, 12).astype(int))
    return line("bowl", a, c.h[a], b, c.h[b]) | {
        "curve": [[int(k), steady(np.polyval(w, k - a))] for k in at]}


def cup(c: View, left: int, right: int) -> Shape | None:
    r, t = K["cup"], c.t
    one, two = float(c.h[left]), float(c.h[right])
    rim = min(one, two)
    low = left + int(np.argmin(c.l[left: right + 1]))
    depth = rim - float(c.l[low])
    m = t - 1 - right
    if m < 2 or depth < K["near"] * r["size"][0] * c.u or abs(one - two) > r["rims"][0] / K[
            "near"] * depth or right - left < K["near"] * r["length"][0]:
        return None
    round_, fit, at = _bowl(c, left, right, rim)
    a = max(0, left - max(30, right - left))
    k = a + int(np.argmin(c.c[a: left + 1]))
    spikes = max(float(c.h[j] - c.c[max(j - 2, 0): min(j + 3, t)].max()) for j in (left, right))
    edge = float(c.h[min(right + 3, t - 1): t].max())           # the two bars after it are the rim
    items = [
        least("prior move", (one - float(c.c[k])) / depth, r["prior"]),
        least("height against noise", depth / c.u, r["size"]),
        between("cup of 20 to 120 bars", right - left, r["length"]),
        most("rims are no single spikes", spikes / depth, r["spike"]),
        most("rims on one level", abs(one - two) / depth, r["rims"]),
        least("round, not a V", round_, r["round"]),
        least("a bowl fits", fit, r["fit"]),
        between("bottom in the middle", at, r["bottom_at"]),
        between("lowest bar inside the bowl", (low - left) / (right - left), r["floor_at"]),
        most("nothing above the rims", (float(c.h[left + 1: t].max()) - max(one, two)) / depth,
             r["over"]),
        most("handle shallow", (two - float(c.l[right + 1: t].min())) / depth, r["handle"]),
        least("handle has formed", m, r["handle_least"], grows=True),
        most("handle shorter than the cup", m / (right - left), r["handle_bars"]),
        *broke(c, edge, edge, right, right - left),
        drying(c, slice(left, low + 1), slice(low, t))]
    return Shape("cup", items, [("rim", left, one), ("floor", low, float(c.l[low])),
                                ("rim", right, two)],
                 [line("move", k, c.c[k], left, one), _curve(c, left, right),
                  line("upper", right, two, t, edge, [right])], left, "handle")


def rounding(c: View, left: int) -> Shape | None:
    r, t = K["rounding"], c.t
    rim = float(c.h[left])
    n = t - left
    low = left + int(np.argmin(c.l[left: t]))
    depth = rim - float(c.l[low])
    if n < K["near"] * r["length"][0] or depth < K["near"] * r["size"][0] * c.u:
        return None
    round_, fit, at = _bowl(c, left, t - 1, rim)
    if fit < K["near"] * r["fit"][0]:
        return None
    a = max(0, left - n // 3)
    back = float(c.c[max(left, t - 3): t].max() - c.l[low]) / depth
    items = [
        least("height against noise", depth / c.u, r["size"]),
        between("bowl of 25 to 120 bars", n, r["length"], grows=True),
        least("a bowl fits", fit, r["fit"]),
        least("round, not a V", round_, r["round"]),
        between("bottom in the middle", at, r["bottom_at"]),
        between("lowest bar inside the bowl", (low - left) / n, r["floor_at"]),
        most("left rim is a peak", (float(c.h[a: t].max()) - rim) / depth, r["over"]),
        most("rims are no single spikes", (rim - float(c.c[max(left - 2, 0): left + 3].max()))
             / depth, r["spike"]),
        least("back near the rim", back, r["back"], grows=True),
        *broke(c, rim, rim, low, low - left),
        drying(c, slice(left, low + 1), slice(low, t))]
    return Shape("rounding_bottom", items,
                 [("rim", left, rim), ("floor", low, float(c.l[low]))],
                 [_curve(c, left, t - 1), line("neck", left, rim, t, rim, [left])], left,
                 "back near the rim")


# -------------------------------------------------------------------------------------- proposals
def propose(c: View, breaking: bool, pauses: bool = False) -> list[Shape]:
    """Every judged candidate at bar t, read upward. ``breaking``: only what bar t breaks.
    ``pauses``: only shapes between two lines and flags."""
    out: dict = {}

    def add(key, make, *a):
        if key not in out:
            out[key] = make(*a)
    t, now = c.t, float(c.c[c.t])
    room = K["break"]["beyond"] * c.u
    for size in K["swings"]:
        z = [(k, s) for k, s in c.points(size) if t - k <= K["longest"]]
        lows, highs = [k for k, s in z if s < 0], [k for k, s in z if s > 0]
        _bands(c, highs[-K["bands"]["last"]:], lows[-K["bands"]["last"]:], breaking, add)
        if pauses:
            continue
        _lows(c, lows[-K["last_lows"]:], highs, breaking, now - room, add)
        if size >= K["bowl_swings"]:
            for j, right in enumerate(highs[::-1][:3]):
                if t - right > K["cup"]["handle_most"]:
                    break
                for left in highs[: len(highs) - 1 - j]:
                    if not breaking or now >= c.h[min(right + 3, t - 1): t].max() + room:
                        add(("cup", left, right), cup, c, left, right)
            for left in highs:
                if not breaking or now >= c.h[left] + room:
                    add(("rounding", left), rounding, c, left)
    lo, hi = K["flag"]["bars"]
    if t > hi + 15:
        p = t - 1 - hi + int(np.argmax(c.h[t - 1 - hi: t - lo]))
        for back in K["flag"]["pole_bars"]:
            foot = p - back + int(np.argmin(c.l[p - back: p]))
            if p - foot >= 2:
                for conv in (False, True):
                    add(("flag", foot, p, conv), flag, c, foot, p, conv)
    if "long" in K["flag"] and t > K["warm"] // 2:
        lo, hi = K["flag"]["long"]["bars"]
        for a, b in ((lo, (lo + hi) // 2), ((lo + hi) // 2, hi)):  # the top of either half
            p = t - 1 - b + int(np.argmax(c.h[t - 1 - b: t - a]))
            for back in K["flag"]["long"]["pole_bars"]:
                foot = p - back + int(np.argmin(c.l[p - back: p]))
                if p - foot >= K["flag"]["long"]["least_pole"]:
                    add(("long flag", foot, p), flag, c, foot, p, False, True)
    return [s.settled() for s in out.values() if s is not None]


def _lows(c: View, lows: list, highs: list, breaking: bool, reach: float, add) -> None:
    """Tops and bottoms from the last swing lows of one size. Smaller swings may lie between the
    lows that are meant; whether they spoil the shape is for the checklist to say."""
    t = c.t

    def top(p, q):
        return p + 1 + int(np.argmax(c.h[p + 1: q]))
    n = len(lows)
    for j in range(max(1, n - 2), n):                          # the last low or the one before it
        y = lows[j]
        for x in lows[:j]:
            if y - x <= 3:
                continue
            m = top(x, y)
            if (not breaking or reach >= c.h[m]) and abs(c.l[x] - c.l[y]) < 0.5 * (
                    c.h[m] - min(c.l[x], c.l[y])):
                add(("double", x, y), double, c, x, m, y)
        for i in range(1, j):
            mid = lows[i]
            if y - mid <= 3:
                continue
            b = top(mid, y)
            for x in lows[:i]:
                if mid - x <= 3:
                    continue
                a = top(x, mid)
                if c.l[mid] < min(c.l[x], c.l[y]):
                    if not breaking or reach >= c.h[a] + (c.h[b] - c.h[a]) * (t - a) / (b - a):
                        add(("shoulders", x, mid, y), shoulders, c, x, a, mid, b, y)
                if not breaking or reach >= max(c.h[a], c.h[b]):
                    add(("triple", x, mid, y), triple, c, x, a, mid, b, y)
    if not breaking and n > 1 and highs:
        b = highs[-1]
        y = min(lows, key=lambda k: c.l[k])
        for x in lows[: lows.index(y)]:
            if b > y + 1 and y - x > 2:
                add(("shoulders", x, y, None), shoulders, c, x, top(x, y), y, b, None)


def _bands(c: View, highs: list, lows: list, breaking: bool, add) -> None:
    """Pairs of swing highs whose line holds the closes, with pairs of swing lows likewise."""
    t = c.t
    slack = K["bands"]["outside"][0] / K["near"]

    def pairs(at: list, y: np.ndarray, side: int) -> list:
        good = []
        for i, a in enumerate(at[:-1]):
            seen = float(c.h[a: t].max() - c.l[a: t].min())
            for b in at[i + 1:]:
                if b - a < 5:
                    continue
                g = float(y[b] - y[a]) / (b - a)
                if side > 0 and breaking:
                    # the refit moves the line a little: a loose test here, the strict one later
                    if c.c[t] < y[a] + g * (t - a) - 0.5 * c.u:
                        continue
                over = side * (c.c[a: t] - (y[a] + g * np.arange(t - a)))
                if over.max() <= slack * seen:
                    good.append((a, b))
        return good
    if len(highs) < 2 or len(lows) < 2:
        return
    ups = pairs(highs, c.h, 1)
    if not ups:
        return
    downs = pairs(lows, c.l, -1)
    for p in ups:
        for q in downs:
            add(("band", *p, *q), band, c, p, q)


# ------------------------------------------------------------------------------------------ scan
def _call(c: View, best: Shape, others: list[Shape], turned: bool, complete: bool) -> Call:
    sign = -1 if turned else 1
    needed = [x for x in best.items if x.needed]
    names = {}
    for s in others:
        name = mirrored(s.name) if turned else s.name
        names[name] = max(names.get(name, 0.0), round(s.quality, 1))
    own = mirrored(best.name) if turned else best.name
    names.pop(own, None)

    def flip(d: dict) -> dict:
        d = d | {"pa": sign * d["pa"], "pb": sign * d["pb"]}
        return d | {"curve": [[k, sign * p] for k, p in d["curve"]]} if "curve" in d else d
    return Call(c.t, own, sign, complete, best.verdict, round(best.quality, 1),
                sum(x.met for x in needed), len(needed), "break" if complete else best.step,
                best.start, best.items, [(w, k, sign * p) for w, k, p in best.points],
                [flip(d) for d in best.lines], sorted(names.items(), key=lambda q: -q[1]))


def allowed(name: str, turned: bool) -> bool:
    own = mirrored(name) if turned else name
    return own is not None and own not in K["dropped"]


# conditions that make the name: while one of them is open the shape is something else
NAMING = {"highs fall and lows rise", "lines converge", "lows rise", "channel slopes"}


def shown(s: Shape) -> bool:
    """May a forming shape be shown under its name? A pennant whose lines run side by side is a
    flag, head and shoulders without the right shoulder are a peak, and a triangle that has not
    broken is expected on the side of the books."""
    if K.get("name_first") and (s.step == "second trough" or s.name in AGAINST or any(
            x.key in NAMING and not x.met for x in s.items)):
        return False
    return True


def at_bar(c: View, turned: bool, breaking: bool, grades=("clean",), pauses=False) -> list[Shape]:
    """Judged shapes of the wanted verdicts at one bar, best quality first."""
    with np.errstate(all="ignore"):
        got = [s for s in propose(c, breaking, pauses) if allowed(s.name, turned)
               and s.complete is breaking and s.verdict in grades and (breaking or shown(s))]
    return sorted(got, key=lambda s: (grades.index(s.verdict), -s.quality - K["first"].get(
        s.name, 0), s.name, s.start))


def scan(s: Series, use: np.ndarray | None = None, forming: bool = False,
         grades=("clean",)) -> list[Call]:
    """All calls of a series, in order of time.

    Complete ones: the best clean shape that bar t breaks; silence of ``quiet`` bars on that side.
    ``forming``: also the first bar at which a forming pattern is seen under a name; a name is not
    repeated on the same side for ``quiet`` bars, nor after its break while that is silent."""
    out, quiet = [], K["quiet"]
    sides = (s, s.turned())
    done, seen = [-quiet - 1] * 2, [{}, {}]
    for t in range(K["warm"], len(s)):
        if (use is not None and not use[t]) or not s.unit[t] > 0:
            continue
        for j, side in enumerate(sides):
            if t - done[j] <= quiet:
                continue
            c = View(side, t)
            if side.close[t] > side.high[t - K["break"]["leaves"]: t].max():
                got = at_bar(c, j == 1, True, grades)
                if got:
                    out.append(_call(c, got[0], got[1:], j == 1, True))
                    done[j] = t
                    continue
            if forming:
                got = at_bar(c, j == 1, False)
                if got and t - seen[j].get(got[0].name, -quiet - 1) > quiet:
                    out.append(_call(c, got[0], got[1:], j == 1, False))
                if got:
                    seen[j][got[0].name] = t
    return out
