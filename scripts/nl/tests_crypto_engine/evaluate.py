"""The 64 tests: samples, p-values, two families, words.

Units, weights by event, placebo, bootstrap and Benjamini-Hochberg are the shared base's; picks,
Brier scores and calibration are the parent's functions. Every test on prices is a test of a mean
return of picked coins. Ranks appear in descriptions only.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from crypto_base import readings as rd
from crypto_base import stats
from tests_chart_patterns import evaluate as pe
from tests_chart_patterns import targets as tg
from tests_chart_patterns.patterns import cooled
from tests_crypto_map import measure as ms

from .inputs import Cells
from .learn import HEAD, test_rows
from .settings import BASE, CONFIG, MAP, Test, engine_tests, geometry_tests, groups, rule_tests
from .study import Study

H, BACK, E, EARLY = CONFIG["horizon"], CONFIG["past_return"], CONFIG["engine"], CONFIG["early"]
CLASSES, AT = BASE["classes"]["names"], pe.AT
# the p of a test is the larger over its two readings; the first gives the estimate
READINGS = dict.fromkeys(("R1", "R2", "V", "G"), ("eb", "e2")) | dict.fromkeys(
    ("E2", "E3", "S", "F"), ("e1", "eb"))


@dataclass
class Result:
    """``samples``: one per reading that decides (``READINGS``). ``picks``: bars x coins of the
    long-only form, for books; ``other``: the second arm. ``more``: numbers beside."""

    test: Test
    samples: list = field(default_factory=list)
    vol: stats.Sample | None = None                         # against coins of the same volatility
    picks: np.ndarray | None = None
    other: np.ndarray | None = None
    hold: int = H
    more: dict = field(default_factory=dict)


def clock(s: Study) -> ms.Clock:
    if "clock" not in s.cache:
        s.cache["clock"] = ms.Clock(s.days, s.spec.level)
    return s.cache["clock"]


# ------------------------------------------------------------------------------------ the rules
def arms(s: Study, t: Test) -> tuple[np.ndarray, np.ndarray | None]:
    """Events of a rule; for R2 the events with the mark and those with its opposite."""
    if t.family == "G":
        return s.groups[t.of["group"]], None
    if t.family != "R2":
        return s.events[t.of["events"]], None
    every = np.logical_or.reduce([s.events[k] for k in tg.CONFIG["rules"]["shapes"]])
    every = every & ~s.no_btc
    mark = s.marks[t.of["mark"]]
    return every & (mark == 1), every & (mark == 0)


def event_sample(s: Study, a: np.ndarray, b: np.ndarray | None, e: np.ndarray, rows=slice(None)
                 ) -> stats.Sample:
    """The base's weights: a week or month counts with its events, at most ten in each arm."""
    keep = np.zeros(len(a), dtype=bool)
    keep[rows] = True
    t, i = np.nonzero(a & keep[:, None])
    arm = None
    if b is not None:
        t2, i2 = np.nonzero(b & keep[:, None])
        arm = np.r_[np.zeros(len(t), int), np.ones(len(t2), int)]
        t, i = np.r_[t, t2], np.r_[i, i2]
    f = s.frame
    return ms.events(clock(s), t, i, e, f.use, f.cls, arm)


def rule(s: Study, t: Test) -> Result:
    a, b = arms(s, t)
    readings = [s.frame.eb(H), s.frame.e2(H, BACK)]
    vol = None if stats.deals_wanted() else event_sample(s, a, b, s.frame.e_vol(H))
    return Result(t, [event_sample(s, a, b, e) for e in readings], vol, a, b)


# ------------------------------------------------------------------------- series of moments
def moments(s: Study, rows: np.ndarray, x: np.ndarray, mu=None, var=None) -> stats.Sample:
    out = clock(s).sample()
    out.add(clock(s).unit[rows], x, 0, mu, var)
    return out


