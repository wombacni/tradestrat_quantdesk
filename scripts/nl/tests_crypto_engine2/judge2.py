"""The ten tests of stage 2: estimates, p-values, the false-discovery sets, verdicts.

A case counts by its week: a week with its number of cases, at most ten (the base's rule). Every
estimate is a sum and difference of such means ("arms"), so its error follows from what each week
adds to it: weeks are drawn anew in blocks of four, cases and comparison cases together. Beside
this stands a placebo with a known spread. The larger p counts, over both ways, over every
comparison the plan asks for and, for money, over both readings (e1, eb).

A test that lacks cases, a comparison or a reading has p = 1. Nothing is left out in silence: every
row says which of its parts could not be computed (``unread``).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.stats import norm

from .panel import Panel4
from .seeing import Seen, strong
from .stage2 import BASE, CONFIG, FAMILY, FORECAST, FOUR, MONEY, TESTS

from crypto_base import readings as rd  # isort: skip
from crypto_base import stats  # isort: skip

S, M, WON = BASE["stats"], CONFIG["money"], CONFIG["won"]
CAP, LEAST = S["events_a_unit"], (S["least_events"], S["least_units"]["week"])
BLOCK = BASE["levels"]["middle"]["block"]
READINGS = ("e1", "eb")
PAUSE, MATCHED = CONFIG["pause"], "M3 against its pauses"


# ---------------------------------------------------------------------------------------- arms
@dataclass
class Arm:
    """A mean over weeks. ``part``: what each week adds to it less the mean; ``spread``: variance of
    the mean if the cases were dealt again."""

    mean: float
    part: np.ndarray
    spread: float
    cases: int
    weeks: int
    weight: np.ndarray | None = None


def weights(week: np.ndarray, ok: np.ndarray) -> np.ndarray:
    n = np.bincount(week[ok], minlength=int(week.max(initial=0)) + 1)
    return np.where(ok, np.minimum(n, CAP)[week] / np.maximum(n[week], 1), 0.0)


def arm(y: np.ndarray, week: np.ndarray, weeks: int, var: np.ndarray | None = None) -> Arm:
    """``var``: variance of each value under the placebo; default: that of the values."""
    y, week = np.asarray(y, dtype=float), np.asarray(week, dtype=int)
    ok = np.isfinite(y)
    if not ok.any():
        return Arm(np.nan, np.zeros(weeks), np.nan, 0, 0)
    w = weights(week, ok)
    w /= w.sum()
    v = np.where(ok, y, 0.0)
    m = float(w @ v)
    each = np.full(len(y), v[ok].var()) if var is None else np.where(np.isfinite(var), var, 0.0)
    return Arm(m, np.bincount(week, weights=w * (v - m) * ok, minlength=weeks),
               float((w ** 2) @ each), int(ok.sum()), len(np.unique(week[ok])), w)


@dataclass
class Gap:
    """arm A, or A minus B, against zero (``shift``: what the placebo gives on average)."""

    value: float
    part: np.ndarray
    spread: float
    enough: bool
    shift: float = 0.0

    def p(self, draws: int, seed: int = 1) -> dict:
        """One-sided p for "above zero": the larger of weeks drawn anew and the placebo."""
        if not self.enough or not np.isfinite(self.value):
            return {"p": 1.0, "boot": 1.0, "deal": 1.0, "error": np.nan}
        x = drawn(self.part, draws, seed)
        boot = (1 + int((x >= self.value).sum())) / (1 + len(x))
        sd = np.sqrt(self.spread) if self.spread > 0 else np.nan
        deal = float(norm.sf((self.value - self.shift) / sd)) if np.isfinite(sd) else 1.0
        return {"p": max(boot, deal), "boot": boot, "deal": deal,
                "error": float(max(x.std(), sd if np.isfinite(sd) else 0.0))}


def drawn(part: np.ndarray, draws: int, seed: int) -> np.ndarray:
    starts = stats._starts(len(part), BLOCK, draws, seed)
    c = np.concatenate([[0.0], np.cumsum(np.r_[part, part[:BLOCK]])])
    return (c[starts + BLOCK] - c[starts]).sum(axis=1)


def enough(*arms: Arm) -> bool:
    return all(a.cases >= LEAST[0] and a.weeks >= LEAST[1] for a in arms)


def gap(a: Arm, *less: Arm, more: tuple = ()) -> Gap:
    """a minus the arms of ``less`` plus those of ``more``."""
    every = [(1, a), *((-1, b) for b in less), *((1, b) for b in more)]
    return Gap(sum(s * x.mean for s, x in every), sum(s * x.part for s, x in every),
               sum(x.spread for _, x in every), enough(*(x for _, x in every)))


# --------------------------------------------------------------------------------- the cases
@dataclass
class Cases:
    """All tables with the outcomes turned into the impulse's direction, and money readings."""

    seen: Seen
    weeks: int
    events: pd.DataFrame
    pauses: pd.DataFrame
    dealt: pd.DataFrame
    near: np.ndarray                       # nearest pauses of every event of his kind, -1: none
    like: tuple = ()                       # what they agree in, scaled: (events, pauses)
    money: dict = field(default_factory=dict)
    balance: dict = field(default_factory=dict)


