"""What the engine sees in a panel: events, pauses, the same on bars dealt again, and touches of
zones. Outcomes are attached at the end, on the finished prices.

The definitions of the event, the pause, "first" and the break are those of ``direction.py`` (by
import). Two things differ, both in the pauses alone: while a coin is silent after an event the
detector is not asked again, so a pause begins at the earliest ten bars after that silence, and
several lengths are tried at a bar instead of one.

On made-up markets an effect can be planted while the coin is read, bar by bar: only bars after the
decision are changed, so nothing already decided would be decided otherwise.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import context as cx
from . import detect2 as d2
from . import direction as dr
from . import fast
from .panel import Panel4
from .stage2 import BASE, CONFIG, FAMILY, FOUR

E, Z, G, M, S = (CONFIG[k] for k in ("event", "zones", "gauge", "money", "impulse"))
assert (E["away"], E["within"], E["break_within"], E["quiet"], E["step"]) == (
    dr.AWAY, dr.WITHIN, dr.ON, dr.QUIET, dr.STEP["h4"]), "the event is that of direction.py"
fast.switch_on()                               # the same calls, sooner
KICK, KICK_BARS = 3.0, 5                       # a planted push: usual ranges, over so many bars


@dataclass
class Seen:
    """Tables with one row a case. ``row``, ``i``: bar and coin."""

    events: pd.DataFrame
    pauses: pd.DataFrame
    dealt: pd.DataFrame
    touches: pd.DataFrame
    limits: dict = field(default_factory=lambda: dict(S))
    notes: dict = field(default_factory=dict)


def pushed(t: cx.Tape, first: int, bars: int, size: float) -> cx.Tape:
    """The tape with a drift of ``size`` (log) in equal parts over the ``bars`` bars from ``first``
    on. Volume in coins stays."""
    s, n = t.s, len(t.s)
    if first >= n or not size:
        return t
    after = size * np.clip((np.arange(n) - first + 1) / bars, 0, 1)
    before = np.r_[0.0, after[:-1]]
    o, c, mid = s.open + before, s.close + after, (before + after) / 2
    h = np.maximum(s.high + mid, np.maximum(o, c))
    lo = np.minimum(s.low + mid, np.minimum(o, c))
    return cx.Tape(d2.Series.of(o, h, lo, c, s.volume, logs=True), t.quote * np.exp(after),
                   t.buy * np.exp(after), t.late)


def dealt_tape(t: cx.Tape, rng) -> cx.Tape:
    """The audit's dealing: inside stretches of 20 days every bar is one drawn with replacement
    from the same stretch, the stretch's drift taken out."""
    s, n = t.s, len(t.s)
    size, new, drift = CONFIG["dealt"]["stretch"], np.arange(n), np.zeros(n)
    last = np.r_[s.open[0], s.close[:-1]]
    step = s.close - last
    for a in range(0, n, size):
        w = slice(a, min(a + size, n))
        new[w] = rng.integers(w.start, w.stop, w.stop - w.start)
        drift[w] = step[w].mean()
    c = s.open[0] + np.cumsum(step[new] - drift)
    before = np.r_[s.open[0], c[:-1]]
    o, h, lo = (before + (x - last)[new] - drift for x in (s.open, s.high, s.low))
    volume, share = s.volume[new], t.buy / np.where(t.quote > 0, t.quote, 1.0)
    q = volume * np.exp(c)
    return cx.Tape(d2.Series.of(o, h, lo, c, volume, logs=True), q, q * share[new], t.late[new])


def dealt_buyers(t: cx.Tape, rng) -> np.ndarray:
    """For every bar the bar whose bought share (and last quarter) it gets: one of like movement
    from the same stretch of the coin. What is left of the gauge then is what the price tells."""
    s, n = t.s, len(t.s)
    move = np.r_[0.0, np.diff(s.close)] / np.where(s.unit > 0, s.unit, np.nan)
    out = np.arange(n)
    for a in range(0, n, G["block"]):
        w = np.arange(a, min(a + G["block"], n))
        order = w[np.argsort(np.nan_to_num(move[w]), kind="stable")]
        for part in np.array_split(order, G["bins"]):
            out[part] = rng.permutation(part)
    return out


def others_buyers(t: cx.Tape, who: np.ndarray) -> cx.Tape:
    share = np.where(t.quote > 0, t.buy / np.where(t.quote > 0, t.quote, 1.0), 0.5)
    return cx.Tape(t.s, t.quote, t.quote * share[who], t.late[who])