def weights(mask: np.ndarray) -> np.ndarray:
    return mask / np.maximum(mask.sum(axis=1, keepdims=True), 1)


def paid(s: Study, w: np.ndarray, rows: np.ndarray, hold: int) -> np.ndarray:
    """Cost of a slice against the slice it takes over from, ``hold`` bars before (the parent's
    rule): the weights that change, each at 10 bp and its half-spread. NaN without picks. No slice
    takes over where the moment ``hold`` bars later has no picks: then the sale is charged here."""
    old = np.concatenate([np.zeros((min(hold, len(w)), w.shape[1])), w[:-hold]])
    side = s.frame.cost_side()[rows]
    cost = (np.abs(w - old) * side).sum(axis=1)
    m = max(len(w) - hold, 0)
    cost[:m] += np.where(w[hold:].any(axis=1), 0.0, (w[:m] * side[hold:]).sum(axis=1))
    return np.where(w.any(axis=1), cost, np.nan)


def held_sample(s: Study, rows, long_: np.ndarray, short: np.ndarray | None, pool: np.ndarray,
                hold: int, reading: str = "e1") -> tuple[stats.Sample, dict]:
    """The reading of the picks after costs, at every bar; ``short``: minus the same for other
    picks. The placebo deals the picks among the pool coins of the same class; it pays the same."""
    e, cls = s.frame.reading(reading, hold)[rows], s.frame.cls[rows]
    fine = pool & np.isfinite(e)
    v, a, x, cost = np.where(np.isfinite(e), e, 0.0), 0.0, 0.0, 0.0
    ok = np.ones(len(rows), dtype=bool)
    for sign, mask in ((1, long_), (-1, short)):
        if mask is None:
            continue
        w = weights(mask & fine)
        ok &= w.any(axis=1)
        a, x = a + sign * w, x + sign * (w * v).sum(axis=1)
        cost = cost + sign * paid(s, weights(mask), rows, hold)
    mu, var = stats.deal_moments(a, v, fine, cls)
    ok &= np.isfinite(cost)
    got = moments(s, rows[ok], (x - cost)[ok], (mu - cost)[ok], var[ok])
    if stats.deals_wanted():
        draw_deals(got, clock(s).unit[rows], np.flatnonzero(ok), a, v, fine, cls, cost)
    for g in range(3):                                     # by class: that class's picks alone
        mine = cls == g
        part = 0.0
        for sign, mask in ((1, long_), (-1, short)):
            if mask is not None:
                k = mask & fine & mine
                n = k.sum(axis=1)
                each = np.where(n > 0, (np.where(k, e - paid_each(s, rows, k, hold), 0.0)
                                        ).sum(axis=1) / np.maximum(n, 1), np.nan)
                part = part + sign * each
        got.add_class(clock(s).unit[rows[ok]], np.asarray(part)[ok], 0, g)
    return got, {"cost_a_slice": float(np.nanmean(np.where(ok, cost, np.nan))) if ok.any()
                 else np.nan, "before_costs": float(np.mean(x[ok])) if ok.any() else np.nan,
                 "moments": int(ok.sum()), "picks_a_moment": float(long_[ok].sum(axis=1).mean())
                 if ok.any() else 0.0}


def draw_deals(got: stats.Sample, unit, moments_, a, v, pool, cls, cost) -> None:
    """The base's drawn deals for picks that pay: the dealt picks pay what the real ones do, the
    same in every deal."""
    t = moments_
    if not len(t):
        return
    stats.deal_groups(got, stats.Dealer([BASE["seed"], 1]), 0, unit[t], a[t], v[t], pool[t], cls[t])
    n = got.n[unit[t], 0]
    got.drawn[0] -= (cost[t] * np.minimum(n, BASE["stats"]["events_a_unit"]) / n).sum()


def paid_each(s: Study, rows, mask, hold: int) -> np.ndarray:
    """By class the full round trip is charged: the slice before is not followed there."""
    return s.frame.round_trip(hold)[rows]


