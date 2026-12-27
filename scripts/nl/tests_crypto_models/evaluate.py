"""The readings of a forecast and the family of 35 tests.

Every test is on mean returns. The neutral spread is the mean eb of the best less the worst fifth of
the forecast after a regression of each moment on the ranks of own volatility, its square and beta.
The book holds the best fifth until a coin leaves the best two fifths; its reading is the mean e1 of
what is held after 10 bp and the half-spread on what is really traded.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from crypto_base import readings as rd
from crypto_base import stats
from crypto_base.settings import CONFIG as BASE

from .features import Grid, ranks
from .settings import CONFIG, HOURS, MODELS

B, CLASSES = CONFIG["books"], BASE["classes"]["names"]
FEE = rd.fee(B["fee"])
READINGS = ("e1", "eb", "e_vol")


# -------------------------------------------------------------------------------- the forecast
def ordered(z: np.ndarray, use: np.ndarray, seed: int = 0) -> np.ndarray:
    """Ranks of the moment with equal forecasts in a seeded random order: few trees give few
    different values, and the order of the columns must not decide."""
    noise = np.random.default_rng([BASE["seed"], 77, seed]).random(z.shape)
    return ranks(z, use) + 1e-5 * (noise - 0.5)


def neutral(z: np.ndarray, use: np.ndarray, takes: list[np.ndarray]) -> np.ndarray:
    """What a regression of each moment on ``takes`` (moments x coins) and a constant leaves of the
    forecast's rank. A missing value of a regressor counts as the middle."""
    y = ordered(z, use)
    ok = np.isfinite(y)
    a = np.stack([np.ones(y.shape), *(np.nan_to_num(x) for x in takes)], axis=2) * ok[:, :, None]
    y0 = np.where(ok, y, 0.0)
    xx = np.einsum("mck,mcl->mkl", a, a) + 1e-8 * np.eye(a.shape[2])
    w = np.linalg.solve(xx, np.einsum("mck,mc->mk", a, y0)[:, :, None])[:, :, 0]
    return np.where(ok, y - np.einsum("mck,mk->mc", a, w), np.nan)


def usual_takes(g: Grid, k: np.ndarray, use: np.ndarray) -> list[np.ndarray]:
    """Ranks of own volatility, its square, and beta."""
    v = ranks(g.vol[k], use)
    return [v, v * v, ranks(g.beta[k], use)]


def mean_of(e: np.ndarray, mask: np.ndarray) -> np.ndarray:
    ok = mask & np.isfinite(e)
    n = ok.sum(axis=1)
    return np.where(n > 0, np.where(ok, e, 0.0).sum(axis=1) / np.maximum(n, 1), np.nan)


@dataclass
class Series:
    """One value per moment, with those of the three size classes. ``k``: numbers of the
    decisions."""

    k: np.ndarray
    x: np.ndarray
    by_class: np.ndarray                                  # moments x 3

    def minus(self, other: Series) -> Series:
        return Series(self.k, self.x - other.x, self.by_class - other.by_class)


def spread(g: Grid, k: np.ndarray, n: np.ndarray, e: np.ndarray, use: np.ndarray | None = None
           ) -> Series:
    """Mean reading ``e`` of the best less the worst fifth of ``n``, tables on the decisions
    ``k``."""
    use, cls = g.use[k] if use is None else use, g.cls[k]
    top, low = rd.outer(n, use)
    parts = [mean_of(e, top & (cls == c)) - mean_of(e, low & (cls == c)) for c in range(3)]
    return Series(k, mean_of(e, top) - mean_of(e, low), np.stack(parts, axis=1))


# ------------------------------------------------------------------------------------ the book
def held_coins(z: np.ndarray, use: np.ndarray, slices: int, day: np.ndarray, band: bool = True
               ) -> np.ndarray:
    """What each decision holds: coins enter in the best fifth and stay while they are in the best
    two fifths and eligible. Each slice (day number modulo ``slices``) is a book of its own."""
    fifth = rd.tiles(ordered(z, use, 1), use, B["enter"])
    enough = (fifth >= 0).sum(axis=1) >= BASE["groups"]["least"]
    enter, stay = fifth == B["enter"] - 1, fifth >= B["stay"]
    out, now = np.zeros(use.shape, dtype=bool), np.zeros((slices, use.shape[1]), dtype=bool)
    for t in range(len(out)):
        s = day[t] % slices
        if enough[t]:
            now[s] = enter[t] | (now[s] & stay[t]) if band else enter[t]
        else:
            now[s] &= use[t]                              # too few to choose from: only exits
        out[t] = now[s]
    return out


