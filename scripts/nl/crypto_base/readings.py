"""Fills, returns from fill to fill, what a holder gets at the end of a coin, and the readings.

    f    return of the coin from the fill to the fill a holding time later, funding deducted
    e1   f minus the mean f of the other eligible coins of its size class at the same moment
    eb   f minus beta times the equal-weight f of all eligible coins
    e2   eb minus the mean eb of the same fifth of own past return
    e_vol  f minus the mean f of the other coins of the same volatility class (fifths of the
         standard deviation of 30 daily returns): a passing cell must keep its sign in it

Row t holds the outcome of a signal at the close of bar t. One full bar passes before the headline
fill; ``early`` fills in the bar straight after the signal, an upper bound that decides nothing.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .settings import CONFIG, LOCKED_FROM
from .world import Bars, Universe, day_of

LEVELS, GROUPS, ENDS = CONFIG["levels"], CONFIG["groups"], CONFIG["ends"]
HEADLINE = CONFIG["fees_bps"][CONFIG["headline_fee"]] / 1e4


def fee(name: str, waiting: bool = False) -> float:
    return CONFIG["fees_waiting_bps" if waiting else "fees_bps"][name] / 1e4


# ------------------------------------------------------------------------------------ fills
@dataclass
class Fills:
    """``price[t]``: what an order due in bar t gets: the price of the first bar from t on with a
    trade; after the last trade of an ended coin its last close less the cost of getting out.
    ``ok[t]``: such a bar comes within the time an entry order waits."""

    price: np.ndarray
    ok: np.ndarray
    paid: np.ndarray | None                   # funding paid up to the end of bar t, summed

    def forward(self, offset: int, horizon: int, start_paid: int) -> np.ndarray:
        """f for every signal row; NaN where the outcome lies beyond the data or no entry."""
        n, out = len(self.price), np.full(self.price.shape, np.nan, dtype=np.float32)
        m = n - offset - horizon
        if m <= 0:
            return out
        a, b = slice(offset, offset + m), slice(offset + horizon, offset + horizon + m)
        with np.errstate(invalid="ignore", divide="ignore"):
            f = self.price[b] / self.price[a] - 1
        if self.paid is not None:
            p = slice(start_paid, start_paid + m)
            q = slice(start_paid + horizon, start_paid + horizon + m)
            f = f - (self.paid[q] - self.paid[p]).astype(np.float32)
        out[:m] = np.where(self.ok[a], f, np.nan)
        return out


def fills(price: np.ndarray, close: np.ndarray, traded: np.ndarray, ended: np.ndarray, wait: int,
          hs: np.ndarray, paid: np.ndarray | None = None, end: str = "last_close") -> Fills:
    """``ended``: coins that never trade again within these rows because their series is over."""
    n = len(price)
    rows = np.arange(n, dtype=np.int32)[:, None]
    at = np.minimum.accumulate(np.where(traded, rows, n)[::-1], axis=0)[::-1]
    out = np.take_along_axis(price, np.minimum(at, n - 1), axis=0).astype(np.float32)
    none = at == n
    out[none] = np.nan
    if ended.any() and none.any():
        last = n - 1 - np.argmax(traded[::-1], axis=0)
        cols = np.arange(price.shape[1])
        worth = close[last, cols] * (1 - ENDS["cost_times"]
                                     * (HEADLINE + np.nan_to_num(hs[last, cols])))
        if end == "half_lost":
            worth = worth * ENDS["half_lost"]
        elif end != "last_close":
            raise ValueError(end)
        gone = none & (ended & traded.any(axis=0))[None, :]
        out = np.where(gone, worth[None, :].astype(np.float32), out)
    return Fills(out, (at - rows <= wait) & ~none, paid)


@dataclass(frozen=True)
class Form:
    """How a level fills: which price, how many bars after the signal."""

    price: str
    offset: int


def form_of(level: str, early: bool = False) -> Form:
    if level == "long":
        return Form("open", 1) if early else Form("close", 1)
    return Form("open", 1 if early else 2)


class Outcomes:
    """f of one market for one level, cached by holding time. ``b``: hourly bars for the middle
    level, daily bars for the long one."""

    def __init__(self, b: Bars, level: str, early: bool = False, end: str = "last_close"):
        self.b, self.level, self.form = b, level, form_of(level, early)
        wait = LEVELS[level]["wait"] // b.minutes
        paid = None if b.funding is None else np.cumsum(np.nan_to_num(b.funding), axis=0,
                                                        dtype=float)
        self.fills = fills(getattr(b, self.form.price), b.close, b.traded, b.ended, wait, b.hs,
                           paid, end)
        self.cache: dict = {}

    @property
    def paid_from(self) -> int:
        """Bars after the signal whose funding comes before the fill."""
        return self.form.offset - (self.form.price == "open")

    def f(self, horizon: int) -> np.ndarray:
        if horizon not in self.cache:
            self.cache[horizon] = self.fills.forward(self.form.offset, horizon, self.paid_from)
        return self.cache[horizon]

    def half_spreads(self, horizon: int) -> np.ndarray:
        """Half-spread at the entry plus that at the exit, per signal row."""
        a, hs = self.paid_from, np.nan_to_num(self.b.hs)
        out = np.zeros(hs.shape, dtype=np.float32)
        m = max(len(hs) - a - horizon, 0)
        out[:m] = hs[a:a + m] + hs[a + horizon:a + horizon + m]
        return out


# --------------------------------------------------------------------------------- readings
def class_means(f: np.ndarray, use: np.ndarray, cls: np.ndarray, groups: int = 3,
                leave_out: bool = True) -> np.ndarray:
    """Mean f of the used coins of the same group in the row; ``leave_out``: of the others."""
    ok = use & np.isfinite(f)
    v = np.where(ok, f, 0.0)
    out = np.full(f.shape, np.nan, dtype=np.float32)
    for g in range(groups):
        mine = cls == g
        k = ok & mine
        total, count = (v * k).sum(axis=1)[:, None], k.sum(axis=1)[:, None]
        with np.errstate(invalid="ignore", divide="ignore"):
            if leave_out:
                m = (total - v * k) / (count - k)
            else:
                m = np.broadcast_to(total / count, f.shape)
        out = np.where(mine, m, out)
    return out.astype(np.float32)


def market_mean(f: np.ndarray, use: np.ndarray) -> np.ndarray:
    ok = use & np.isfinite(f)
    n = ok.sum(axis=1)
    return np.where(n > 0, np.where(ok, f, 0.0).sum(axis=1) / np.maximum(n, 1), np.nan)


def e1(f, use, cls) -> np.ndarray:
    return f - class_means(f, use, cls)


def eb(f, use, beta) -> np.ndarray:
    return f - beta * market_mean(f, use)[:, None].astype(np.float32)


def e_vol(f, use, sigma) -> np.ndarray:
    """``sigma``: volatility known at the signal, rows x coins."""
    n = CONFIG["volatility"]["groups"]
    return f - class_means(f, use, tiles(sigma, use, n), n)


def e2(e: np.ndarray, use: np.ndarray, fifth: np.ndarray) -> np.ndarray:
    """``e``: eb. ``fifth``: group of own past return, -1 for none."""
    return e - class_means(e, use, fifth, GROUPS["share"], leave_out=False)


# ----------------------------------------------------------------------------------- groups
def tiles(x: np.ndarray, use: np.ndarray, n: int = GROUPS["share"]) -> np.ndarray:
    """Per row the n-tile (0 lowest) of the used, finite values; -1 else."""
    ok = use & np.isfinite(x)
    order = np.argsort(np.where(ok, x, np.inf), axis=1, kind="stable")
    rank = np.empty(x.shape, dtype=np.int32)
    np.put_along_axis(rank, order, np.arange(x.shape[1], dtype=np.int32)[None, :], axis=1)
    count = ok.sum(axis=1)[:, None]
    return np.where(ok, rank * n // np.maximum(count, 1), -1).astype(np.int8)


def outer(x: np.ndarray, use: np.ndarray, n: int = GROUPS["share"], small: bool = False,
          among: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(top, bottom) n-tile where the row has enough coins. ``among``: the eligible coins that the
    least number is asked of, where ``use`` is only a part of them."""
    least = GROUPS["small_least" if small else "least"]
    group = GROUPS["small_least_group" if small else "least_group"]
    t = tiles(x, use, n)
    top, bottom = t == n - 1, t == 0
    count = (t >= 0).sum(axis=1) if among is None else (among & np.isfinite(x)).sum(axis=1)
    fine = (count >= least) & (top.sum(axis=1) >= group) & (bottom.sum(axis=1) >= group)
    return top & fine[:, None], bottom & fine[:, None]


