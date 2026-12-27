"""From picks to samples: the four kinds of cells (groups of a moment, events, moments, clock)."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from crypto_base import stats
from crypto_base.settings import CONFIG as BASE
from crypto_base.stats import deals_wanted

from .settings import UNIT, Cell


@dataclass
class Result:
    """``samples``: one per reading; the sign of the estimate says which group did better.
    ``net``: short level only, after costs: +1 the group held long, -1 the other one held long.
    ``held``: what a long-only book of either direction buys (kept on request). ``vol``: the same
    cell read against coins of the same volatility class (none for cells that time a basket).
    ``beside``: the same contrast of the plain return and of the return net of Bitcoin."""

    cell: Cell
    samples: list = field(default_factory=list)
    net: dict | None = None
    held: dict = field(default_factory=dict)
    tails: dict = field(default_factory=dict)
    note: str = ""
    vol: stats.Sample | None = None
    beside: dict = field(default_factory=dict)


class Clock:
    """Units of the signal rows of one level."""

    def __init__(self, times: pd.DatetimeIndex, level: str):
        # a signal at midnight belongs to the day that begins
        self.times, self.kind = pd.DatetimeIndex(times), UNIT[level]
        self.unit, self.size = stats.units(self.times, self.kind)
        month = np.full(self.size, -1)                      # the month a unit begins in
        month[self.unit[::-1]] = (self.times.year * 12 + self.times.month - 1).to_numpy()[::-1]
        self.month = pd.Series(month).replace(-1, np.nan).ffill().bfill().fillna(0).to_numpy(int)
        self.year = self.month // 12

    def sample(self) -> stats.Sample:
        return stats.Sample(self.size, self.year, month=self.month)

    def part(self, unit: np.ndarray) -> Clock:
        """The same units for other rows."""
        out = object.__new__(Clock)
        out.kind, out.size, out.month, out.year = self.kind, self.size, self.month, self.year
        out.times, out.unit = None, unit
        return out


def by_arm(clock: Clock, unit: np.ndarray, x: np.ndarray, arm: np.ndarray | None) -> stats.Sample:
    """Values with their units, in one arm or two (-1: left out): an estimate without a placebo."""
    s = clock.sample()
    for k in (0, 1) if arm is not None else (0,):
        at = np.ones(len(x), dtype=bool) if arm is None else arm == k
        s.add(unit[at], x[at], k)
    return s


# ------------------------------------------------------------------------- groups of a moment
def spread(clock: Clock, top: np.ndarray, bottom: np.ndarray, e: np.ndarray, use: np.ndarray,
           cls: np.ndarray, arm: np.ndarray | None = None, seed: int = 0,
           one_class: bool = False, lean: bool = False) -> stats.Sample:
    """Mean reading of ``top`` minus that of ``bottom`` at every moment. ``arm``: 0 or 1 per moment
    (-1: left out) for the difference between two states. ``one_class``: the placebo deals among
    all used coins, whatever their class. ``lean``: the estimate alone."""
    s = clock.sample()
    fine = use & np.isfinite(e)
    a, b = top & fine, bottom & fine
    na, nb = a.sum(axis=1), b.sum(axis=1)
    ok = (na > 0) & (nb > 0)
    if arm is not None:
        ok &= arm >= 0
    if not ok.any():
        return s
    rows = np.flatnonzero(ok)
    a, b, fine, v, g = a[rows], b[rows], fine[rows], e[rows], cls[rows]
    if one_class:
        g = np.zeros_like(g)
    w = a / na[rows, None] - b / nb[rows, None]
    x = (w * np.where(fine, v, 0.0)).sum(axis=1)
    unit = clock.unit[rows]
    if lean:
        for k in (0, 1) if arm is not None else (0,):
            at = np.flatnonzero(arm[rows] == k) if arm is not None else np.arange(len(rows))
            s.add(unit[at], x[at], k)
        return s
    mu, var = stats.deal_moments(w, v, fine, g)
    dealer = stats.Dealer([BASE["seed"], seed]) if stats.deals_wanted() else None
    for k in (0, 1) if arm is not None else (0,):
        at = np.flatnonzero(arm[rows] == k) if arm is not None else np.arange(len(rows))
        s.add(unit[at], x[at], k, mu[at], var[at])
        if dealer is not None:
            stats.deal_groups(s, dealer, k, unit[at], w[at], v[at], fine[at], g[at])
        if one_class:
            continue
        for c in range(3):
            mine = (g[at] == c) & fine[at]
            s.add_class(unit[at], _mean(v[at], a[at] & mine) - _mean(v[at], b[at] & mine), k, c)
    return s


def _mean(v, mask) -> np.ndarray:
    n = mask.sum(axis=1)
    return np.where(n > 0, np.where(mask, v, 0.0).sum(axis=1) / np.maximum(n, 1), np.nan)


# --------------------------------------------------------------------------------- events
def once(hit: np.ndarray, silence: int) -> tuple[np.ndarray, np.ndarray]:
    """(rows, coins) of the marks, each followed by ``silence`` rows without another of the coin."""
    cols, rows = np.nonzero(hit.T)
    keep, last, coin = np.zeros(len(rows), dtype=bool), -1, -1
    for k, (r, c) in enumerate(zip(rows.tolist(), cols.tolist(), strict=True)):
        if c != coin or r - last >= silence:
            keep[k], last, coin = True, r, c
    order = np.argsort(rows[keep], kind="stable")
    return rows[keep][order], cols[keep][order]


def events(clock: Clock, rows: np.ndarray, cols: np.ndarray, e: np.ndarray, pool: np.ndarray,
           cls: np.ndarray, arm: np.ndarray | None = None, less: np.ndarray | None = None,
           seed: int = 0) -> stats.Sample:
    """The reading ``e`` of events, less ``less`` (that of matched moves). Placebo: a random pool
    coin of the same class at the same moment."""
    s = clock.sample()
    if not len(rows):
        return s
    x = e[rows, cols].astype(float)
    mu, var = stats.pick_moments(e, pool, cls, rows, cols)
    if less is not None:
        x, mu = x - less, mu - less
    x = np.where(np.isfinite(mu), x, np.nan)
    g = cls[rows, cols]
    for k in (0, 1) if arm is not None else (0,):
        at = arm == k if arm is not None else np.ones(len(rows), dtype=bool)
        s.add(clock.unit[rows[at]], x[at], k, mu[at], var[at], g[at])
        if stats.deals_wanted():
            at = at & np.isfinite(x)
            stats.deal_picks(s, stats.Dealer([BASE["seed"], seed, k]), k, clock.unit[rows[at]], e,
                             pool, cls, rows[at], cols[at], None if less is None else less[at])
    return s


def matched(key: np.ndarray, size: np.ndarray, key_c: np.ndarray, size_c: np.ndarray,
            value_c: np.ndarray, width: float) -> np.ndarray:
    """Mean value of the comparison moves with the same key and a size within ``width``."""
    ok = np.isfinite(value_c)
    key_c, size_c, value_c = key_c[ok], size_c[ok], value_c[ok]
    span = 1000.0                                       # keys far apart on one sorted axis
    order = np.argsort(key_c * span + np.clip(size_c, -400, 400), kind="stable")
    axis = (key_c * span + np.clip(size_c, -400, 400))[order]
    total = np.r_[0.0, np.cumsum(value_c[order])]
    at = key * span + np.clip(size, -400, 400)
    a, b = np.searchsorted(axis, at - width), np.searchsorted(axis, at + width, side="right")
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(b > a, (total[b] - total[a]) / (b - a), np.nan)


# -------------------------------------------------------------------------------- moments
def shifted(clock: Clock, x: np.ndarray, arm: np.ndarray, least: int, runs: int, seed: int,
            step: int = 1, finer: np.ndarray | None = None) -> stats.Sample:
    """``x``: one value per moment (of a basket); ``arm``: 0, 1, or -1. The estimate is arm 0 minus
    arm 1. Placebo: the states are moved against the values by a random time (circular, at least
    ``least`` moments, whole multiples of ``step``). ``finer``: part of a moment x moment, the
    values as they are 0, 1, ... parts later, so that the states can move by parts of a moment."""
    s = clock.sample()
    ok = np.isfinite(x) & (arm >= 0)
    for k in (0, 1):
        at = ok & (arm == k)
        s.add(clock.unit[at], x[at], k)
    n = len(x)
    if n <= 2 * least + step or not ok.any():
        return s
    rng = np.random.default_rng([BASE["seed"], seed])
    parts = 1 if finer is None else len(finer)
    lo, hi = least * parts // step, (n - least) * parts // step
    if 0 < deals_wanted() < hi - lo or not deals_wanted():
        moves = rng.integers(lo, hi, size=deals_wanted() or runs) * step
    else:
        moves = np.arange(lo, hi) * step                    # confirmed: every shift there is
    tables = [x] if finer is None else [x, *finer[1:]]
    tables, got = [(np.isfinite(y), np.nan_to_num(y)) for y in tables], np.full(len(moves), np.nan)
    for r, m in enumerate(moves):
        (good, v), a, est = tables[m % parts], np.roll(arm, m // parts), []
        for k in (0, 1):
            at = np.flatnonzero(good & (a == k))
            c = np.bincount(clock.unit[at], minlength=clock.size)
            t = np.bincount(clock.unit[at], weights=v[at], minlength=clock.size)
            w = np.minimum(c, BASE["stats"]["events_a_unit"])
            est.append((t / np.maximum(c, 1) * w).sum() / max(w.sum(), 1))
        got[r] = est[0] - est[1]
    s.given = (float(got.mean()), float(got.std()))
    if deals_wanted():
        s.drawn = got
    return s


def dealt_in_unit(clock: Clock, x: np.ndarray, arm: np.ndarray, group: np.ndarray) -> stats.Sample:
    """Clock cells: inside each ``group`` (a day, a week) the mean of arm 0 minus the mean of arm 1.
    Placebo: the labels are dealt again inside the group."""
    s = clock.sample()
    ok = np.isfinite(x) & (arm >= 0)
    rows = np.flatnonzero(ok)
    g, back = np.unique(group[rows], return_inverse=True)

    def total(v, mask=None):
        k = slice(None) if mask is None else mask
        return np.bincount(back[k], weights=v[k], minlength=len(g))
    v, a = x[rows].astype(float), arm[rows]
    one = np.ones(len(v))
    n0, n1 = total(one, a == 0), total(one, a == 1)
    n = n0 + n1
    use = (n0 > 0) & (n1 > 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        d = total(v, a == 0) / n0 - total(v, a == 1) / n1
        spread_ = (total(v * v) - total(v) ** 2 / n) / (n - 1)
        var = spread_ * (1 / n0 + 1 / n1)
    first = np.full(len(g), len(x))
    np.minimum.at(first, back, rows)
    unit = clock.unit[np.minimum(first, len(x) - 1)]
    s.add(unit[use], d[use], 0, np.zeros(use.sum()), np.nan_to_num(var[use]))
    if deals_wanted():
        dealer = stats.Dealer([BASE["seed"], 77])
        order = np.argsort(back, kind="stable")
        edge = np.searchsorted(back[order], np.arange(len(g) + 1))
        for i in np.flatnonzero(use):
            k = order[edge[i]: edge[i + 1]]
            s.deal(0, unit[i], dealer.weights(np.where(a[k] == 0, 1 / n0[i], -1 / n1[i]), v[k]))
    return s


def rolling_share(x: np.ndarray, window: int, share: float) -> tuple[np.ndarray, np.ndarray]:
    """(in the top ``share`` of its own last ``window`` values, in the bottom share)."""
    r = pd.Series(x).rolling(window, min_periods=window)
    with np.errstate(invalid="ignore"):
        return (x >= r.quantile(1 - share).to_numpy(), x <= r.quantile(share).to_numpy())


def states(high: np.ndarray, low: np.ndarray) -> np.ndarray:
    return np.where(high, 0, np.where(low, 1, -1))