# ------------------------------------------------------------------------------------- patterns
def strong(e: dict | pd.DataFrame, limits: dict):
    """The owner's impulse: strong and loud."""
    return (e["size"] >= limits["strong"]) & (e["loud"] >= limits["loud"])


class Reader:
    """One stretch of a coin. ``effect``: (name, size) of what is planted, or None."""

    def __init__(self, t: cx.Tape, use: np.ndarray, seed, effect=None, gauge: bool = True,
                 pauses: bool = True, limits: dict = S):
        self.t, self.use, self.effect, self.limits = t, use, effect, limits
        self.rng, self.luck = np.random.default_rng([*seed, 1]), np.random.default_rng([*seed, 2])
        self.want_pauses, self.want_gauge = pauses, gauge
        self.who = dealt_buyers(t, np.random.default_rng([*seed, 3])) if gauge else None
        self.t2 = others_buyers(t, self.who) if gauge else None
        self.events: list = []
        self.pauses: list = []
        self.touches: list = []
        self.planted = 0

    def push(self, first: int, bars: int, size: float) -> None:
        self.t = pushed(self.t, first, bars, size)
        if self.t2 is not None:
            self.t2 = others_buyers(self.t, self.who)
        self.planted += 1

    # -------------------------------------------------------------------- patterns and pauses
    def patterns(self) -> None:
        silent, seen, use = -1, -100, self.use
        for now in range(d2.K["warm"], len(self.t.s) - 1, E["step"]):
            if not use[now] or not self.t.s.unit[now] > 0:
                continue
            if now <= silent:
                seen = now
                continue
            got = []
            for j, (side, plain) in enumerate(self.sides()):
                c = fast.View(side, now, plain)
                for x in d2.at_bar(c, j == 1, False, ("clean", "borderline"), pauses=True):
                    seen = now
                    if x.verdict == "clean" and dr.ready(x):
                        got.append((x.quality + d2.K["first"].get(x.name, 0), x, c, j == 1))
            if got:
                e = self.event(now, *max(got, key=lambda q: q[0])[1:])
                if e is not None:
                    self.events.append(e)
                    silent = now + E["quiet"]
                    if self.effect is not None:
                        self.plant(e)
            elif self.want_pauses and now - seen > 10:
                self.pause(now)

    def sides(self) -> tuple:
        """The series as it stands and upside down, each with its lists."""
        if getattr(self, "_of", None) is not self.t.s:
            self._of = self.t.s
            self._sides = tuple((s, fast.Plain(s)) for s in (self._of, self._of.turned()))
        return self._sides

    def event(self, now: int, x: d2.Shape, c: d2.View, turned: bool) -> dict | None:
        t = self.t
        call = d2._call(c, x, [], turned, False)
        r = cx.of_call(t, call, full=False)
        q = r["impulse"]
        if q is None:
            return None
        low, high = ((d["b"], d["pb"], (d["pb"] - d["pa"]) / max(d["b"] - d["a"], 1))
                     for d in cx._edges(call))
        if dr.breaks(t.s, now - 1, low, high)[1] == now:       # broken at this very bar
            return None
        _, height, start = cx.anatomy(call)
        whole = cx.impulse(t, q["end"], q["way"], now, height)
        e = dr.since(t, whole, now) | {
            "t": now, "name": call.name, "quality": call.quality, "expects": r["expects"],
            "low": low, "high": high, "start": q["start"], "gauge": np.nan, "gauge2": np.nan}
        if self.want_gauge:
            for k, tape in (("gauge", t), ("gauge2", self.t2)):
                g = cx.gauge(tape, start, now - 1)["gauge"]
                e[k] = np.nan if g is None else g
        return e

    def pause(self, now: int) -> None:
        for n in self.rng.choice(dr.LENGTHS, CONFIG["pause"]["tries"], replace=False).tolist():
            p = dr.pause(self.t, now, int(n))
            if p is not None:
                self.pauses.append(p[0] | {"t": now, "low": p[1], "high": p[2]})
                return

    # ------------------------------------------------------------------------ planted effects
    def plant(self, e: dict) -> None:
        name, size = self.effect
        now, u = e["t"], float(self.t.s.unit[e["t"]])
        his = FAMILY.get(e["name"]) in FOUR and strong(e, self.limits)
        kicks = {"go_on": his, "go_on_down": his and e["way"] < 0,
                 "pressure": abs(e["gauge"]) >= 20}
        if name in kicks:
            # a case that would go either way is decided: the share moves by half of the chance
            chance = size if name == "pressure" else 2 * size
            if kicks[name] and self.luck.random() < chance:
                way = np.sign(e["gauge"]) if name == "pressure" else e["way"]
                self.push(now + 1, KICK_BARS, way * KICK * u)
        elif name == "money":
            hold = M["hold"]
            if his and e["way"] < 0:
                self.push(now + 2, M["out"], -size)
            side, bar = dr.breaks(self.t.s, now, e["low"], e["high"])
            if side > 0 and ((his and e["way"] > 0)
                             or (e["expects"] > 0 and e["gauge"] > 0)):
                self.push(bar + 2, hold, size)

    # --------------------------------------------------------------------------------- zones
    def zones(self) -> None:
        """Every ``every`` bars the zones of the bars before, and which of them the price reaches
        within the next ones. Beside each strong zone levels at distances that other strong zones
        of the coin had on the same side, away from every strong zone of the moment."""
        at = [now for now in range(d2.K["warm"], len(self.t.s) - 1, Z["every"])
              if self.use[now] and self.t.s.unit[now] > 0]
        lo, hi = Z["distance"]

        def near(now):
            return [z for z in cx.zones(self.t.s, now - 1) if z["strength"] >= Z["strong"]]
        pool: dict = {1: [], -1: []}
        for now in at:
            for z in near(now):
                if lo <= abs(z["from"]) <= hi:
                    pool[1 if z["from"] > 0 else -1].append(abs(z["from"]))
        for now in at:
            strong_ = near(now)
            hits = []
            for z in strong_:
                side = 1 if z["from"] > 0 else -1
                if not lo <= abs(z["from"]) <= hi:
                    continue
                self.touch(now, side, abs(z["from"]), True, z["strength"], hits)
                for d in self.rng.choice(pool[side], 3 * Z["random"]).tolist():
                    d += float(self.rng.uniform(-0.25, 0.25))
                    if all(abs(side * d - q["from"]) >= Z["apart"] for q in strong_):
                        self.touch(now, side, d, False, np.nan, None)
                        hits.append(None)
                    if hits.count(None) == Z["random"]:
                        break
                hits = [h for h in hits if h is not None]
            if self.effect is not None and self.effect[0] in ("zone", "support") and hits:
                self.plant_zone(min(hits))

    def touch(self, now: int, side: int, away: float, real: bool, strength: float, hits) -> None:
        s = self.t.s
        u = float(s.unit[now - 1])
        level = float(s.close[now - 1]) + side * away * u
        w = slice(now, min(now + Z["watch"], len(s)))
        x = s.high[w] >= level - Z["reach"] * u if side > 0 else s.low[w] <= level + Z["reach"] * u
        if x.any():
            k = now + int(np.argmax(x))
            self.touches.append({"t": now, "bar": k, "side": side, "real": real, "level": level,
                                 "unit": u, "strength": strength, "away": away})
            if hits is not None:
                hits.append((k, side, u))

    def plant_zone(self, hit: tuple) -> None:
        (k, side, u), (name, size) = hit, self.effect
        if name == "zone" and self.luck.random() < size / 0.42:
            self.push(k + 1, KICK_BARS, -side * KICK * u)
        elif name == "support" and side < 0:
            self.push(k + 2, M["hold"], size)

    # ------------------------------------------------------------------------------ outcomes
    def finish(self, year: np.ndarray, outcomes: bool = True) -> tuple[list, list, list]:
        """``outcomes`` False: for counts. Then nothing that follows a case is looked up."""
        s, use = self.t.s, self.use
        if not outcomes:
            for r in (*self.events, *self.pauses):
                r |= {"broke": np.nan, "bar": -1, "first": np.nan, "base": np.nan}
            for r in self.touches:
                r["turned"] = np.nan
            return self.events, self.pauses, self.touches
        first = dr.first_way(s)
        base = dr.usual(first, use, year)
        for rows in (self.events, self.pauses):
            for r in rows:
                t = r["t"]
                r["broke"], r["bar"] = dr.breaks(s, t, r.pop("low"), r.pop("high"))
                r["first"], r["base"] = first[t], base.get(int(year[t]), np.nan)
        for r in self.touches:
            r["turned"] = turned(s, r["bar"], r["side"], r.pop("level"), r.pop("unit"))
        return self.events, self.pauses, self.touches