# --------------------------------------------------------------------- one level, one market
class View:
    """Signals, eligibility and readings of one market at one level, on chosen signal rows."""

    def __init__(self, b: Bars, u: Universe, level: str, rows: np.ndarray, early: bool = False,
                 end: str = "last_close", only: np.ndarray | None = None):
        self.b, self.u, self.level, self.rows = b, u, level, rows
        self.day = day_of(rows, b.minutes)
        self.out = Outcomes(b, level, early, end)
        self.use = u.eligible[self.day] if only is None else u.eligible[self.day] & only
        self.cls, self.beta = u.cls[self.day], u.beta[self.day]
        self.cache: dict = {}

    def at(self, table: np.ndarray) -> np.ndarray:
        """A bar table on the signal rows."""
        return table[self.rows]

    def f(self, h: int) -> np.ndarray:
        return self._keep(("f", h), lambda: self.out.f(h)[self.rows])

    def e1(self, h: int) -> np.ndarray:
        return self._keep(("e1", h), lambda: e1(self.f(h), self.use, self.cls))

    def eb(self, h: int) -> np.ndarray:
        return self._keep(("eb", h), lambda: eb(self.f(h), self.use, self.beta))

    def e_vol(self, h: int) -> np.ndarray:
        return self._keep(("e_vol", h), lambda: e_vol(self.f(h), self.use, self.u.sigma[self.day]))

    def fifth(self, back: int) -> np.ndarray:
        return self._keep(("fifth", back), lambda: tiles(self.at(self.b.past(back)), self.use))

    def e2(self, h: int, back: int) -> np.ndarray:
        return self._keep(("e2", h, back), lambda: e2(self.eb(h), self.use, self.fifth(back)))

    def net_of_bitcoin(self, h: int, btc: int) -> np.ndarray:
        """f minus the trailing beta to Bitcoin times Bitcoin's f; NaN in a market without it."""
        f = self.f(h)
        if btc < 0:
            return np.full(f.shape, np.nan, dtype=np.float32)
        return f - self.u.beta_btc[self.day] * f[:, [btc]]

    def spreads(self, h: int) -> np.ndarray:
        return self._keep(("hs", h), lambda: self.out.half_spreads(h)[self.rows])

    def reading(self, name: str, h: int, back: int | None = None) -> np.ndarray:
        return self.e2(h, back) if name == "e2" else getattr(self, name)(h)

    def _keep(self, key, make):
        if key not in self.cache:
            self.cache[key] = make()
        return self.cache[key]