def turned(f: pd.DataFrame) -> pd.DataFrame:
    """``with``: the price went the impulse's way first; ``usual``: how often it does so from any
    bar of the coin and year; ``on``: it broke on the impulse's side."""
    up = f["way"].to_numpy() > 0
    first, base = f["first"].to_numpy(float), f["base"].to_numpy(float)
    on = np.where(f["broke"] == 0, np.nan, (f["broke"] == f["way"]).astype(float))
    return f.assign(**{"with": np.where(up, first, 1 - first), "on": on,
                       "usual": np.where(up, base, 1 - base)})


def usable(f: pd.DataFrame) -> pd.DataFrame:
    ok = np.isfinite(f["first"].to_numpy(float)) & (f["size"].to_numpy(float) > 0) & (
        f["loud"].to_numpy(float) > 0)
    return turned(f[ok].reset_index(drop=True))


def cases(p: Panel4, seen: Seen, dropped: tuple = ()) -> Cases:
    """``dropped``: kinds the owner's second round has thrown out. Their events leave; nothing takes
    their place, and their pauses stay pauses."""
    e, d = (usable(f[~f["name"].isin(list(dropped))]) for f in (seen.events, seen.dealt))
    q = usable(seen.pauses)
    own = his(e, seen.limits)
    near = np.full((len(e), PAUSE["nearest"]), -1)
    balance: dict = {}
    e, q = moved(p, e), moved(p, q)
    like = tuple(np.zeros((len(f), 5 + len(PAUSE["moves"]))) for f in (e, q))
    if own.sum() >= 5 and len(q):
        near[own], balance, like[0][own], like[1][:] = nearest(e[own], q)
    out = Cases(seen, p.weeks, e, q, d, near, like, balance=balance)
    out.money = money(p, out)
    return out


def moved(p: Panel4, f: pd.DataFrame) -> pd.DataFrame:
    """How far the price has gone in the impulse's direction over the last bars, in usual moves. A
    drift that goes on by itself is in a pattern and in its pauses alike only if these agree."""
    if not len(f):
        return f.assign(**{f"move_{h}": np.zeros(0) for h in PAUSE["moves"]})
    c, span = p.logs["close"], pd.DataFrame(p.logs["high"] - p.logs["low"])
    u = span.rolling(60).median().shift(1).to_numpy()
    t, i, way = (f[k].to_numpy(int) for k in ("row", "i", "way"))

    def move(h):
        return np.nan_to_num(way * (c[t, i] - c[np.maximum(t - h, 0), i]) / (u[t, i] * np.sqrt(h)))
    return f.assign(**{f"move_{h}": move(h) for h in PAUSE["moves"]})