def turned(s: d2.Series, bar: int, side: int, level: float, u: float) -> float:
    """From the bar after the touch on: 1 the price goes ``turn`` ranges back from the level first,
    0 as far beyond it first, a half for neither, NaN too near the end of the stretch."""
    w = slice(bar + 1, bar + 1 + Z["within"])
    h, lo = s.high[w], s.low[w]
    if len(h) < Z["within"]:
        return np.nan
    if side < 0:
        h, lo, level = -lo, -h, -level
    back, beyond = lo <= level - Z["turn"] * u, h >= level + Z["turn"] * u
    a, b = (int(np.argmax(x)) if x.any() else 99 for x in (back, beyond))
    return 0.5 if a == b else float(a < b)


# ------------------------------------------------------------------------------------ a market
def one(job) -> tuple:
    """(events, pauses, dealt events, touches, tape with its effect or None) of one stretch."""
    i, a, t, use, year, effect, draws, parts, limits, outcomes = job
    seed, got = [BASE["seed"], i, a], [[], [], [], []]
    r = Reader(t, use, seed, effect, limits=limits)
    with np.errstate(all="ignore"):
        if "patterns" in parts:
            r.patterns()
        if "zones" in parts:
            r.zones()
        got[0], got[1], got[3] = r.finish(year, outcomes)
        for d in range(draws if "patterns" in parts else 0):
            x = Reader(dealt_tape(r.t, np.random.default_rng([*seed, 10 + d])), use,
                       [*seed, 20 + d], None, gauge=False, pauses=False, limits=limits)
            x.patterns()
            got[2] += [e | {"draw": d} for e in x.finish(year)[0]]
    for rows in got:
        for e in rows:
            e["row"], e["i"] = a + e.pop("t"), i
            e["bar"] = a + e["bar"] if e["bar"] >= 0 else -1
            e.pop("start", None)
    return (*got, i, a, r.t if r.planted else None, r.planted)