# ------------------------------------------------------------------------------- the engine
def column(z: Cells, name: str) -> np.ndarray:
    return z.column(AT[name])


def picks(z: np.ndarray, rows: np.ndarray, use: np.ndarray, share: float, sign: int = 1
          ) -> np.ndarray:
    """The best ``share`` of the coins with a forecast, at moments with at least ten of them."""
    return pe.top_mask(z, rows, use, share, sign)


def some_member(z: Cells, names: list) -> np.ndarray:
    """P(at least one of the patterns completes), as if independent (the parent's rule)."""
    keep = np.ones(z.shape[:2], dtype=np.float32)
    for n in names:
        keep *= 1 - column(z, n)
    return 1 - keep


def members(group: str, rare: list, buy: bool = True) -> list[str]:
    out = [f"{k}_{HEAD}" for k in groups()[group] if not (buy and k == "in_range")]
    return [n for n in out if n not in rare]


def early_picks(s: Study, z: Cells, group: str, rare: list, rows) -> np.ndarray:
    """The best fifth by P(a pattern of the group completes in 10 bars) x P(exit upward)."""
    names = members(group, rare)
    if not names:
        return np.zeros(s.use.shape, dtype=bool)
    return picks(some_member(z, names) * column(z, "exit_up"), rows, s.world.use, EARLY["share"])


def waiting_signals(s: Study, group: str, rare: list) -> np.ndarray:
    """Completed signals of the patterns the early side can trade: those that can be learned."""
    own = [n.rsplit("_", 1)[0] for n in members(group, rare)]
    if not own:
        return np.zeros(s.use.shape, dtype=bool)
    return cooled(np.logical_or.reduce([s.hits[k] for k in own]) & s.use) & s.world.use


class Pairs:
    """Takes the drawn deals of two arms (``stats.deal_picks``) as differences within the unit."""

    def __init__(self, two: stats.Sample, n: np.ndarray):
        weight = np.minimum(n, BASE["stats"]["events_a_unit"])[:, None]
        self.share = weight / np.maximum(two.n, 1) * np.array([1.0, -1.0])
        self.total = np.zeros(stats.deals_wanted())

    def deal(self, arm: int, unit: int, values: np.ndarray) -> None:
        self.total += self.share[unit, arm] * values


def paired(s: Study, a: np.ndarray, b: np.ndarray, e: np.ndarray, rows) -> stats.Sample:
    """Arm a minus arm b inside each unit (week or month) that has both; a unit counts with the
    events of its smaller arm, at most ten. Placebo as for events: in both arms every pick goes to a
    random pool coin of its class at its moment."""
    with no_deals():
        two = event_sample(s, a, b, e, rows)
    out, n = clock(s).sample(), np.where((two.n > 0).all(axis=1), two.n.min(axis=1), 0.0)

    def minus(x, count, sign=-1):
        y = np.divide(x, count, out=np.zeros_like(x), where=count > 0)
        return y[:, 0] + sign * y[:, 1]
    out.n[:, 0], out.s[:, 0], out.mu[:, 0] = n, n * minus(two.s, two.n), n * minus(two.mu, two.n)
    out.var[:, 0] = n**2 * minus(two.var, two.n**2, 1)
    for g in range(3):
        c = two.n_class[:, :, g]
        k = np.where((c > 0).all(axis=1), c.min(axis=1), 0.0)
        out.n_class[:, 0, g], out.by_class[:, 0, g] = k, k * minus(two.by_class[:, :, g], c)
    if stats.deals_wanted() and n.any():
        got, inside = Pairs(two, n), np.zeros(len(a), dtype=bool)
        inside[rows] = n[clock(s).unit[rows]] > 0
        for arm, x in enumerate((a, b)):
            t, i = np.nonzero(x & inside[:, None] & np.isfinite(e))
            stats.deal_picks(got, stats.Dealer([BASE["seed"], 2, arm]), arm, clock(s).unit[t], e,
                             s.frame.use, s.frame.cls, t, i)
        out.drawn = np.stack([got.total, np.zeros_like(got.total)])
    return out


