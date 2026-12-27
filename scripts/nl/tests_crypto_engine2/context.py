"""What surrounds a pattern: the impulse before it, the larger trend, volume, who pushes, zones.

    record = of_call(tape, call)          # a plain dictionary, for complete and forming calls

Every figure uses bars up to the one BEFORE the decision bar t: the bar that breaks a pattern says
nothing here about the break. Lengths are in the coin's usual bar range (u); for coins, which trade
around the clock, bar range and true range are the same. Definitions with reasons and sources:
``docs/research/lines/crypto/engine2/CONTEXT.md``; numbers: ``context`` in the settings.

1. *impulse*: the leg that led into the pattern. It ends at the first touch of the upper or of the
   lower line, whichever leg is longer (for a flag at the top of the pole), and is the longest leg
   of up to 60 bars that never gave back more than half of itself.
2. *trend* before the pattern and now: the mean of 120 bars and the order of the last large swings.
3. *volume* in the impulse, in the pattern, and whether it dries up.
4. *class*: continuation or reversal, and the side the textbooks expect.
5. *gauge*, -100 (sellers) to +100 (buyers): four readings of bought and sold volume, each ranked
   among the coin's own earlier stretches of the same length.
6. *zones* with a strength of 0 to 100: the share of all other price levels of the last 250 bars,
   taken as zones likewise, that are weaker. A zone of 50 is as good as one placed at random.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import detect2 as d2
from .detect2 import steady

K = d2.ALL["context"]
FLAGS = ("flag", "bear_flag", "pennant")
BOTTOMS = ("double_bottom", "triple_bottom", "inverse_head_shoulders", "rounding_bottom")
TOPS = ("double_top", "triple_top", "head_shoulders")


@dataclass
class Tape:
    """A series with what was bought by those in a hurry (takers). ``quote``: all volume in money,
    ``buy``: the bought part, ``late``: bought less sold over all in the last quarter of a bar."""

    s: d2.Series
    quote: np.ndarray
    buy: np.ndarray
    late: np.ndarray | None = None

    def __post_init__(self):
        q = np.asarray(self.quote, dtype=float)
        self.net = 2 * np.asarray(self.buy, dtype=float) - q
        self.sums = {k: np.r_[0.0, np.cumsum(v)] for k, v in (
            ("quote", q), ("net", self.net), ("volume", self.s.volume))}

    def total(self, what: str, a: int, b: int) -> float:
        """Sum over the bars a .. b."""
        x = self.sums[what]
        return float(x[b + 1] - x[a])

    def pressure(self, a: int, b: int) -> float:
        """Bought less sold over all, -1 to 1, in the bars a .. b."""
        q = self.total("quote", a, b)
        return self.total("net", a, b) / q if q > 0 else 0.0


def first(tape: Tape, n: int) -> Tape:
    """The tape as it stood after ``n`` bars, everything computed again."""
    s = tape.s
    return Tape(d2.Series.of(*(np.array(x[:n]) for x in (s.open, s.high, s.low, s.close, s.volume)),
                             logs=True), np.array(tape.quote[:n]), np.array(tape.buy[:n]),
                None if tape.late is None else np.array(tape.late[:n]))


# --------------------------------------------------------------------------------------- impulse
def leg(s: d2.Series, end: int, way: int, last: int) -> dict | None:
    """The leg that ends at bar ``end`` with a high (``way`` 1) or a low (-1). ``last``: the last
    bar that may be known. It is the longest one within ``longest`` bars that begins at its lowest
    point and on the way never gave back more than ``back`` of its whole length."""
    r = K["impulse"]
    h, lo = (s.high, s.low) if way > 0 else (-s.low, -s.high)
    top, u = float(h[end]), float(s.unit[end])
    if not u > 0:
        return None
    a, best = end, float(lo[end])
    lowest, given = best, 0.0                                  # of the bars after k; largest dip
    for k in range(end - 1, max(-1, end - r["longest"] - 1), -1):
        if h[k] > top:
            break
        given = max(given, float(h[k]) - lowest)
        if lo[k] < lowest:
            lowest = float(lo[k])
            if given <= r["back"] * (top - lowest):
                a, best = k, lowest
    size, before = top - best, float(s.unit[a])
    calm = before if before > 0 else u                         # the noise before the leg began
    after = lo[end + 1: last + 1]
    return {"way": way, "start": a, "end": end, "bars": max(end - a, 1), "log": size,
            "size": steady(size / calm),
            "speed": steady(size / calm / np.sqrt(max(end - a, 1))),
            "retraced": steady((top - after.min()) / size) if len(after) and size > 0 else 0.0,
            "retraced_now": steady((top - (s.close[last] * way)) / size) if size > 0 else 0.0}


def impulse(tape: Tape, end: int, way: int, last: int, height: float) -> dict | None:
    """The leg with its volume and who traded in it."""
    q = leg(tape.s, end, way, last)
    if q is None:
        return None
    a, b = q["start"], q["end"]
    z = max(0, a - K["impulse"]["usual_volume"])
    usual = tape.total("volume", z, a - 1) / (a - z) if a > z else np.nan
    mine = tape.total("volume", min(a + 1, b), b) / max(b - a, 1)
    q["per_height"] = steady(q["log"] / height) if height > 0 else np.nan
    q["volume"] = steady(mine / usual) if usual > 0 else np.nan
    norm = tape.pressure(z, a - 1) if a > z else 0.0
    q["push"] = steady(way * (tape.pressure(min(a + 1, b), b) - norm))   # with the leg: positive
    q["share_bought"] = steady((1 + tape.pressure(min(a + 1, b), b)) / 2)
    return q


def _edges(call: d2.Call) -> list[dict]:
    """(lower, upper) line. A pattern read upside down has them under each other's names."""
    return sorted((q for q in call.lines if q["what"] in ("upper", "lower")),
                  key=lambda q: q["pa"] + q["pb"])