def nearest(e: pd.DataFrame, q: pd.DataFrame) -> tuple[np.ndarray, dict, np.ndarray, np.ndarray]:
    """(rows of the nearest pauses of every event, -1 where there are too few; how far events and
    their pauses differ on average, in standard deviations; the scaled figures of both). Same
    direction and year. Nothing that follows a case is asked."""
    logs = ["size", "loud", "n", "range"]
    cols, k = [*logs, "back", *(f"move_{h}" for h in PAUSE["moves"])], PAUSE["nearest"]

    def z(f):
        x = f[cols].to_numpy(float).copy()
        x[:, : len(logs)] = np.log(np.maximum(x[:, : len(logs)], 1e-3))
        return x
    a, b = z(e), z(q)
    lo, hi = np.percentile(a, [1, 99], axis=0)
    a, b = np.clip(a, lo, hi), np.clip(b, lo - 1, hi + 1)
    sd = np.maximum(a.std(axis=0), 1e-9)
    who, away = np.full((len(e), k), -1), np.full(a.shape, np.nan)
    there = q.groupby(["way", "year"]).indices
    for key, own in e.groupby(["way", "year"]).indices.items():
        x = there.get(key)
        if x is None or len(x) < 10 * k:
            continue
        for m in np.array_split(own, max(1, len(own) // 200)):
            d = (((a[m, None, :] - b[None, x, :]) / sd) ** 2).sum(axis=2)
            who[m] = x[np.argpartition(d, k, axis=1)[:, :k]]
            away[m] = (a[m] - b[who[m]].mean(axis=1)) / sd
    some = np.isfinite(away[:, 0])
    return who, dict(zip(cols, (away[some].mean(axis=0) if some.any() else np.zeros(len(cols))
                                ).round(2).tolist(), strict=True)), a / sd, b / sd


def his(f: pd.DataFrame, limits: dict) -> np.ndarray:
    return (f["family"].isin(FOUR) & strong(f, limits)).to_numpy()


def cell(c: Cases, f: pd.DataFrame, name: str) -> np.ndarray:
    """The cases of D1 to D4, and the two that are only described."""
    k = his(f, c.seen.limits)
    if name in ("D2", "D4", "up"):
        k = k & ((f["way"] < 0) if name in ("D2", "D4") else (f["way"] > 0)).to_numpy()
    if name in ("D3", "D4"):
        k = k & (f["family"] == "symmetrical triangle").to_numpy()
    return k


# ---------------------------------------------------------------------------------- forecasts
def of_pauses(c: Cases, k: np.ndarray, y: np.ndarray, z: np.ndarray) -> Gap:
    """Events less the mean of their nearest pauses. What still differs between the two (a little
    volume, range, recent movement) is taken out by a line fitted on the pauses alone. A pause that
    serves many events counts with all of them. Placebo: the word "pattern" dealt again among an
    event and its pauses."""
    e = c.events
    ok = k & (c.near[:, 0] >= 0) & np.isfinite(y)
    if len(z):
        ok &= np.isfinite(z[c.near]).any(axis=1)
    week = e["week"].to_numpy(int)
    if not ok.any():
        return Gap(np.nan, np.zeros(c.weeks), np.nan, False)
    w = weights(week, ok)
    w /= w.sum()
    who = c.near[ok]
    has = np.isfinite(z[who])
    n = has.sum(axis=1, keepdims=True)                         # a pause at the end has no outcome
    b = np.bincount(who.ravel(), weights=(w[ok][:, None] / n * has).ravel(), minlength=len(z))
    xe, xq = c.like
    used = np.unique(c.near[c.near[:, 0] >= 0])
    used = used[np.isfinite(z[used])]
    z = np.nan_to_num(z)
    if len(used) >= LEAST[0]:
        line = np.linalg.lstsq(np.c_[np.ones(len(used)), xq[used]], z[used], rcond=None)[0][1:]
        beside = (xq[who] * has[:, :, None]).sum(axis=1) / n
        y = y.copy()
        y[ok] -= (xe[ok] - beside) @ line
    m1, m2 = float(w[ok] @ y[ok]), float(b @ z)
    pw = c.pauses["week"].to_numpy(int)
    part = np.bincount(week[ok], weights=w[ok] * (y[ok] - m1), minlength=c.weeks) - np.bincount(
        pw, weights=b * (z - m2), minlength=c.weeks)
    v = np.column_stack([y[ok], np.where(has, z[who], np.nan)])
    d = v - (np.nansum(v, axis=1, keepdims=True) - v) / n
    spread = float((w[ok] ** 2) @ np.nanmean(d ** 2, axis=1))
    good = ok.sum() >= LEAST[0] and len(np.unique(week[ok])) >= LEAST[1] and (
        len(np.unique(who)) >= LEAST[0])
    return Gap(m1 - m2, part, spread, bool(good))


def direction(c: Cases, k: np.ndarray, kd: np.ndarray, sign: int = 1) -> dict[str, Gap]:
    """The three comparisons of D1 to D4. ``sign`` -1: the opposite reading."""
    e, d = c.events, c.dealt
    y, usual = sign * e["with"].to_numpy(float), sign * e["usual"].to_numpy(float)
    a = arm(np.where(k, y - usual, np.nan), e["week"].to_numpy(int), c.weeks)
    z = arm(np.where(kd, sign * (d["with"] - d["usual"]).to_numpy(float), np.nan),
            d["week"].to_numpy(int), c.weeks)
    return {"usual": gap(a), "dealt": gap(a, z),
            "pause": of_pauses(c, k, y, sign * c.pauses["with"].to_numpy(float))}


def zones(c: Cases, k: np.ndarray | None = None) -> dict[str, Gap]:
    t = c.seen.touches
    k = np.ones(len(t), bool) if k is None else k
    real, y, week = t["real"].to_numpy(bool), t["turned"].to_numpy(float), t["week"].to_numpy(int)
    a, b = (arm(np.where(k & r, y, np.nan), week, c.weeks) for r in (real, ~real))
    return {"random": gap(a, b)}


def thirds(g: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    if not np.isfinite(g).any():
        return (np.zeros(len(g), bool),) * 2
    lo, hi = np.nanquantile(g, [1 / 3, 2 / 3])
    with np.errstate(invalid="ignore"):
        return g >= hi, g <= lo


def pressure(c: Cases, k: np.ndarray | None = None) -> dict[str, Gap]:
    """Share that rises first, less the coin's usual: top less bottom third of the gauge. Then the
    same less that of the gauge with buyers dealt among bars of like movement."""
    e = c.events
    k = np.ones(len(e), bool) if k is None else k
    y, week = (e["first"] - e["base"]).to_numpy(float), e["week"].to_numpy(int)
    a, b, a2, b2 = (arm(np.where(k & m, y, np.nan), week, c.weeks)
                    for g in ("gauge", "gauge2") for m in thirds(e[g].to_numpy(float)))
    return {"usual": gap(a, b), "price alone": gap(a, b, a2, more=(b2,))}


# -------------------------------------------------------------------------------------- money
@dataclass
class Trades:
    """Signals of one kind: bar, coin, week, and both readings before costs, turned so that a gain
    is positive; ``cost``: what a case pays; ``mu``, ``var``: a random coin of the class then."""

    row: np.ndarray
    i: np.ndarray
    week: np.ndarray
    cls: np.ndarray
    year: np.ndarray
    value: dict
    cost: np.ndarray
    mu: dict
    var: dict
    vol: np.ndarray


def trades(p: Panel4, row, i, hold: int, sign: int = 1, trips: int = 1) -> Trades:
    row, i = np.asarray(row, dtype=int), np.asarray(i, dtype=int)
    v = p.view
    order = np.lexsort((i, row))
    row, i = row[order], i[order]
    value, mu, var = {}, {}, {}
    for k in READINGS:
        e = v.reading(k, hold)
        value[k] = sign * e[row, i].astype(float)
        m, s = (stats.pick_moments(e, p.pool, p.cls, row, i) if len(row) else
                (np.zeros(0), np.zeros(0)))
        mu[k], var[k] = sign * m, s
    cost = trips * (2 * rd.HEADLINE + v.spreads(hold)[row, i].astype(float))
    return Trades(row, i, p.week[row], p.cls[row, i], p.year[row], value, cost, mu, var,
                  sign * v.e_vol(hold)[row, i].astype(float))


def quiet(row: np.ndarray, i: np.ndarray, bars: int) -> np.ndarray:
    """Signals of a coin less than ``bars`` bars after its last counted one are left out."""
    keep, last = np.zeros(len(row), dtype=bool), {}
    for k in np.lexsort((i, row)):
        if row[k] - last.get(i[k], -bars - 1) > bars:
            keep[k], last[i[k]] = True, row[k]
    return keep


def plain_breaks(p: Panel4, not_near: tuple[np.ndarray, np.ndarray]) -> tuple:
    """First closes above the highest price of the 20 bars before, three bars away from every
    signal that is compared with them."""
    h, c = p.logs["high"], p.logs["close"]
    top = pd.DataFrame(h).shift(1).rolling(M["plain"]).max().to_numpy()
    with np.errstate(invalid="ignore"):
        hit = (c > top) & p.use
    for k in range(-3, 4):
        r = np.clip(not_near[0] + k, 0, len(hit) - 1)
        hit[r, not_near[1]] = False
    row, i = np.nonzero(hit)
    keep = quiet(row, i, M["quiet"])
    return row[keep], i[keep]


def left_out(p: Panel4, e: pd.DataFrame, q: pd.DataFrame) -> dict:
    """For M3: what every event and every pause gained for those who were not in it, before costs,
    and the costs. An event is compared with its own nearest pauses, as in D1."""
    v, cost = p.view, 2 * (2 * rd.HEADLINE + p.view.spreads(M["out"]))

    def at(x, f):
        return x[f["row"].to_numpy(int), f["i"].to_numpy(int)].astype(float)
    return {k: (-at(v.reading(k, M["out"]), e), -at(v.reading(k, M["out"]), q))
            for k in READINGS} | {"cost": (at(cost, e), at(cost, q))}


def money(p: Panel4, c: Cases) -> dict[str, tuple[Trades, Trades]]:
    """(signals, comparison) of M1 to M4."""
    e, q, t, lim = c.events, c.pauses, c.seen.touches, c.seen.limits
    up = ((e["broke"] == 1) & (e["bar"] >= 0)).to_numpy()
    k1 = up & his(e, lim) & (e["way"] > 0).to_numpy()
    k2 = up & (e["expects"] > 0).to_numpy() & (e["gauge"] > 0).to_numpy()
    out = {}
    for name, k in (("M1", k1), ("M2", k2)):
        at = e["bar"].to_numpy(int)[k], e["i"].to_numpy(int)[k]
        some = quiet(*at, M["quiet"])
        at = at[0][some], at[1][some]
        out[name] = trades(p, *at, M["hold"]), trades(p, *plain_breaks(p, at), M["hold"])
    k = his(e, lim) & (e["way"] < 0).to_numpy()
    z = (strong(q, lim) & (q["way"] < 0)).to_numpy()
    out["M3"] = tuple(trades(p, f["row"][m], f["i"][m], M["out"], -1, 2)
                      for f, m in ((e, k), (q, z)))
    out[MATCHED] = left_out(p, e, q)
    low = (t["side"] < 0).to_numpy() & np.isfinite(t["turned"].to_numpy(float))
    pair = []
    for m in (t["real"].to_numpy(bool), ~t["real"].to_numpy(bool)):
        at = t["bar"].to_numpy(int)[low & m], t["i"].to_numpy(int)[low & m]
        some = quiet(*at, M["quiet"])
        pair.append(trades(p, at[0][some], at[1][some], M["hold"]))
    out["M4"] = tuple(pair)
    return out


def paid(c: Cases, name: str, only=None) -> dict[str, Gap]:
    """For each reading: after costs above zero; before costs above the comparison, so that trading
    less, or in cheaper coins, is no gain."""
    a, b = c.money[name]
    out = {}
    for k in READINGS:
        def one(t: Trades, x, k=k):
            keep = np.ones(len(t.row), bool) if only is None else only(t)
            return arm(np.where(keep, x, np.nan), t.week, c.weeks, t.var[k])
        net = gap(one(a, a.value[k] - a.cost))
        net.shift = one(a, a.mu[k] - a.cost).mean             # a random coin pays the same
        out[f"{k} after costs"] = net
        out[f"{k} over comparison"] = over_pauses(c, k, only) if name == "M3" else gap(
            one(a, a.value[k]), one(b, b.value[k]))
    return out


def over_pauses(c: Cases, reading: str, only=None, after: bool = False) -> Gap:
    """M3 against the same for the nearest pauses. ``after``: with the costs of both."""
    x, (ce, cq) = c.money[MATCHED], c.money[MATCHED]["cost"]
    y, z = x[reading]
    k = cell(c, c.events, "D2") & (np.ones(len(y), bool) if only is None else only(c.events))
    return of_pauses(c, k, y - ce * after, z - cq * after)


# ------------------------------------------------------------------------------------ the rows
def parts(c: Cases, name: str, which=None) -> dict[str, Gap]:
    """The comparisons of a test. ``which``: (column, value) for a part of the cases."""
    def sub(f):
        return np.ones(len(f), bool) if which is None else which(f)
    if name in FORECAST[:4]:
        return direction(c, cell(c, c.events, name) & sub(c.events),
                         cell(c, c.dealt, name) & sub(c.dealt))
    if name == "Z":
        return zones(c, sub(c.seen.touches))
    if name == "P":
        return pressure(c, sub(c.events))
    return paid(c, name, None if which is None else which)


def main_of(name: str) -> str:
    """The comparison whose figure is quoted."""
    return {"Z": "random", "P": "usual"}.get(name, "pause" if name in FORECAST else
                                             "e1 after costs")


def of_year(y: int):
    return lambda f: np.asarray(f.year if isinstance(f, Trades) else f["year"]) == y


def of_class(g: int):
    return lambda f: np.asarray(f.cls if isinstance(f, Trades) else f["cls"]) == g


def busiest(c: Cases, name: str) -> np.ndarray:
    """The weeks that hold most cases of a test."""
    if name in MONEY:
        w = c.money[name][0].week
    elif name == "Z":
        w = c.seen.touches.loc[c.seen.touches["real"].astype(bool), "week"].to_numpy(int)
    else:
        w = c.events.loc[np.ones(len(c.events), bool) if name == "P" else cell(c, c.events, name),
                         "week"].to_numpy(int)
    n = np.bincount(w, minlength=c.weeks)
    return np.argsort(-n, kind="stable")[: WON["busiest"]]


def counts(c: Cases, name: str) -> tuple[int, int, int]:
    """(cases, weeks, comparison cases)."""
    if name in MONEY:
        a, b = c.money[name]
        ok = np.isfinite(a.value["e1"])
        return int(ok.sum()), len(np.unique(a.week[ok])), int(np.isfinite(b.value["e1"]).sum())
    if name == "Z":
        t = c.seen.touches[np.isfinite(c.seen.touches["turned"].to_numpy(float))]
        real = t["real"].astype(bool)
        return int(real.sum()), t.loc[real, "week"].nunique(), int((~real).sum())
    e = c.events[cell(c, c.events, name)] if name != "P" else c.events[
        np.isfinite(c.events["gauge"].to_numpy(float))]
    near = c.near[cell(c, c.events, name)] if name != "P" else c.near[:0]
    other = len(np.unique(near[near >= 0]))
    return len(e), e["week"].nunique(), other


def row(c: Cases, name: str, draws: int) -> dict:
    got = parts(c, name)
    ps = {k: g.p(draws) for k, g in got.items()}
    lead = main_of(name)
    n, weeks, other = counts(c, name)
    years = {y: value(parts(c, name, of_year(y)), name) for y in range(2020, 2025)}
    classes = [value(parts(c, name, of_class(g)), name) for g in range(3)]
    out_ = np.isin
    top = busiest(c, name)
    rest = value(parts(c, name, lambda f: ~out_(np.asarray(
        f.week if isinstance(f, Trades) else f["week"]), top)), name)
    smallest = min((g.value for g in got.values()), default=np.nan)
    error = max((x["error"] for x in ps.values()), default=np.nan)
    unread = [k for k, x in ps.items() if x["p"] == 1.0 and not got[k].enough]
    r = {"test": name, "tier": "forecast" if name in FORECAST else "money", "cases": n,
         "weeks": weeks, "comparison_cases": other, "estimate": got[lead].value,
         "error": ps[lead]["error"], "smallest_gap": smallest, "largest_error": error,
         "p": max(x["p"] for x in ps.values()), "unread": "; ".join(unread),
         "found_alone_with_80": 2.49 * error, "years_same_sign": sum(v > 0 for v in years.values()),
         "classes_same_sign": sum(v > 0 for v in classes), "without_busiest_weeks": rest}
    for k, g in got.items():
        r |= {f"{k}: gap": g.value, f"{k}: error": ps[k]["error"], f"{k}: p": ps[k]["p"]}
    r |= {f"year_{y}": v for y, v in years.items()}
    r |= {f"class_{w}": v for w, v in zip(BASE["classes"]["names"], classes, strict=True)}
    if name in MONEY:
        a, b = c.money[name]
        r |= {"before_costs": arm(a.value["e1"], a.week, c.weeks).mean,
              "cost_a_case": float(np.nanmean(a.cost)) if len(a.cost) else np.nan,
              "over_comparison_after_costs": (
                  over_pauses(c, "e1", after=True) if name == "M3" else gap(
                      arm(a.value["e1"] - a.cost, a.week, c.weeks),
                      arm(b.value["e1"] - b.cost, b.week, c.weeks))).value,
              "same_volatility": arm(a.vol, a.week, c.weeks).mean,
              "without_best_year": without_best(c, name)}
    return r


def without_best(c: Cases, name: str) -> float:
    got = [parts(c, name, lambda f, y=y: ~of_year(y)(f))[main_of(name)].value
           for y in range(2020, 2025)]
    got = [v for v in got if np.isfinite(v)]
    return min(got) if got else np.nan


def value(got: dict[str, Gap], name: str) -> float:
    """The quoted comparison on a part of the cases."""
    return float(got[main_of(name)].value)


def table(c: Cases, draws: int = CONFIG["calibration"]["draws"]) -> pd.DataFrame:
    f = pd.DataFrame([row(c, t, draws) for t in TESTS])
    return verdicts(form_sets(f))


def form_sets(f: pd.DataFrame) -> pd.DataFrame:
    """One false-discovery set over all ten tests. A money test must also hold in the set of the
    four, so that a find about geometry cannot let it in."""
    inside = stats.benjamini_hochberg(f["p"].to_numpy(float))
    own = (f["tier"] == "money").to_numpy()
    four = np.zeros(len(f), dtype=bool)
    four[own] = stats.benjamini_hochberg(f.loc[own, "p"].to_numpy(float))
    return f.assign(in_set=inside & (~own | four))


def verdicts(f: pd.DataFrame) -> pd.DataFrame:
    """``steady``: the plan's further conditions. Words: won, hint, open, too few cases; for money
    "to the book" stands where a book has to decide."""
    out, ok = [], []
    for r in f.to_dict("records"):
        s = r["years_same_sign"] >= WON["years"] and r["classes_same_sign"] >= WON["classes"]
        s = s and r["without_busiest_weeks"] > 0
        if r["tier"] == "forecast":
            s = s and r["smallest_gap"] >= WON["points"]
        else:
            s = s and r["over_comparison_after_costs"] > 0 and r["same_volatility"] > 0 and (
                r["without_best_year"] > 0)
        few = r["cases"] < LEAST[0] or r["weeks"] < LEAST[1]
        ok.append(bool(s))
        out.append("too few cases" if few else "open" if not r["in_set"] else
                   "in the set, not steady" if not s else
                   "won" if r["tier"] == "forecast" else "to the book")
    return f.assign(steady=ok, verdict=out)


# --------------------------------------------------------------------------- described, no test
def described(c: Cases, draws: int) -> pd.DataFrame:
    """Beside the tests, with errors and without a verdict."""
    e, d, rows = c.events, c.dealt, []

    def add(what, got: dict[str, Gap], n: int):
        for k, g in got.items():
            x = g.p(draws)
            rows.append({"what": what, "against": k, "cases": n, "gap": g.value,
                         "error": x["error"]})
    up, upd = cell(c, e, "up"), cell(c, d, "up")
    add("goes on after a strong, loud rise (the mirror image of D2)", direction(c, up, upd),
        int(up.sum()))
    add("falls after a strong, loud rise", direction(c, up, upd, -1), int(up.sum()))
    lim = c.seen.limits
    k = his(e, lim)
    y = e["on"].to_numpy(float)
    add("breaks on the side of the impulse (depends on where the price stands)",
        {"dealt": gap(arm(np.where(k, y, np.nan), e["week"].to_numpy(int), c.weeks),
                      arm(np.where(his(d, lim), d["on"], np.nan), d["week"].to_numpy(int),
                          c.weeks))},
        int(k.sum()))
    for name in dict.fromkeys(FAMILY.values()):
        k, kd = ((f["family"] == name).to_numpy() & strong(f, lim).to_numpy() for f in (e, d))
        add(f"goes on: {name}", direction(c, k, kd) if name in FOUR else
            {x: g for x, g in direction(c, k, kd).items() if x != "pause"}, int(k.sum()))
    return pd.DataFrame(rows, columns=["what", "against", "cases", "gap", "error"])