@contextmanager
def no_deals():
    """Samples without drawn deals inside ``stats.dealing`` (which does not nest)."""
    runs, stats._RUNS[0] = stats._RUNS[0], 0
    try:
        yield
    finally:
        stats._RUNS[0] = runs


def after_round_trip(s: Study, reading: str) -> np.ndarray:
    """The reading over the 10 bars from the own fill, less a full round trip."""
    return s.frame.reading(reading, EARLY["hold"]) - s.frame.round_trip(EARLY["hold"])


def early_result(s: Study, test: Test, z: Cells, rare: list, rows) -> Result:
    """Early purchases against waiting for the completed signal of the same patterns. Described:
    against the signals of every pattern of the group, paired and as two plain means."""
    g = test.of["group"]
    a, b, e1 = early_picks(s, z, g, rare, rows), waiting_signals(s, g, rare), after_round_trip(
        s, "e1")
    x = [paired(s, a, b, after_round_trip(s, k), rows) for k in READINGS["F"]]
    some = x[0].n[clock(s).unit[rows], 0] > 0
    known = np.isfinite(e1[rows]) & some[:, None]
    more = {"members": members(g, rare), "events": int((a[rows] & known).sum()),
            "events_other": int((b[rows] & known).sum())}
    if stats.deals_wanted():
        return Result(test, x, None, a, b, EARLY["hold"], more)
    every = s.groups[g] & s.world.use
    more |= {"against_every_pattern": paired(s, a, every, e1, rows).estimate(),
             "against_every_pattern_unpaired": event_sample(s, a, every, e1, rows).estimate()}
    return Result(test, x, paired(s, a, b, after_round_trip(s, "e_vol"), rows), a, b,
                  EARLY["hold"], more)


def engine_results(s: Study, got: dict, rare: list, only: set | None = None
                   ) -> dict[str, Result]:
    """``got``: "engine" and "minus" (:class:`learn.Forecast`), "E0", "E0_minus" (cells).
    ``only``: these price tests and no geometry."""
    size, rows = s.spec.name, test_rows(s.days)
    inside = s.world.use & (s.range.length > 0)
    tests = {t.name: t for t in (*engine_tests(size), *geometry_tests(size))}
    out: dict = {}
    if not len(rows):
        return out
    z, two, minus = got["engine"].z, got["engine"].first, got["minus"].z
    top, top2, top_minus = (picks(column(x, "exit_up"), rows, inside, E["share"])
                            for x in (z, two, minus))
    every = inside & np.isfinite(column(z, "exit_up")) & (
        inside.sum(axis=1) >= E["least_in_range"])[:, None]
    use = s.frame.use[rows]
    for name, a, b, pool in ((f"E2_{size}", top, None, use),
                             (f"E3_{size}", top, every, inside[rows]),
                             (f"S_{size}", top2, top_minus, inside[rows])):
        if only is not None and name not in only:
            continue
        both = a[rows], None if b is None else b[rows]
        (x, more), (x2, _) = (held_sample(s, rows, *both, pool, E["hold"], k)
                              for k in READINGS[name[: -len(size) - 1]])
        vol = None if stats.deals_wanted() else held_sample(s, rows, *both, pool, E["hold"],
                                                            "e_vol")[0]
        out[name] = Result(tests[name], [x, x2], vol, a, b, E["hold"], more)
    for g in EARLY["groups"]:
        name = f"F_{size}_{g}"
        if only is not None and name not in only:
            continue
        out[name] = early_result(s, tests[name], z, rare, rows)
    if only is not None:
        return out
    return out | geometry(s, got, rare, rows, inside, tests)