def corner(s: d2.Series, k: int, way: int, last: int) -> int:
    """The most extreme bar beside the first touch: up to three bars after it, and before it up to
    a third of the pattern's length, since a triangle is often drawn from the second peak on."""
    n = K["impulse"]["beside"]
    a, b = max(0, k - max(n, (last - k) // 3)), min(last, k + n)
    return a + int(np.argmax(way * (s.high if way > 0 else s.low)[a: b + 1]))


def anatomy(call: d2.Call) -> tuple[list[tuple[int, int]], float, int]:
    """(where the impulse may end and its direction, height of the pattern, first bar of the
    pattern itself) from what is drawn. A shape between lines has two first corners, one on each
    line; the longer of the legs into them is the impulse."""
    pts: dict = {}
    for what, k, p in call.points:
        pts.setdefault(what, []).append((k, p))
    if call.name in FLAGS:
        foot, top = pts["foot"][0], pts["top"][0]
        low, up = _edges(call)
        return [(top[0], 1 if top[1] > foot[1] else -1)], abs(up["pa"] - low["pa"]), top[0]
    if "touch" in pts:
        low, up = _edges(call)
        # a line of the first engine may touch nothing: then where it begins
        ends = [(min(q["touches"], default=q["a"]), way) for q, way in ((up, 1), (low, -1))]
        return ends, abs(up["pa"] - low["pa"]), min(k for k, _ in ends)
    prices = [p for _, _, p in call.points]
    k = min(k for _, k, _ in call.points)
    # a bowl's left rim ends a rise only for the cup; a bottom is reached by a fall
    way = 1 if call.name in ("cup", *TOPS) else -1
    return [(k, way)], max(prices) - min(prices), k


# ----------------------------------------------------------------------------------------- trend
def trend(s: d2.Series, last: int) -> dict:
    """1 up, -1 down, 0 neither: the mean of the last bars and the order of the large swings."""
    r = K["trend"]
    n = min(r["mean"], last + 1 - r["slope"])
    if n < r["least"]:
        return {"trend": 0, "mean": 0, "swings": 0, "stretch": np.nan}
    now = float(s.close[last + 1 - n: last + 1].mean())
    then = float(s.close[last + 1 - n - r["slope"]: last + 1 - r["slope"]].mean())
    c = float(s.close[last])
    a = 1 if c > now > then else -1 if c < now < then else 0
    z, b = s.swings[r["swing"]], 0
    m = int(np.searchsorted(z.known, last, side="right"))
    k, side = z.bar[max(0, m - 4): m], z.side[max(0, m - 4): m]
    if len(k) == 4:
        highs, lows = s.high[k[side > 0]], s.low[k[side < 0]]
        b = 1 if highs[1] > highs[0] and lows[1] > lows[0] else (
            -1 if highs[1] < highs[0] and lows[1] < lows[0] else 0)
    return {"trend": int(np.sign(a + b)), "mean": a, "swings": b,
            "stretch": steady((c - now) / s.unit[last])}


# ----------------------------------------------------------------------------------------- class
def textbook(name: str, way: int, strong: bool) -> tuple[str, int]:
    """(class, side on which the books expect the break; 0 none). ``way``: direction of the
    impulse; ``strong``: it is large enough to be called one. Sources in CONTEXT.md."""
    if name == "pennant" or name in ("symmetrical_triangle", "rectangle"):
        return ("continuation", way) if strong else ("undecided", 0)
    if name in ("flag", "bear_flag"):
        return "continuation", way
    side = {"ascending_triangle": 1, "descending_triangle": -1, "falling_wedge": 1,
            "rising_wedge": -1, "cup": 1}.get(name)
    if name in BOTTOMS or name in TOPS:
        return "reversal", 1 if name in BOTTOMS else -1
    if name in ("channel_up", "channel_down"):
        own = 1 if name == "channel_up" else -1
        # a channel against a strong impulse is a large flag; else it is a trend until it breaks
        return ("continuation", way) if strong and way == -own else ("trend", own)
    return ("undecided", side) if not strong else (
        "continuation" if way == side else "reversal", side)


# ----------------------------------------------------------------------------------------- gauge
def _absorbed(t: Tape, a: int, b: int) -> float:
    """Return of the bars that reach into the outer quarters of the stretch a .. b, beyond what
    their bought and sold volume usually does. Selling at the lower edge that does not move the
    price: positive."""
    s, z = t.s, max(1, a - K["gauge"]["fit"])
    if a - z < 20:
        return np.nan
    usual = t.total("quote", z, a - 1) / (a - z)
    if not usual > 0:
        return np.nan
    r = np.diff(s.close[z - 1: b + 1])
    f = t.net[z: b + 1] / usual
    past, m = slice(0, a - z), f[: a - z] @ f[: a - z]
    slope = float(r[past] @ f[past] / m) if m > 0 else 0.0
    low, high = s.low[a: b + 1], s.high[a: b + 1]
    lo, hi = float(low.min()), float(high.max())
    q = K["gauge"]["outer"] * (hi - lo)
    edge = (low <= lo + q) | (high >= hi - q)
    left = (r - slope * f)[a - z:][edge]
    return float(left.sum() / s.unit[b] / np.sqrt(max(edge.sum(), 1)))


def _diverges(t: Tape, last: int) -> float:
    """Between the last two swings of each side: net buying against what the price did. A lower low
    with more bought than sold on the way: positive."""
    s, z, out = t.s, t.s.swings[K["gauge"]["swing"]], []
    m = int(np.searchsorted(z.known, last, side="right"))
    for side, x in ((1, s.high), (-1, s.low)):
        k = z.bar[:m][z.side[:m] == side][-2:]
        if len(k) == 2:
            a, b = int(k[0]), int(k[1])
            move = float(x[b] - x[a]) / s.unit[last] / np.sqrt(b - a)
            out.append(t.pressure(a + 1, b) / K["gauge"]["usual_pressure"] - move)
    return float(np.mean(out)) if out else np.nan


def gauge(t: Tape, start: int, last: int) -> dict:
    """Four readings of the stretch, each as its place among earlier stretches of the same length,
    -100 to 100, and their mean. None where the past is too short."""
    r, n = K["gauge"], last - start + 1
    step = max(1, n // 4)
    ends = [last - j * step for j in range(r["windows"] + 1)]
    ends = [e for e in ends if e - n + 1 >= 0]

    def late(e):
        a = max(0, e - r["last_push"] + 1)
        w = np.asarray(t.quote[a: e + 1], dtype=float)
        return float(t.late[a: e + 1] @ w / w.sum()) if w.sum() > 0 else 0.0
    readings = {"pressure": lambda e: t.pressure(e - n + 1, e),
                "divergence": lambda e: _diverges(t, e),
                "absorption": lambda e: _absorbed(t, e - n + 1, e)}
    if t.late is not None:
        readings["last_push"] = late
    out = {}
    for name, f in readings.items():
        v = np.array([f(e) for e in ends])
        now, past = v[0], v[1:][np.isfinite(v[1:])]
        ok = np.isfinite(now) and len(past) >= r["least"]
        out[name] = steady(100 * (np.mean(past < now) - np.mean(past > now))) if ok else None
    have = [v for v in out.values() if v is not None]
    return out | {"gauge": steady(np.mean(have)) if len(have) >= 3 else None}


# ----------------------------------------------------------------------------------------- zones
def _rank(x: np.ndarray) -> np.ndarray:
    """Share of all values below each one, equal ones counted half."""
    v = np.sort(x)
    return (np.searchsorted(v, x, "left") + np.searchsorted(v, x, "right")) / (2 * len(v))


def zones(s: d2.Series, last: int, volume=None) -> list[dict]:
    """Price zones one usual range wide in which the price has turned, strongest first. Every
    level of the last 250 bars, a quarter range apart, is judged likewise by five things (turns,
    how far the price was thrown back, volume traded there, freshness, whether it has served both
    sides); the strength of a zone is the share of all levels that are weaker."""
    r, u = K["zones"], float(s.unit[last])
    a = max(0, last + 1 - r["bars"])
    if last - a < r["least_bars"] or not u > 0:
        return []
    h, lo = s.high[a: last + 1], s.low[a: last + 1]
    v = (s.volume if volume is None else volume)[a: last + 1]
    bottom, top = float(lo.min()), float(h.max())
    grid = bottom + np.arange(int((top - bottom) / (r["step"] * u)) + 1) * r["step"] * u
    if len(grid) < 8 or len(grid) > r["most_levels"]:
        return []
    half = u / 2
    z = s.swings[r["swing"]]
    m = int(np.searchsorted(z.known, last, side="right"))
    k, side = z.bar[:m], z.side[:m]
    away = np.zeros(m)                                         # how far the price was thrown back
    price = np.where(side > 0, s.high[k], s.low[k]) if m else np.zeros(0)
    if m:
        nxt = np.r_[price[1:], s.close[last]]
        away = np.minimum(np.abs(nxt - price) / u, r["far"])
    own = k >= a
    k, side, away, price = k[own], side[own], away[own], price[own]
    near = np.abs(price[None, :] - grid[:, None]) <= half      # levels by swings
    turns = near.sum(axis=1).astype(float)
    ups, downs = near @ (side < 0).astype(float), near @ (side > 0).astype(float)
    thrown = np.where(turns > 0, near @ away / np.maximum(turns, 1), 0.0)
    fresh = np.where(near, np.exp(-(last - k)[None, :] / r["memory"]), 0.0).max(
        axis=1, initial=0.0)
    span = np.maximum(h - lo, 1e-9)
    inside = np.clip(np.minimum(h, grid[:, None] + half) - np.maximum(lo, grid[:, None] - half), 0,
                     None) / span
    traded = inside @ v
    raw = np.mean([np.minimum(turns / r["many"], 1), thrown / r["far"], _rank(traded), fresh,
                   np.minimum(ups, downs) > 0], axis=0)
    strength = np.round(100 * _rank(np.round(raw, 9)), 6)
    peak = np.r_[False, (traded[1:-1] >= traded[:-2]) & (traded[1:-1] >= traded[2:]), False]
    ends = np.zeros(len(grid), dtype=bool)
    ends[[0, -1]] = True
    ok = (turns >= r["turns"]) | (peak & (_rank(traded) >= r["busy"])) | ends
    out = []
    for g in np.lexsort((np.arange(len(grid)), -np.round(raw, 9))):
        if ok[g] and all(abs(grid[g] - q["mid"]) >= r["apart"] * u for q in out):
            out.append({"mid": steady(grid[g]), "strength": steady(strength[g]),
                        "turns": int(turns[g]), "both_sides": bool(min(ups[g], downs[g]) > 0),
                        "from": steady((grid[g] - s.close[last]) / u)})
        if len(out) == r["most"]:
            break
    return out


# ---------------------------------------------------------------------------------------- record
def of_call(t: Tape, call: d2.Call, full: bool = True) -> dict:
    """The context of a call. ``full``: with gauge and zones, which take longer."""
    s, last = t.s, call.t - 1
    ends, height, start = anatomy(call)
    if "touch" in {w for w, _, _ in call.points}:
        ends = [(corner(s, k, w, last), w) for k, w in ends]
    q = max((x for x in (impulse(t, e, w, last, height) for e, w in ends) if x),
            key=lambda x: x["log"], default=None)
    end, way = (q["end"], q["way"]) if q else ends[0]
    n = last - start + 1
    r = K["impulse"]
    strong = q is not None and q["size"] >= r["strong"] and q["per_height"] >= r["strong_height"]
    kind, side = textbook(call.name, way, strong)
    middle = start + n // 2
    half = [t.total("volume", start, middle - 1) / max(middle - start, 1),
            t.total("volume", middle, last) / max(last - middle + 1, 1)]
    whole = t.total("volume", start, last) / max(n, 1)
    a = max(0, last + 1 - K["zones"]["bars"])
    hi, lo = float(s.high[a: last + 1].max()), float(s.low[a: last + 1].min())
    out = {"impulse": None if q is None else {k: v for k, v in q.items() if k != "log"},
           "strong": bool(strong), "height": steady(height / s.unit[last]), "bars": n,
           "before": trend(s, max(end - 1, 0)), "now": trend(s, last),
           "place": steady((s.close[last] - lo) / (hi - lo)) if hi > lo else np.nan,
           "dries": steady(half[1] / half[0]) if half[0] > 0 else np.nan,
           "volume": None, "class": kind, "expects": side,
           "agrees": None if not call.complete or side == 0 else call.side == side}
    if q is not None and q["volume"] > 0:
        base = t.total("volume", min(q["start"] + 1, end), end) / max(end - q["start"], 1)
        out["volume"] = steady(whole / base) if base > 0 else np.nan
    if full:
        z = zones(s, last)
        out |= {"gauge": gauge(t, start, last), "zones": z,
                "above": min((x for x in z if x["from"] > 0), key=lambda x: x["from"],
                             default=None),
                "below": max((x for x in z if x["from"] <= 0), key=lambda x: x["from"],
                             default=None)}
    return out
