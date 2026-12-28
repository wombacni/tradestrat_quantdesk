"""Detected patterns with what is known of them, and what became of them.

Three questions, each at its own kind of event (4-hour bars):

    complete   the first bar at which a clean pattern stands that still lacks more than the break:
               does it break, still clean and under its name, within half its length?
    way        the first bar at which only the break is missing (the event of stage 2): does the
               price go two usual ranges the impulse's way before two against it?
    goes_on    the break itself: two ranges on in its direction first, or two back?

Beside them the *pauses* of stage 2 (the same impulse and a quiet stretch without a pattern), with
the same outcomes read off their level edges: what an impulse and a pause tell without a pattern.

Everything is turned so that the impulse (for ``goes_on`` the break) points upward. The figures are
those of the detector and of ``context.py``; none uses a bar after the decision bar.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from tests_crypto_engine2 import context as cx
from tests_crypto_engine2 import detect2 as d2
from tests_crypto_engine2 import direction as dr
from tests_crypto_engine2 import fast, seeing
from tests_crypto_engine2.stage2 import CONFIG as STAGE2
from tests_crypto_engine2.stage2 import FAMILY

from .settings import SEED, E

KINDS = tuple(E["tests"])
GROUPS = tuple(STAGE2["families"])
SHAPE = (*(f"is {g}" for g in GROUPS), "met", "quality", "length", "range", "part", "height",
         "back", "leg", "edge_with", "edge_against", "lean")
PLAIN = ("length", "range", "part", "back", "leg", "edge_with", "edge_against")     # of a pause too
CONTEXT = ("size", "loud", "push", "speed", "trend_before", "trend_now", "stretch", "place",
           "move_10", "move_30", "move_60", "volume_now", "bought_10", "bought_30", "last_bar",
           "wild", "way")
MORE = ("dries", "gauge", "pressure", "divergence", "absorption", "last_push", "zone_with",
        "zone_with_strength", "zone_against", "zone_against_strength", "books")
FIGURES = (*SHAPE, *CONTEXT, *MORE)
PAUSE = (*PLAIN, *CONTEXT)
KICK, KICK_BARS = seeing.KICK, seeing.KICK_BARS
SURE = 0.2                                     # a gauge that says something, for planted effects
USUAL = 0.26                                   # share of forming patterns that are completed


def log(x: float, least: float = 1e-3) -> float:
    return float(np.log(max(float(x), least))) if np.isfinite(x) else 0.0


def around(t: cx.Tape, q: dict, now: int, o: int) -> dict:
    """What can be said about any bar after an impulse, pattern or not. ``o``: the direction that
    is turned upward."""
    s = t.s
    u, c = float(s.unit[now]), s.close
    a = max(0, now - 249)
    hi, lo = float(s.high[a: now + 1].max()), float(s.low[a: now + 1].min())
    before, trend = cx.trend(s, max(q["end"] - 1, 0)), cx.trend(s, now)
    usual = t.total("volume", max(0, now - 59), max(0, now - 10)) / 50
    bar = float(s.high[now] - s.low[now])
    turn = o * q["way"]                                        # of the impulse against the view
    return {"size": log(q["size"]), "loud": log(q["volume"]), "push": turn * q["push"],
            "speed": log(q["speed"]), "trend_before": o * before["trend"],
            "trend_now": o * trend["trend"], "stretch": o * float(np.nan_to_num(trend["stretch"])),
            "place": o * (2 * (float(c[now]) - lo) / (hi - lo) - 1) if hi > lo else 0.0,
            **{f"move_{h}": o * float(c[now] - c[max(now - h, 0)]) / (u * np.sqrt(h))
               for h in (10, 30, 60)},
            "volume_now": log(t.total("volume", max(0, now - 9), now) / 10 / usual
                              if usual > 0 else 1.0),
            "bought_10": o * t.pressure(max(0, now - 9), now),
            "bought_30": o * t.pressure(max(0, now - 29), now),
            "last_bar": o * (2 * (float(c[now]) - float(s.low[now])) / bar - 1) if bar > 0 else 0.0,
            "wild": log(float(np.mean(s.high[now - 9: now + 1] - s.low[now - 9: now + 1])) / u),
            "way": float(q["way"])}


def edges(e_low: tuple, e_high: tuple, s: d2.Series, now: int, o: int) -> dict:
    """Usual ranges from the close to the line in front and to the one behind."""
    c, u = float(s.close[now]), float(s.unit[now])
    up = (e_high[1] + e_high[2] * (now - e_high[0]) - c) / u
    down = (c - e_low[1] - e_low[2] * (now - e_low[0])) / u
    return {"edge_with": up if o > 0 else down, "edge_against": down if o > 0 else up}


def plain(r: dict) -> dict:
    """From ``direction.since``: what a pattern and a pause have in common."""
    return {"length": log(r["n"]), "range": log(r["range"]), "part": min(float(r["part"]), 5.0),
            "back": float(np.clip(r["back"], -1, 3)), "leg": log(r["leg_bars"])}


def with_way(q: dict) -> dict:
    return {"size": q["size"], "volume": q["volume"], "push": q["push"], "speed": q["speed"],
            "way": q["way"], "end": q["end"]}


@dataclass
class Found:
    """``cases``: one row an event; ``pauses``: likewise; ``tapes``: the final prices of every
    stretch, in the order of ``piece``."""

    cases: pd.DataFrame
    pauses: pd.DataFrame
    tapes: list
    notes: dict = field(default_factory=dict)


class Scout(seeing.Reader):
    """One stretch of a coin, read bar by bar with the detector of stage 2. ``effect``: what is
    planted into the prices after an event (made-up markets only)."""

    def __init__(self, t: cx.Tape, use: np.ndarray, seed, effect=None, pauses: bool = True):
        super().__init__(t, use, seed, effect, gauge=False, pauses=pauses)
        self.cases: list = []
        self.breaks: list = []                                 # (bar, name) of every clean break

    def patterns(self) -> None:
        silent, seen = dict.fromkeys(KINDS, -1), -100
        side_silent = [-1, -1]
        for now in range(d2.K["warm"], len(self.t.s) - 1):
            if not self.use[now] or not self.t.s.unit[now] > 0:
                continue
            views = self.sides()
            for j, (side, lists) in enumerate(views):
                if side.close[now] > side.high[now - d2.K["break"]["leaves"]: now].max():
                    c = fast.View(side, now, lists)
                    got = d2.at_bar(c, j == 1, True, pauses=True)
                    if got:
                        seen = now
                        self.breaks.append((now, d2.mirrored(got[0].name) if j else got[0].name))
                        if now > side_silent[j]:
                            side_silent[j] = now + d2.K["quiet"]
                            self.note("goes_on", now, got[0], c, j == 1)
                        views = self.sides()
            if (now - d2.K["warm"]) % E["step"]:
                continue
            best: dict = {"complete": [], "way": []}
            for j, (side, lists) in enumerate(self.sides()):
                c = fast.View(side, now, lists)
                for x in d2.at_bar(c, j == 1, False, ("clean", "borderline"), pauses=True):
                    seen = now
                    if x.verdict == "clean":
                        best["way" if dr.ready(x) else "complete"].append(
                            (x.quality + d2.K["first"].get(x.name, 0), x, c, j == 1))
            for kind, got in best.items():
                if got and now > silent[kind]:
                    if self.note(kind, now, *max(got, key=lambda q: q[0])[1:]):
                        silent[kind] = now + E["quiet"]
            if self.want_pauses and now - seen > 10:
                self.pause(now)

    def note(self, kind: str, now: int, x: d2.Shape, c: d2.View, turned: bool) -> bool:
        t, s = self.t, self.t.s
        call = d2._call(c, x, [], turned, kind == "goes_on")
        if call.name not in FAMILY:
            return False
        r = cx.of_call(t, call)
        q = r["impulse"]
        if q is None or not q["volume"] > 0 or not q["size"] > 0:
            return False
        low, high = ((d["b"], d["pb"], (d["pb"] - d["pa"]) / max(d["b"] - d["a"], 1))
                     for d in cx._edges(call))
        if kind != "goes_on" and dr.breaks(s, now - 1, low, high)[1] == now:
            return False                                       # broken at this very bar
        _, height, start = cx.anatomy(call)
        # the leg as it was measured before this bar; what lies between it and now
        since = dr.since(t, q | {"log": float(abs(s.high[q["end"]] - s.low[q["start"]])
                                              if q["way"] > 0 else abs(s.low[q["end"]]
                                                                       - s.high[q["start"]]))}, now)
        o = call.side if kind == "goes_on" else q["way"]
        g, u = r["gauge"], float(s.unit[now])
        front, behind = (r["above"], r["below"]) if o > 0 else (r["below"], r["above"])

        def zone(z):
            return (min(abs(z["from"]), 10.0), z["strength"] / 100) if z else (10.0, 0.0)
        needed = [i for i in x.items if i.needed]
        f = {f"is {k}": float(FAMILY[call.name] == k) for k in GROUPS}
        f |= {"met": sum(i.met for i in needed) / len(needed), "quality": call.quality / 100,
              "height": log(height / u), "lean": float(o * d2.usual_side(call.name))}
        f |= plain(since) | edges(low, high, s, now, o) | around(t, with_way(q), now, o)
        f |= {"dries": log(r["dries"], 0.05), "books": float(o * r["expects"]),
              **{k: o * (g[k] or 0.0) / 100 for k in ("gauge", "pressure", "divergence",
                                                      "absorption", "last_push")}}
        f["zone_with"], f["zone_with_strength"] = zone(front)
        f["zone_against"], f["zone_against_strength"] = zone(behind)
        e = {"kind": kind, "t": now, "name": call.name, "o": o, "n": now - start,
             "side": call.side if kind == "goes_on" else 0, "expects": r["expects"], "f": f}
        self.cases.append(e)
        if self.effect is not None:
            self.plant(e)
        return True

    def pause(self, now: int) -> None:
        before = len(self.pauses)
        super().pause(now)
        if len(self.pauses) == before:
            return
        r = self.pauses[-1]
        q = {"size": r["size"], "volume": r["loud"], "push": r["push"], "way": r["way"],
             "speed": r["size"] / np.sqrt(max(r["leg_bars"], 1)), "end": now - r["n"]}
        r["f"] = plain(r) | edges(r["low"], r["high"], self.t.s, now, r["way"]) | around(
            self.t, q, now, r["way"])

    # ------------------------------------------------------------------------- planted effects
    def plant(self, e: dict) -> None:
        name, size = self.effect
        f, now, u = e["f"], e["t"], float(self.t.s.unit[e["t"]])
        way = 0
        if name == "figures" and e["kind"] == "way" and abs(f["gauge"]) >= SURE:
            way = e["o"] * np.sign(f["gauge"])
        elif name == "bars" and e["kind"] == "way":
            v = self.t.s.volume[now - 7: now + 1]              # is the heaviest bar a late one?
            way = e["o"] * (1 if int(np.argmax(v)) >= 4 else -1)
        if way and self.luck.random() < 2 * size:
            self.push(now + 1, KICK_BARS, way * KICK * u)

    def lift(self, e: dict) -> None:
        """More patterns count as completed if the buyers' gauge goes with the impulse, fewer if it
        goes against it, by the size of the effect each: the same condition as in "figures". Put
        into the outcome: a push in the prices breaks a forming shape but hardly ever leaves it
        clean (tried). Not on the size of the impulse, as it was at first: shape and impulse alone
        tell that, and a claim that asks for more than they tell can never show it."""
        g = e["f"]["gauge"]
        if abs(g) < SURE or not np.isfinite(e["y"]):
            return
        to = float(g > 0)
        if e["y"] != to and self.luck.random() < self.effect[1] / (USUAL if to == 0 else 1 - USUAL):
            e["y"], self.planted = to, self.planted + 1

    # -------------------------------------------------------------------------------- outcomes
    def outcomes(self) -> None:
        """Attached at the end, on the finished prices."""
        s = self.t.s
        first, n = dr.first_way(s), len(s)
        broke: dict = {}
        for t, name in self.breaks:
            broke.setdefault(name, []).append(t)

        def two(t, o):
            v = first[t]
            return np.nan if not np.isfinite(v) or v == 0.5 else float(v if o > 0 else 1 - v)

        def reach(length):
            return max(E["least_bars"], int(E["most_bars"] * length))
        for e in self.cases:
            t = e["t"]
            if e["kind"] == "complete":
                k = reach(e["n"])
                hit = any(t < b <= t + k for b in broke.get(e["name"], []))
                e["y"] = float(hit) if hit or t + k < n else np.nan
                if self.effect is not None and self.effect[0] == "completes":
                    self.lift(e)
            else:
                e["y"] = two(t, e["o"])
        for r in self.pauses:
            t = r["t"]
            side, bar = dr.breaks(s, t, r["low"], r["high"])
            k = reach(r["n"])
            hit = 0 <= bar <= t + k
            r |= {"way_y": two(t, r["way"]), "side": side, "bar": bar,
                  "complete_y": float(hit) if hit or t + k < n else np.nan}

    def broken_pauses(self) -> list[dict]:
        """A pause that breaks, seen at the break and turned to its side: the plain breakout."""
        s, out = self.t.s, []
        first = dr.first_way(s)
        for r in self.pauses:
            if r["side"] == 0 or not self.use[r["bar"]] or r["bar"] - r["t"] > 20:
                continue
            now, o = r["bar"], r["side"]
            q = {"size": r["size"], "volume": r["loud"], "push": r["push"], "way": r["way"],
                 "speed": r["size"] / np.sqrt(max(r["leg_bars"], 1)), "end": r["t"] - r["n"]}
            v = first[now]
            y = np.nan if not np.isfinite(v) or v == 0.5 else float(v if o > 0 else 1 - v)
            f = plain(r | {"n": r["n"] + now - r["t"]}) | edges(r["low"], r["high"], s, now, o)
            out.append({"t": now, "o": o, "y": y, "f": f | around(self.t, q, now, o)})
        return out


def read(job: tuple) -> tuple:
    """(cases, pauses, tape) of one stretch. ``dealt``: number of the draw, None the real bars."""
    piece, i, a, t, use, effect, dealt, pauses = job
    seed = [SEED, abs(int(i)), abs(int(a))]
    if dealt is not None:
        t = seeing.dealt_tape(t, np.random.default_rng([*seed, 10 + dealt]))
    r = Scout(t, use, [*seed, 0 if dealt is None else 1 + dealt], effect, pauses)
    with np.errstate(all="ignore"):
        r.patterns()
        r.outcomes()
        late = r.broken_pauses()
    cases = [{"piece": piece, "i": i, "a": a, **e} for e in r.cases]
    quiet = [{"piece": piece, "i": i, "a": a, "kind": k, "t": p["t"], "o": p["way"],
              "y": p[f"{k}_y"], "f": p["f"]} for p in r.pauses for k in ("complete", "way")]
    quiet += [{"piece": piece, "i": i, "a": a, "kind": "goes_on", **p} for p in late]
    return cases, quiet, r.t, r.planted


def flat(rows: list[dict]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame(columns=["piece", "i", "a", "kind", "t", "o", "y", *FIGURES])
    f = pd.DataFrame([{k: v for k, v in r.items() if k != "f"} | r["f"] for r in rows])
    own = [k for k in FIGURES if k in f]
    f[own] = np.nan_to_num(f[own].to_numpy(float), nan=0.0, posinf=0.0, neginf=0.0)
    return f


def look(stretches, effect=None, dealt=None, pauses: bool = True, processes: int = 1,
         say=None) -> Found:
    """``stretches``: iterable of (coin, first row, tape, eligible bars)."""
    jobs = ((k, i, a, t, use, effect, dealt, pauses) for k, (i, a, t, use) in enumerate(stretches))
    cases, quiet, tapes, planted = [], [], [], 0

    def take(got):
        nonlocal planted
        cases.extend(got[0])
        quiet.extend(got[1])
        tapes.append(got[2])
        planted += got[3]
        if say and len(tapes) % 100 == 0:
            say(f"  {len(tapes)} stretches read, {len(cases)} events")
    if processes > 1:
        with ProcessPoolExecutor(processes) as pool:
            for got in pool.map(read, jobs):
                take(got)
    else:
        for j in jobs:
            take(read(j))
    return Found(flat(cases), flat(quiet), tapes, {"planted": planted, "stretches": len(tapes)})