# ------------------------------------------------------------------------------- the geometry
def brier(p: np.ndarray, y: np.ndarray, rows: np.ndarray, use: np.ndarray) -> np.ndarray:
    """Mean squared error of a probability at each bar with ten answers (``pe.brier_rows`` without
    its loop)."""
    p, y = p[rows], y[rows]
    ok = use[rows] & np.isfinite(p) & np.isfinite(y)
    n = ok.sum(axis=1)
    err = np.where(ok, (np.where(ok, p, 0) - np.where(ok, y, 0)) ** 2, 0.0).sum(axis=1)
    return np.where(n >= 10, err / np.maximum(n, 1), np.nan)


def answer(s: Study, name: str) -> np.ndarray:
    return s.world.y.column(tg.COLUMNS.index(name))


def exit_up(s: Study) -> np.ndarray:
    kind = answer(s, "exit")
    return np.where(np.isfinite(kind), kind == tg.UP, np.nan)


def geometry(s: Study, got: dict, rare: list, rows, inside, tests: dict) -> dict[str, Result]:
    """What a chart's shape already tells. No pass, route or falsifier about prices rests on it."""
    size, out, y = s.spec.name, {}, exit_up(s)
    err = {k: brier(column(z, "exit_up"), y, rows, inside)
           for k, z in (("engine", got["engine"].z), ("E0", got["E0"]), ("minus", got["E0_minus"]))}
    for name, a, b in ((f"X_{size}_engine_over_E0", "E0", "engine"),
                       (f"X_{size}_balance_in_E0", "minus", "E0")):
        out[name] = Result(tests[name], [moments(s, rows, err[a] - err[b])], more={
            f"brier_{k}": float(np.nanmean(v)) for k, v in err.items()})
    for g in groups():
        gains = []
        for n in members(g, rare, buy=False):
            q, p, p0 = answer(s, n), column(got["engine"].z, n), column(got["E0"], n)
            rate = np.nanmean(q[rows]) if np.isfinite(q[rows]).any() else 0
            if 0 < rate < 1 and np.isfinite(p0[rows]).any():
                gains.append((brier(p0, q, rows, s.world.use) - brier(p, q, rows, s.world.use))
                             / (rate * (1 - rate)))
        name = f"X_{size}_forming_{g}"
        if gains:
            out[name] = Result(tests[name], [moments(s, rows, np.mean(gains, axis=0))],
                               more={"patterns": len(gains)})
    return out


# ------------------------------------------------------------------------------- the tables
def decided(r: Result, s: Study, draws: int, seed: int) -> dict:
    """p and direction; ``deal`` and ``boot``: the two parts of the p of each direction, the larger
    over the readings. Drawn deals, where there are any, stand in the place of the normal tail (the
    map's rule)."""
    both = [stats.both_ways(x, s.spec.unit, s.spec.block, draws, seed, drawn_alone=True)
            for x in r.samples]
    p, way = stats.combine([{k: max(d[k], b[k]) for k in (1, -1)} for d, b in both], r.test.sided)
    return {"p": p, "direction": way, **{f"{word}_{n}": max(x[i][k] for x in both)
                                         for i, word in enumerate(("deal", "boot"))
                                         for n, k in (("up", 1), ("down", -1))}}


def row(r: Result, s: Study, draws: int, seed: int) -> dict:
    x, got = r.samples[0], decided(r, s, draws, seed)
    boot = x.bootstrap(draws, s.spec.block, seed)
    sd = max(float(boot.std()) if len(boot) else np.nan, x.placebo()[1])
    out = {"test": r.test.name, "family": r.test.family, "size": r.test.size,
           "control": r.test.control, "sided": r.test.sided, **got, "estimate": x.estimate(),
           "error": sd, "events": int(x.n[:, 0].sum()), "events_other": int(x.n[:, 1].sum()),
           "units": int((x.n[:, 0] > 0).sum()), "enough": x.enough(s.spec.unit),
           "found_with_80": stats.least_effect(sd) if np.isfinite(sd) else np.nan,
           "plain_mean": x.estimate(plain=True),
           "without_best_year": x.without_best_year(got["direction"]),
           "from_best_month": x.from_best_month(),
           "same_volatility": np.nan if r.vol is None else r.vol.estimate(),
           **{n: x.of_class(g) for g, n in enumerate(CLASSES)},
           **{f"year_{y}": v for y, v in x.years().items()}}
    if len(r.samples) > 1:
        out |= {f"mean_{k}": y.estimate() for k, y in zip(READINGS[r.test.family], r.samples,
                                                         strict=True)}
    return out | {k: v for k, v in r.more.items() if np.isscalar(v)}