@dataclass
class Book:
    held: np.ndarray                                      # moments x coins
    readings: dict                                        # e1, eb, e_vol: Series after costs
    gross: dict                                           # the same before costs
    traded: np.ndarray                                    # sum of |weight traded| per decision


def book(g: Grid, h: int, k: np.ndarray, held: np.ndarray, fee: float = FEE) -> Book:
    """What the coins held at the decisions ``k`` make. Weights are equal at every decision."""
    cls, slices, day = g.cls[k], CONFIG["slices"][h], g.day[k]
    w = held / np.maximum(held.sum(axis=1, keepdims=True), 1)
    f, hs = np.nan_to_num(g.f[h][k]), g.hs[k]
    trade, before = np.empty(w.shape), {}
    for t in range(len(k)):
        s = day[t] % slices
        old = before.get(s)
        trade[t] = np.abs(w[t] - old) if old is not None else w[t]
        grown = w[t] * (1 + f[t])                         # the weights at the next decision
        before[s] = grown / max(1 + float(w[t] @ f[t]), 1e-9)
    cost = trade * (fee + hs)
    paid = cost.sum(axis=1)
    total = np.stack([(w * (cls == c)).sum(axis=1) for c in range(3)], axis=1)
    paid_by = np.stack([(cost * (cls == c)).sum(axis=1) for c in range(3)], axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        paid_by = np.where(total > 0, paid_by / total, np.nan)
    net, gross = {}, {}
    left = ~held.any(axis=1) & (paid > 0)                 # all sold: cash, less what selling cost
    for name, e in (("e1", g.e1[h][k]), ("eb", g.eb[h][k]), ("e_vol", g.e_vol[h][k])):
        parts = np.stack([mean_of(e, held & (cls == c)) for c in range(3)], axis=1)
        gross[name] = Series(k, np.where(left, 0.0, mean_of(e, held)), parts)
        net[name] = Series(k, gross[name].x - paid, parts - paid_by)
    return Book(held, net, gross, trade.sum(axis=1))


# ------------------------------------------------------------------------------- one estimate
def newey_west_t(x: np.ndarray, lags: int) -> float:
    from bench.stats import mean_t

    x = np.asarray(x, dtype=float)
    if len(x) < lags + 3 or not x.std() > 1e-15 * (1 + np.abs(x).max()):
        return 0.0
    return float(mean_t(x, lags)["t"])


def sample_of(g: Grid, s: Series, kind: str) -> stats.Sample:
    """The series in units. A decision at midnight belongs to the day that begins."""
    t = g.times[s.k]
    unit, size = stats.units(t, kind)
    month = np.full(size, -1)
    month[unit[::-1]] = (t.year * 12 + t.month - 1).to_numpy()[::-1]
    month = pd.Series(month).replace(-1, np.nan).ffill().bfill().fillna(0).to_numpy(int)
    out = stats.Sample(size, month // 12, month=month)
    out.add(unit, s.x)
    for c in range(3):
        out.add_class(unit, s.by_class[:, c], 0, c)
    return out


def read(g: Grid, s: Series, kind: str, draws: int, sided: int = 1, margin: float = 0.0) -> dict:
    """Estimate, interval and p: the larger of a bootstrap over blocks of units and Newey-West.
    ``sided``: 1 or -1, or 0 for two-sided (twice the smaller side). ``margin``: how far the mean
    must lie beyond zero, on either side."""
    from scipy.stats import t as student

    if margin and not sided:
        two = [read(g, s, kind, draws, d, margin) for d in (1, -1)]
        best = min(two, key=lambda r: r["p"])
        return best | {"p": min(1.0, 2 * best["p"])}
    if margin:
        margin *= sided
        s = Series(s.k, s.x - margin, s.by_class)
    a = sample_of(g, s, kind)
    if not (a.n > 0).any():
        return {"p": 1.0, "estimate": np.nan, "direction": sided, "enough": False}
    block, lags = CONFIG["block"][kind], CONFIG["newey_west"][kind]
    by = stats.sides(a, kind, block, draws, BASE["seed"])
    x = a.series()
    x = x[np.isfinite(x)]
    t = newey_west_t(x, lags)
    # N17: overlapping outcomes leave about one independent value a block, not one a unit
    free = len(x) if CONFIG["newey_west_freedom"] == "units" else int(np.ceil(len(x) / block))
    p = {d: max(by[d], float(student.sf(d * t, max(free - 1, 1)))) for d in (1, -1)}
    way = sided or (1 if p[1] <= p[-1] else -1)
    boot = a.bootstrap(draws, block, BASE["seed"])
    low, high = np.quantile(boot, [0.025, 0.975]) if len(boot) else (np.nan, np.nan)
    est = a.estimate()
    return {"p": p[sided] if sided else min(1.0, 2 * p[way]), "direction": way,
            "estimate": est + margin, "margin": abs(margin), "low": float(low) + margin,
            "high": float(high) + margin, "t": t, "units": int((a.n[:, 0] > 0).sum()),
            "enough": a.enough(kind), "plain_mean": a.estimate(plain=True) + margin,
            "without_best_year": a.without_best_year(way) + margin,
            "found_with_80": stats.least_effect(float(boot.std())) if len(boot) else np.nan,
            **{n: a.of_class(c) for c, n in enumerate(CLASSES)},
            **{f"year_{y}": v + margin for y, v in a.years().items()}}


def steady(r: dict) -> bool:
    """Points 2 and 3 of the map: the sign holds without the best year, by the plain mean, in two of
    the three size classes, and against coins of the same volatility class."""
    d = r["direction"]

    def same(k):
        return bool(np.isfinite(r.get(k, np.nan)) and np.sign(r[k]) == d)
    return same("without_best_year") and same("plain_mean") and same("same_volatility") and sum(
        same(n) for n in CLASSES) >= CONFIG["passing"]["classes"]


# ------------------------------------------------------------------------------ the 35 tests
def book_test(g: Grid, series: dict, kind: str, draws: int, margin: float) -> dict:
    """The reading or readings named in the settings; the larger p counts. ``p_e1``, ``p_eb``: both,
    whichever decides."""
    got = {n: read(g, series[n], kind, draws, 1, margin) for n in ("e1", "eb")}
    worst = max((got[n] for n in B["readings"]), key=lambda r: r["p"])
    first = got[B["readings"][0]]
    return first | {"p": worst["p"], **{f"p_{n}": r["p"] for n, r in got.items()},
                    "same_volatility": sample_of(g, series["e_vol"], kind).estimate(),
                    "net_of_beta": sample_of(g, series["eb"], kind).estimate()}


def find_book(g: Grid, h: int, k: np.ndarray, held: np.ndarray, draws: int) -> dict:
    """The book of a confirmed find under the conditions of a model's book: the larger p of e1 and
    eb, and :func:`steady`. Its family is that of the finds, so the p has a limit of its own."""
    r = book_test(g, book(g, h, k, held).readings, CONFIG["unit"][h], draws, 0.0)
    calm = steady(r)
    return {"book_estimate": r["estimate"], "book_low": r.get("low", np.nan),
            "book_high": r.get("high", np.nan), "book_net_of_beta": r["net_of_beta"],
            "book_p_e1": r["p_e1"], "book_p_eb": r["p_eb"], "book_steady": calm,
            "book_holds": bool(calm and r["enough"] and r["p"] < CONFIG["passing"]["find_p"])}


class Judge:
    """The readings of the models of one schedule."""

    def __init__(self, g: Grid, tables: dict[str, np.ndarray]):
        """``tables[model]``: decisions x coins x holding times, NaN off the test period."""
        self.g, self.z, self.k, self.flat, self.books = g, tables, {}, {}, {}
        first = next(iter(tables.values()))
        for c, h in enumerate(HOURS):
            k = g.moments(h)
            k = self.k[h] = k[np.isfinite(first[k, :, c]).any(axis=1)]
            use = g.use[k]
            takes = usual_takes(g, k, use)
            for m, z in tables.items():
                self.flat[m, h] = neutral(z[k, :, c], use, takes)

    def forecast(self, m: str, h: int) -> np.ndarray:
        return self.z[m][self.k[h], :, HOURS.index(h)]

    def spread(self, m: str, h: int, reading: str = "eb") -> Series:
        k = self.k[h]
        return spread(self.g, k, self.flat[m, h], getattr(self.g, reading)[h][k])

    def book(self, m: str, h: int, band: bool = True, fee: float = FEE) -> Book:
        key = (m, h, band, fee)
        if key not in self.books:
            k = self.k[h]
            held = held_coins(self.forecast(m, h), self.g.use[k], CONFIG["slices"][h],
                              self.g.day[k], band)
            self.books[key] = book(self.g, h, k, held, fee)
        return self.books[key]


def with_mix(tables: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """M3: the mean of the ranks of M0, M1 and M2, never fitted."""
    parts = [tables[m] for m in ("M0", "M1", "M2") if m in tables]
    if len(parts) < 3:
        return tables
    out = np.stack([np.mean([ranks(z[:, :, c], np.isfinite(z[:, :, c])) for z in parts], axis=0)
                    for c in range(len(HOURS))], axis=2)
    return tables | {"M3": out}


def refit_series(g: Grid, a: Judge, b: Judge, reading: str) -> Series:
    """Test 4: book after costs of one schedule less another, per day held, the mean over the models
    of both and over the holding times of a day or more."""
    parts = []
    for h in CONFIG["refit"]["horizons"]:
        for m in MODELS:
            if m in a.z and m in b.z:
                d = a.book(m, h).readings[reading].minus(b.book(m, h).readings[reading])
                parts.append(Series(d.k, d.x * 24 / h, d.by_class * 24 / h))
    k = parts[0].k
    for p in parts[1:]:
        k = np.intersect1d(k, p.k)
    at = [np.searchsorted(p.k, k) for p in parts]
    return Series(k, np.mean([p.x[i] for p, i in zip(parts, at, strict=True)], axis=0),
                  np.mean([p.by_class[i] for p, i in zip(parts, at, strict=True)], axis=0))


def family(g: Grid, by: dict[str, Judge], draws: int, margins: dict | None = None,
           fair: Judge | None = None) -> pd.DataFrame:
    """The 35 tests, each with a row; a test that cannot be computed has p = 1 and counts.
    ``by``: schedule -> judge. ``fair``: yearly with the seeds of the quarterly fits."""
    margins, out = CONFIG["margins"] if margins is None else margins, []
    head = by.get(CONFIG["walk"]["headline"]) or next(iter(by.values()))

    def add(name, test, model, h, make):
        row = {"name": name, "test": test, "model": model, "horizon": h}
        out.append(row | (make(margins.get(name, 0.0)) if make else {
            "p": 1.0, "estimate": np.nan, "direction": 1, "enough": False}))
    for h in HOURS:
        kind = CONFIG["unit"][h]
        for m in MODELS:
            there = m in head.z
            add(f"spread {m} {h}h", "spread", m, h, there and (
                lambda c, m=m, h=h, kind=kind: read(g, head.spread(m, h), kind, draws, 1, c) | {
                    "same_volatility": sample_of(g, head.spread(m, h, "e_vol"), kind).estimate()}))
            add(f"book {m} {h}h", "book", m, h, there and (
                lambda c, m=m, h=h, kind=kind: book_test(
                    g, head.book(m, h).readings, kind, draws, c)))
            if m != "M0":
                add(f"beats ridge {m} {h}h", "beats ridge", m, h, there and "M0" in head.z and (
                    lambda c, m=m, h=h, kind=kind: book_test(g, {
                        n: head.book(m, h).readings[n].minus(head.book("M0", h).readings[n])
                        for n in READINGS}, kind, draws, c)))
    for name in ("monthly", "quarterly"):
        base, own = by.get("yearly"), by.get(name)
        if name == "quarterly" and CONFIG["refit"]["same_seeds"] and fair is not None:
            base = fair
        there = own is not None and base is not None and own is not base
        add(f"{name} minus yearly", "refit", "all", 0, there and (
            lambda c, a=own, b=base: book_test(g, {
                n: refit_series(g, a, b, n) for n in READINGS}, CONFIG["refit"]["unit"],
                draws, c)))
    t = pd.DataFrame(out)
    t["in_set"] = stats.benjamini_hochberg(t["p"].to_numpy(float))
    t["steady"] = [steady(r) for r in t.to_dict("records")]
    return t


def models_that_pass(t: pd.DataFrame, adds: dict) -> pd.DataFrame:
    """A model passes at a holding time with tests 1 and 2 (and 3, if it is not ridge), steady, and
    an alpha beyond holding, trend, reversal and momentum. ``adds[model, hours]``: that last."""
    out, by = [], t.set_index("name")
    for h in HOURS:
        for m in MODELS:
            need = [f"spread {m} {h}h", f"book {m} {h}h"]
            need += [f"beats ridge {m} {h}h"] if m != "M0" else []
            row = {"model": m, "horizon": h, "in_set": bool(by.loc[need, "in_set"].all()),
                   "steady": bool(by.loc[need[:2], "steady"].all()),
                   "adds": bool(adds.get((m, h), False))}
            out.append(row | {"passes": row["in_set"] and row["steady"] and row["adds"]})
    return pd.DataFrame(out)