# ------------------------------------------------------------------------------ signal rows
def signal_rows(b: Bars, level: str, step: int | None = None, start=None, calm: bool = False
                ) -> np.ndarray:
    """Rows with a decision: every ``step`` minutes counted from 00:00 UTC (default: the level's),
    from the level's first day, not in or right after a standstill of the exchange. ``calm``: nor in
    the two hours after one."""
    step, o = step or LEVELS[level]["step"], CONFIG["outage"]
    first = pd.Timestamp(start or LEVELS[level]["start"])
    per = max(step // b.minutes, 1)
    rows = np.arange(per - 1, len(b.times), per)
    rows = rows[(b.times[rows] >= first) & (day_of(rows, b.minutes) >= 0)
                & (b.times[rows] < LOCKED_FROM)]
    if b.outage is not None and b.outage.any():
        near = pd.Series(b.outage.astype(float)).rolling(
            max((o["before_minutes"] + calm * 60 * o["after_hours"]) // b.minutes, 1),
            min_periods=1).max()
        rows = rows[near.to_numpy()[rows] == 0]
    return rows


def first_broad_month(b: Bars, u: Universe) -> pd.Timestamp:
    """The first month in which every day has the least number of eligible coins on average."""
    month = b.times[23::24] if b.minutes == 60 else b.times
    count = pd.Series(u.eligible.sum(axis=1), index=month - pd.Timedelta(hours=1))
    mean = count.groupby([count.index.year, count.index.month]).mean()
    good = mean[mean >= CONFIG["first_month_with"]]
    if not len(good):
        return pd.Timestamp(CONFIG["locked_from"])
    return pd.Timestamp(year=good.index[0][0], month=good.index[0][1], day=1)