def table(results: dict[str, Result], studies: dict[str, Study], tests: list[Test], draws: int,
          seed: int = 1) -> pd.DataFrame:
    """One row for every test of the plan; one without data has p = 1 and still counts."""
    out = []
    for t in tests:
        if t.name in results:
            out.append(row(results[t.name], studies[t.size], draws, seed))
        else:
            out.append({"test": t.name, "family": t.family, "size": t.size, "control": t.control,
                        "p": 1.0, "direction": 0, "enough": False})
    return steady(form_sets(pd.DataFrame(out)))


def form_sets(f: pd.DataFrame) -> pd.DataFrame:
    """The false-discovery sets: 52 tests on prices, 12 on geometry."""
    f["in_set"] = False
    for _, g in f.groupby("control"):
        f.loc[g.index, "in_set"] = stats.benjamini_hochberg(g["p"].to_numpy(float))
    return f


def to_confirm(f: pd.DataFrame) -> set:
    """The price tests whose deals are drawn before the set is formed, by the map's rule: the
    computed p of a direction lies below 0.2. Left out is a direction whose bootstrap alone gives a
    p above 0.10 (doubled where the test is read both ways): whatever the deals say, it cannot
    enter the set nor help another test in."""
    if "deal_up" not in f:
        return set()
    near = np.zeros(len(f), dtype=bool)
    for way, asked in (("up", True), ("down", f["sided"] == 0)):
        boot = f[f"boot_{way}"] * np.where(f["sided"] == 0, 2, 1)
        near |= ((f[f"deal_{way}"] < MAP["confirm_below"]) & asked
                 & (boot <= BASE["stats"]["false_discovery"])).to_numpy()
    return set(f.loc[near & (f["control"] == "price"), "test"])


def confirm(f: pd.DataFrame, studies: dict[str, Study], got: dict, rare: dict, draws: int,
            seed: int = 1) -> pd.DataFrame:
    """Those tests are computed again with 20,000 deals really drawn. The drawn p takes the place of
    the computed one in both directions, with all that hangs on the direction; then the sets are
    formed. ``got``: by bar size, empty for the rules alone."""
    near, again = to_confirm(f), {}
    with stats.dealing(BASE["stats"]["confirm_deals"]):
        for size, s in studies.items():
            again |= {t.name: rule(s, t) for t in rule_tests(size) if t.name in near}
            if size in got:
                again |= engine_results(s, got[size], rare[size], near)
    f = f.assign(p_first=f["p"], p_deals=np.nan)
    for i in f.index[f["test"].isin(again)]:
        r = again[f.at[i, "test"]]
        new = row(r, studies[r.test.size], draws, seed)
        for k, v in new.items():
            if k in f and k != "same_volatility":           # that one was not computed again
                f.at[i, k] = v
        f.at[i, "p_deals"] = new["p"]
    return steady(form_sets(f))