COLUMNS = {
    "events": ["i", "row", "name", "way", "size", "loud", "n", "range", "back", "gauge", "gauge2",
               "expects", "quality", "broke", "bar", "first", "base"],
    "pauses": ["i", "row", "way", "size", "loud", "n", "range", "back", "broke", "bar", "first",
               "base"],
    "dealt": ["i", "row", "name", "way", "size", "loud", "n", "range", "back", "broke", "bar",
              "first", "base", "draw"],
    "touches": ["i", "row", "bar", "side", "real", "strength", "away", "turned"]}


def look(p: Panel4, effect=None, draws: int = CONFIG["dealt"]["draws"], share: float = 1.0,
         processes: int = 1, parts=("patterns", "zones"), say=None, limits: dict = S,
         outcomes: bool = True) -> Seen:
    """Reads the whole panel. ``share``: part of the coins that are dealt again (made-up markets
    take half, which can only make the test blunter)."""
    dealt = set(np.flatnonzero(np.arange(p.use.shape[1]) % 100 < 100 * share).tolist())
    jobs = ((i, a, p.tape(i, a, b), p.use[a:b, i], p.year[a:b], effect,
             draws if i in dealt else 0, parts, limits, outcomes) for i, a, b in p.pieces())
    tables: dict = {k: [] for k in COLUMNS}
    planted = done = 0

    def take(got):
        nonlocal planted, done
        for k, rows in zip(COLUMNS, got[:4], strict=True):
            tables[k] += rows
        if got[6] is not None:
            p.put(got[4], got[5], got[6])
        planted, done = planted + got[7], done + 1
        if say and done % 50 == 0:
            say(f"  {done} stretches read")
    if processes > 1:
        with ProcessPoolExecutor(processes) as pool:
            for got in pool.map(one, jobs):
                take(got)
    else:
        for job in jobs:
            take(one(job))
    out = {}
    for k, cols in COLUMNS.items():
        f = pd.DataFrame(tables[k], columns=None if tables[k] else cols)
        f = f.reindex(columns=cols)
        at = f["row"].to_numpy(dtype=int) if len(f) else np.zeros(0, int)
        f["week"], f["year"] = p.week[at], p.year[at]
        f["cls"] = p.cls[at, f["i"].to_numpy(dtype=int)] if len(f) else np.zeros(0, int)
        if "name" in cols:
            f["family"] = f["name"].map(FAMILY)
        out[k] = f
    return Seen(**out, limits=limits, notes={"planted": planted, "stretches": done})
