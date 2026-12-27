"""Estimates, p-values, family control: what held up this week, for units of any length.

A cell gives readings at moments. They are averaged inside a unit (day, week, month); a unit counts
with its number of events, at most ten. Two arms: the estimate is arm A, or arm A minus arm B.
Every p-value is the larger of a placebo and a bootstrap over blocks of units.

The placebo deals a cell's picks again among the coins of the same class at the same moment. The
mean and the variance over ALL such deals are known in closed form (sampling without replacement;
for whole coin-days Hoeffding's permutation variance), moments are independent, so the tail is
taken as normal. Tails are heavy: inside ``dealing(20000)`` the deals are really drawn. Then the
larger p counts, or, with ``drawn_alone`` (the map), the drawn deals alone.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy.stats import norm

from .settings import CONFIG

S = CONFIG["stats"]


# ------------------------------------------------------------------------------------ units
def units(times: pd.DatetimeIndex, kind: str) -> tuple[np.ndarray, int]:
    """Number of the calendar day, week (from Monday) or month of each signal, from 0 on."""
    t = pd.DatetimeIndex(times)
    day = (t.normalize() - pd.Timestamp("1970-01-05")).days.to_numpy()
    n = {"day": day, "week": day // 7, "month": (t.year * 12 + t.month).to_numpy()}[kind]
    first = int(n.min()) if len(n) else 0
    return n - first, (int(n.max()) - first + 1 if len(n) else 0)


@dataclass
class Sample:
    """Sums of one reading by unit and arm, with the placebo's mean and variance of each sum."""

    size: int
    year: np.ndarray                                      # calendar year of each unit
    s: np.ndarray = field(default=None)
    n: np.ndarray = field(default=None)
    mu: np.ndarray = field(default=None)
    var: np.ndarray = field(default=None)
    by_class: np.ndarray = field(default=None)            # unit x arm x class: sums
    n_class: np.ndarray = field(default=None)
    drawn: np.ndarray | None = None                       # arm x deal: sums, or deals (1-D)
    given: tuple | None = None                            # placebo mean and deviation, from outside
    pooled: bool = False                                  # every event counts once, no cap
    month: np.ndarray | None = None                       # month in which each unit begins

    def __post_init__(self):
        shape = (self.size, 2)
        for k in ("s", "n", "mu", "var"):
            setattr(self, k, np.zeros(shape))
        self.by_class, self.n_class = np.zeros((*shape, 3)), np.zeros((*shape, 3))

    def add(self, unit, value, arm: int = 0, mu=None, var=None, cls=None) -> None:
        unit, value = np.asarray(unit), np.asarray(value, dtype=float)
        ok = np.isfinite(value)
        u = unit[ok]

        def total(x):
            return np.bincount(u, weights=x, minlength=self.size)
        self.s[:, arm] += total(value[ok])
        self.n[:, arm] += np.bincount(u, minlength=self.size)
        if mu is not None:
            self.mu[:, arm] += total(np.asarray(mu, dtype=float)[ok])
            self.var[:, arm] += total(np.asarray(var, dtype=float)[ok])
        if cls is not None:
            for g in range(3):
                self.add_class(u, np.where(np.asarray(cls)[ok] == g, value[ok], np.nan), arm, g)

    def add_class(self, unit, value, arm: int, g: int) -> None:
        ok = np.isfinite(value)
        u = np.asarray(unit)[ok]
        self.by_class[:, arm, g] += np.bincount(u, weights=value[ok], minlength=self.size)
        self.n_class[:, arm, g] += np.bincount(u, minlength=self.size)

    # ---------------------------------------------------------------------- estimates
    @property
    def arms(self) -> int:
        return 2 if self.n[:, 1].any() else 1

    def weights(self) -> np.ndarray:
        return self.n if self.pooled else np.minimum(self.n, S["events_a_unit"])

    def estimate(self, keep: np.ndarray | None = None, plain: bool = False) -> float:
        return _estimate(self.s, self.n, self.arms, keep, plain, self.pooled)

    def of_class(self, g: int) -> float:
        return _estimate(self.by_class[:, :, g], self.n_class[:, :, g], self.arms,
                         pooled=self.pooled)

    def series(self) -> np.ndarray:
        """Unit by unit: arm A (minus arm B where both have events); NaN without events."""
        with np.errstate(invalid="ignore", divide="ignore"):
            x = self.s / self.n
        return x[:, 0] if self.arms == 1 else x[:, 0] - x[:, 1]

    def enough(self, kind: str) -> bool:
        """The plan's floor: events and units with events, in every arm."""
        n = self.n[:, : self.arms]
        return bool((n.sum(axis=0) >= S["least_events"]).all()
                    and ((n > 0).sum(axis=0) >= S["least_units"][kind]).all())

    def years(self) -> dict[int, float]:
        got = {int(y): self.estimate(self.year == y) for y in np.unique(self.year)}
        return {y: v for y, v in got.items() if np.isfinite(v)}

    def without_best_year(self, sign: float) -> float:
        """The estimate without the calendar year that adds most to it."""
        got = {y: self.estimate(self.year != y) for y in np.unique(self.year)
               if (self.n[self.year == y] > 0).any()}
        got = {y: v for y, v in got.items() if np.isfinite(v)}
        return min(got.values(), key=lambda v: sign * v) if len(got) > 1 else np.nan

    def halves(self) -> tuple[float, float]:
        some = np.flatnonzero((self.n > 0).any(axis=1))
        if len(some) < 2:
            return np.nan, np.nan
        cut = some[len(some) // 2]
        early = np.arange(self.size) < cut
        return self.estimate(early), self.estimate(~early)

    def from_best_month(self) -> float:
        """Share of the estimate that the best calendar month supplies; NaN for one that is 0."""
        if self.month is None or not (self.n > 0).any():
            return np.nan
        w = self.weights()
        x = np.divide(self.s, self.n, out=np.zeros_like(self.s), where=self.n > 0)
        adds = x * w / np.maximum(w.sum(axis=0), 1e-30)
        adds = adds[:, 0] - (adds[:, 1] if self.arms == 2 else 0.0)
        total = adds.sum()
        by = np.bincount(self.month - self.month.min(), weights=adds * np.sign(total))
        return float(by.max() / abs(total)) if total else np.nan

    # ------------------------------------------------------------------- distributions
    def placebo(self) -> tuple[float, float]:
        """Mean and deviation of the estimate over all deals."""
        if self.given is not None:
            return self.given
        w = self.weights()
        with np.errstate(invalid="ignore", divide="ignore"):
            share = np.where(self.n > 0, w / np.maximum(w.sum(axis=0), 1) / np.maximum(self.n, 1),
                             0.0)
        side = np.array([1.0, -1.0 if self.arms == 2 else 0.0])
        return float((share * self.mu * side).sum()), float(np.sqrt(
            (share**2 * self.var * side**2).sum()))

    def bootstrap(self, draws: int, block: int, seed: int) -> np.ndarray:
        """Estimates on units drawn in blocks (circular, so that every unit is equally likely)."""
        starts = _starts(self.size, block, draws, seed)
        w = self.weights()
        x = np.divide(self.s, self.n, out=np.zeros_like(self.s), where=self.n > 0) * w

        def drawn(v):
            c = np.concatenate([[0.0], np.cumsum(np.r_[v, v[:block]])])
            return (c[starts + block] - c[starts]).sum(axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            out = drawn(x[:, 0]) / drawn(w[:, 0])
            if self.arms == 2:
                out = out - drawn(x[:, 1]) / drawn(w[:, 1])
        return out[np.isfinite(out)]

    def deal(self, arm: int, unit: int, values: np.ndarray) -> None:
        """Add what one block of picks makes in every deal; its unit must be complete in ``n``."""
        if self.drawn is None:
            self.drawn = np.zeros((2, len(values)))
        n = self.n[unit, arm]
        self.drawn[arm] += values * (n if self.pooled else min(n, S["events_a_unit"])) / n

    def dealt(self) -> np.ndarray | None:
        """The estimate in every drawn deal."""
        if self.drawn is None or self.drawn.ndim == 1:
            return self.drawn
        w = np.maximum(self.weights().sum(axis=0), 1e-30)
        out = self.drawn[0] / w[0]
        return out - self.drawn[1] / w[1] if self.arms == 2 else out


def _estimate(s, n, arms: int, keep=None, plain: bool = False, pooled: bool = False) -> float:
    if keep is not None:
        s, n = s[keep], n[keep]
    out = []
    for a in range(arms):
        k = n[:, a] > 0
        if not k.any():
            return np.nan
        x = s[k, a] / n[k, a]
        w = np.ones(len(x)) if plain else n[k, a] if pooled else np.minimum(
            n[k, a], S["events_a_unit"])
        out.append(float((x * w).sum() / w.sum()))
    return out[0] if arms == 1 else out[0] - out[1]


@lru_cache(maxsize=32)
def _starts(size: int, block: int, draws: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng([seed, size, block])
    return rng.integers(0, size, size=(draws, max(1, int(np.ceil(size / block)))))


# ---------------------------------------------------------------------------- dealing again
def deal_moments(a: np.ndarray, e: np.ndarray, pool: np.ndarray, cls: np.ndarray,
                 groups=(0, 1, 2)) -> tuple[np.ndarray, np.ndarray]:
    """Mean and variance, per row, of sum(a e) when the weights ``a`` are dealt at random among the
    pool coins of the same class."""
    mu, var = np.zeros(len(a)), np.zeros(len(a))
    v = np.where(pool, e, 0.0).astype(float)
    for g in groups:
        k = pool & (cls == g)
        n = k.sum(axis=1)
        sa, ta = (a * k).sum(axis=1), (a * a * k).sum(axis=1)
        se, te = (v * k).sum(axis=1), (v * v * k).sum(axis=1)
        some = n > 1
        m = np.maximum(n, 1)
        mu += np.where(n > 0, sa * se / m, 0.0)
        var += np.where(some, np.maximum(ta - sa * sa / m, 0) * np.maximum(te - se * se / m, 0)
                        / np.maximum(n - 1, 1), 0.0)
    return mu, var


def deal_days(a: np.ndarray, e: np.ndarray, cls: np.ndarray) -> tuple[float, float]:
    """The same for one day of moments when a coin's whole day of weights goes to another coin of
    its class: mean and variance of the sum over the day."""
    c = a.T @ e
    mu = var = 0.0
    for g in range(3):
        k = np.flatnonzero(cls == g)
        if not len(k):
            continue
        d = c[np.ix_(k, k)]
        mu += d.sum() / len(k)
        if len(k) > 1:
            d = d - d.mean(axis=0) - d.mean(axis=1)[:, None] + d.mean()
            var += float((d * d).sum()) / (len(k) - 1)
    return float(mu), var


def pick_moments(e: np.ndarray, pool: np.ndarray, cls: np.ndarray, rows, cols
                 ) -> tuple[np.ndarray, np.ndarray]:
    """Mean and variance of the reading of a random pool coin of the same class and moment, for
    every event (row, coin)."""
    mu, var = np.full(len(rows), np.nan), np.full(len(rows), np.nan)
    mine = cls[rows, cols]
    for g in np.unique(mine):
        at = np.flatnonzero(mine == g)
        r, back = np.unique(rows[at], return_inverse=True)
        k = pool[r] & (cls[r] == g) & np.isfinite(e[r])
        v, n = np.where(k, e[r], 0.0).astype(float), np.maximum(k.sum(axis=1), 1)
        m = v.sum(axis=1) / n
        mu[at], var[at] = m[back], ((v * v).sum(axis=1) / n - m * m)[back]
    return mu, np.maximum(var, 0.0)


# ------------------------------------------------------------------------ deals really drawn
_RUNS: list = [0]


@contextmanager
def dealing(runs: int):
    """Inside it every sample also draws ``runs`` deals (slow: for confirming single cells)."""
    _RUNS[0] = runs
    try:
        yield
    finally:
        _RUNS[0] = 0


def deals_wanted() -> int:
    return _RUNS[0]


class Dealer:
    """Draws deals block by block. One table of random permutations serves all blocks of a size:
    each block enters it at a random row and with its coins in random order, so that a deal uses an
    independent, uniform permutation in every block."""

    def __init__(self, seed):
        self.rng, self.runs, self.tables = np.random.default_rng(seed), deals_wanted(), {}

    def table(self, k: int) -> np.ndarray:
        if k not in self.tables:
            self.tables[k] = np.argsort(self.rng.random((self.runs, k), dtype=np.float32),
                                        axis=1).astype(np.int16)
        return self.tables[k]

    def _turned(self, x: np.ndarray) -> np.ndarray:
        at = int(self.rng.integers(self.runs))
        return np.concatenate([x[at:], x[:at]])

    def weights(self, a: np.ndarray, e: np.ndarray) -> np.ndarray:
        """sum(a e) with the weights ``a`` dealt at random among the values ``e``."""
        a = a[np.argsort(a == 0, kind="stable")]
        m = int((a != 0).sum())
        if not m:
            return np.zeros(self.runs)
        e = e[self.rng.permutation(len(e))]
        return self._turned(e[self.table(len(e))[:, :m]] @ a[:m])

    def trace(self, c: np.ndarray) -> np.ndarray:
        """sum_i c[i, pi(i)] for random permutations: whole days that change hands."""
        k = len(c)
        return self._turned(c[np.arange(k), self.table(k)].sum(axis=1))

    def pick(self, e: np.ndarray) -> np.ndarray:
        """One value of ``e`` at random."""
        return e[self.rng.integers(0, len(e), self.runs)]


def deal_groups(s: Sample, dealer: Dealer, arm: int, unit: np.ndarray, a: np.ndarray, e: np.ndarray,
                pool: np.ndarray, cls: np.ndarray) -> None:
    """Groups of a moment: every row and class is one block. Where a row gives one weight to its top
    group and one to its bottom group, blocks with the same number of coins are drawn together."""
    top, low = a.max(axis=1, initial=0), a.min(axis=1, initial=0)
    even = ((a == 0) | (a == top[:, None]) | (a == low[:, None])).all()
    if not even:
        return _deal_rows(s, dealer, arm, unit, a, e, pool, cls)
    if s.drawn is None:
        s.drawn = np.zeros((2, dealer.runs))
    n = s.n[unit, arm]
    share = (np.ones(len(n)) if s.pooled else np.minimum(n, S["events_a_unit"]) / n)
    for g in np.unique(cls[pool]):
        k = pool & (cls == g)
        order = np.argsort(np.where(k, dealer.rng.random(k.shape), 2.0), axis=1)   # coins shuffled
        x = np.take_along_axis(np.where(k, e, 0.0), order, axis=1)
        size, up, down = k.sum(axis=1), (k & (a > 0)).sum(axis=1), (k & (a < 0)).sum(axis=1)
        for m in np.unique(size[up + down > 0]):
            rows = np.flatnonzero((size == m) & (up + down > 0))
            _deal_blocks(s.drawn[arm], dealer, x[rows, :m], up[rows], down[rows],
                         (top * share)[rows], (low * share)[rows])


def _deal_blocks(total: np.ndarray, dealer: Dealer, x: np.ndarray, up: np.ndarray, down: np.ndarray,
                 top: np.ndarray, low: np.ndarray, at_once: int = 256) -> None:
    """Blocks of one size (blocks x coins in random order): in a deal the first ``up`` places of the
    permutation make the top group, the last ``down`` the bottom one."""
    table, m = dealer.table(x.shape[1]), x.shape[1]
    deal = np.arange(dealer.runs)

    def taken(counts, last):
        """Number of coins in the group -> place x deal, 1 where the coin at that place is in it."""
        out, now = {}, np.zeros((m, dealer.runs), dtype=np.float32)
        for c in range(1, int(counts.max(initial=0)) + 1):
            now[table[:, m - c if last else c - 1], deal] = 1.0
            if (counts == c).any():
                out[c] = now.copy()
        return out
    groups = [(up, top, taken(up, False)), (down, low, taken(down, True))]
    turn = dealer.rng.integers(dealer.runs, size=len(x))
    for a in range(0, len(x), at_once):
        s = slice(a, a + at_once)
        made = np.zeros((len(x[s]), dealer.runs), dtype=np.float32)
        for counts, weight, places in groups:
            for c, who in places.items():
                at = np.flatnonzero(counts[s] == c)
                if len(at):
                    made[at] += (x[s][at] * weight[s][at, None]).astype(np.float32) @ who
        for row, t in zip(made, turn[s], strict=True):
            total[: dealer.runs - t] += row[t:]
            total[dealer.runs - t:] += row[:t]


def _deal_rows(s, dealer, arm, unit, a, e, pool, cls) -> None:
    """The same for any weights: row by row, class by class."""
    for t in range(len(a)):
        total = np.zeros(dealer.runs)
        for g in np.unique(cls[t, pool[t]]):
            k = np.flatnonzero(pool[t] & (cls[t] == g))
            total += dealer.weights(a[t, k], e[t, k])
        s.deal(arm, unit[t], total)


def deal_picks(s: Sample, dealer: Dealer, arm: int, unit: np.ndarray, e: np.ndarray,
               pool: np.ndarray, cls: np.ndarray, rows: np.ndarray, cols: np.ndarray,
               less: np.ndarray | None = None) -> None:
    """Events: each goes to a random pool coin of its class at its moment."""
    for i, (r, c) in enumerate(zip(rows, cols, strict=True)):
        x = e[r, pool[r] & (cls[r] == cls[r, c]) & np.isfinite(e[r])]
        if len(x) and (less is None or np.isfinite(less[i])):
            s.deal(arm, unit[i], dealer.pick(x) - (0.0 if less is None else less[i]))


# --------------------------------------------------------------------------------- p-values
def sides(sample: Sample, kind: str, block: int, draws: int, seed: int,
          drawn_alone: bool = False) -> dict[int, float]:
    """One-sided p for "above zero" (+1) and "below zero" (-1): the larger of the two ways."""
    deal, boot = both_ways(sample, kind, block, draws, seed, drawn_alone)
    return {s: max(deal[s], boot[s]) for s in (1, -1)}


def both_ways(sample: Sample, kind: str, block: int, draws: int, seed: int,
              drawn_alone: bool = False) -> tuple[dict[int, float], dict[int, float]]:
    """(placebo, bootstrap), each with its one-sided p for +1 and -1. Where deals were really drawn
    the larger of them and the normal tail counts; ``drawn_alone``: they stand in its place."""
    none = {1: 1.0, -1: 1.0}
    if not sample.enough(kind):
        return none, none
    est = sample.estimate()
    boot = sample.bootstrap(draws, block, seed)
    if not len(boot):
        return none, none
    mu, sd = sample.placebo()
    known = sample.given is not None or sample.var.any()       # else the bootstrap stands alone
    z = (est - mu) / sd if sd > 0 else 0.0
    deal = {s: float(norm.sf(s * z)) if known else 0.0 for s in (1, -1)}
    drawn = sample.dealt()
    if drawn is not None:
        got = {s: float((1 + (s * drawn >= s * est).sum()) / (1 + len(drawn))) for s in (1, -1)}
        deal = got if drawn_alone else {s: max(deal[s], got[s]) for s in (1, -1)}
    return deal, {s: float((1 + (s * boot <= 0).sum()) / (1 + len(boot))) for s in (1, -1)}


def combine(by_reading: list[dict[int, float]], sided: int = 0) -> tuple[float, int]:
    """(p, direction). For each direction the larger p over the readings; two-sided: twice the
    smaller direction. So both readings have to point the same way."""
    worst = {s: max(p[s] for p in by_reading) for s in (1, -1)}
    if sided:
        return worst[sided], sided
    s = 1 if worst[1] <= worst[-1] else -1
    return min(1.0, 2 * worst[s]), s


def benjamini_hochberg(p: np.ndarray, rate: float = S["false_discovery"]) -> np.ndarray:
    p = np.where(np.isfinite(p), p, 1.0)
    order = np.argsort(p, kind="stable")
    under = p[order] <= rate * np.arange(1, len(p) + 1) / max(len(p), 1)
    out = np.zeros(len(p), dtype=bool)
    if under.any():
        out[order[: np.flatnonzero(under).max() + 1]] = True
    return out


def interval(x: np.ndarray, block: int, draws: int, seed: int) -> dict:
    """Mean of a series with a 95% interval from circular blocks."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) < 2 * block:
        return {"mean": float(x.mean()) if len(x) else np.nan, "low": np.nan, "high": np.nan}
    starts = _starts(len(x), block, draws, seed)
    c = np.concatenate([[0.0], np.cumsum(np.r_[x, x[:block]])])
    m = (c[starts + block] - c[starts]).sum(axis=1) / (block * starts.shape[1])
    low, high = np.quantile(m, [0.025, 0.975])
    return {"mean": float(x.mean()), "low": float(low), "high": float(high)}


# ------------------------------------------------------------------------------ heavy tails
def tails(picks: np.ndarray, others: np.ndarray | None, sign: float = 1.0) -> dict:
    """Beside every mean: median, mean without the best and worst 1%, both for picks minus
    comparison coins, and the share of the picks' gain that comes from their best 1%."""
    a = np.asarray(picks, dtype=float)
    a = np.sort(a[np.isfinite(a)] * sign)
    if len(a) < 100:
        return {"median": np.nan, "trimmed": np.nan, "from_best_events": np.nan}
    k = max(1, int(round(len(a) * S["best_share"])))
    out = {"median": float(np.median(a)), "trimmed": float(a[k:-k].mean()),
           "from_best_events": float(a[-k:].sum() / a.sum()) if a.sum() > 0 else np.nan}
    if others is not None:
        b = np.asarray(others, dtype=float)
        b = np.sort(b[np.isfinite(b)] * sign)
        if len(b) >= 100:
            j = max(1, int(round(len(b) * S["best_share"])))
            out["median"] -= float(np.median(b))
            out["trimmed"] -= float(b[j:-j].mean())
    return out


def least_effect(sd: float, power: float = 0.8, alpha: float = 0.05) -> float:
    """The smallest effect one two-sided test with this standard error finds."""
    return float((norm.ppf(power) + norm.ppf(1 - alpha / 2)) * sd)