def steady(f: pd.DataFrame) -> pd.DataFrame:
    """Points 2 and 3 of the map's standard: the sign stands without the best year, by the plain
    mean over units, in two of the three size classes and against coins of the same volatility."""
    if "estimate" not in f:
        return f.assign(steady=False)
    sign = np.sign(f["estimate"])

    def same(k):
        return (np.sign(f[k]) == sign) if k in f else np.zeros(len(f), dtype=bool)
    two = sum(same(n).astype(int) for n in CLASSES) >= 2
    keeps = same("same_volatility") | (f["control"] != "price")
    return f.assign(steady=same("without_best_year") & same("plain_mean") & two & keeps)


def all_rules(studies: dict[str, Study]) -> dict[str, Result]:
    return {t.name: rule(s, t) for s in studies.values() for t in rule_tests(s.spec.name)}


# ------------------------------------------------------------------------------- what stands by
def beside(r: Result, s: Study, extra: dict | None = None) -> dict:
    """One set of picks read every other way; no p-values. ``extra``: more tables of f, by name
    (perpetual, one hour later). All means use the weights of the test."""
    f, h = s.frame, r.hold
    rows = slice(None) if r.test.family in ("R1", "R2", "V", "G") else test_rows(s.days)

    def mean(e):
        if r.test.family == "F":
            return paired(s, r.picks, r.other, e, rows).estimate()
        return event_sample(s, r.picks, r.other, e, rows).estimate()
    out = {"test": r.test.name, "f": mean(f.f(h)), "e1": mean(f.e1(h)), "eb": mean(f.eb(h)),
           "e2": mean(f.e2(h, BACK)),
           "e1_after_round_trip": mean(f.e1(h) - (0 if r.other is not None and r.test.family == "R2"
                                                  else f.round_trip(h)))}
    if s.market.btc >= 0:
        out["net_of_bitcoin"] = mean(f.net_of_bitcoin(h, s.market.btc))
    for k in CONFIG["beside_horizons"]:
        out[f"eb_{k}_bars"] = mean(f.eb(k))
    for k, table_ in (extra or {}).items():
        if table_ is not None:
            t = np.where(f.use, table_, np.nan)
            out[f"f_{k}"] = mean(t)
            out[f"eb_{k}"] = mean(rd.eb(t, f.use, f.beta))
    a = r.picks & f.use
    a[: 0 if isinstance(rows, slice) else rows[0]] = False
    e = f.eb(h)
    return out | {f"tail_{k}": v for k, v in stats.tails(
        e[a], None if r.other is None else e[r.other & f.use]).items()}


def describe_exit(s: Study, z: Cells, z0: Cells) -> dict:
    """Which way ranges broke, by tenths of the forecast; the parent's calibration."""
    rows, y = test_rows(s.days), exit_up(s)
    inside = s.world.use & (s.range.length > 0)
    out = {"coins_in_a_range": float(inside[rows].sum(axis=1).mean())}
    for name, x in (("engine", z), ("E0", z0)):
        p = column(x, "exit_up")
        ok = np.zeros(y.shape, dtype=bool)
        ok[rows] = inside[rows]
        ok &= np.isfinite(p) & np.isfinite(y)
        out[name] = pe.calibration(p[ok], y[ok], 10) if ok.any() else []
    return out


def describe_forming(s: Study, z: Cells, z0: Cells, rare: list) -> list[dict]:
    rows, out = test_rows(s.days), []
    ok = np.zeros(s.use.shape, dtype=bool)
    ok[rows] = s.world.use[rows]
    for k in (*groups()["continuation"], *groups()["reversal"], *groups()["range"],
              *groups()["bearish"]):
        n = f"{k}_{HEAD}"
        q, p, p0 = answer(s, n), column(z, n), column(z0, n)
        m = ok & np.isfinite(q) & np.isfinite(p) & np.isfinite(p0)
        if n in rare or not m.any() or not q[m].any():
            out.append({"pattern": k, "verdict": "not learnable"})
            continue
        out.append({"pattern": k, "usual_frequency": float(q[m].mean()),
                    "average_precision": pe.average_precision(p[m], q[m]),
                    "average_precision_E0": pe.average_precision(p0[m], q[m])})
    return out
