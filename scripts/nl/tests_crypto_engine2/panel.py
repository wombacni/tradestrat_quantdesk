"""4-hour bars of a market with everything stage 2 reads: eligibility, classes and spreads by the
rules of the shared base, bars cut from its hourly tables.

Row t is the bar that ENDED at ``days[t]``. A coin is read in unbroken stretches: a bar without a
trade ends one, so a halt with a change of the token's unit can lie in no window (the base splits
such a coin in two besides, and its loader refuses an unlisted jump).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from . import context as cx
from . import detect2 as d2
from .stage2 import BASE, CONFIG

from crypto_base import readings as rd  # isort: skip
from crypto_base import world as wd  # isort: skip

HOURS = CONFIG["bars"]["hours"]
PRICES = ("open", "high", "low", "close")
MONDAY = pd.Timestamp("1970-01-05")
JUMP = np.log(3.0)


@dataclass
class Panel4:
    """``logs``: open, high, low, close as logarithms, bars x coins. ``use``: bars at which a coin
    may be read; ``pool``: eligible coins, for every comparison between coins (Bitcoin's months
    without fees leave ``use`` alone)."""

    bars: wd.Bars
    u: wd.Universe
    logs: dict
    quote: np.ndarray
    buy: np.ndarray
    late: np.ndarray
    use: np.ndarray
    pool: np.ndarray
    cls: np.ndarray
    week: np.ndarray
    year: np.ndarray
    notes: dict = field(default_factory=dict)
    _view: rd.View | None = None

    @property
    def days(self) -> pd.DatetimeIndex:
        return self.bars.times

    @property
    def weeks(self) -> int:
        return int(self.week.max()) + 1

    def pieces(self):
        """(coin, first bar, bar after the last) of every unbroken stretch that can hold a call."""
        ok = np.logical_and.reduce([np.isfinite(v) for v in self.logs.values()])
        for i in np.flatnonzero(self.use.any(axis=0)).tolist():
            edge = np.flatnonzero(np.diff(np.r_[False, ok[:, i], False].astype(int)))
            for a, b in zip(edge[::2].tolist(), edge[1::2].tolist(), strict=True):
                if b - a > d2.K["warm"] and self.use[a:b, i].any():
                    yield i, a, b

    def tape(self, i: int, a: int, b: int) -> cx.Tape:
        o, h, lo, c = (self.logs[k][a:b, i].astype(float) for k in PRICES)
        q, buy = (x[a:b, i].astype(float) for x in (self.quote, self.buy))
        s = d2.Series.of(o, h, lo, c, q / np.exp(c), logs=True)
        return cx.Tape(s, q, buy, self.late[a:b, i].astype(float))

    def put(self, i: int, a: int, t: cx.Tape) -> None:
        """A tape with a planted effect goes back into the tables."""
        w = slice(a, a + len(t.s))
        for k in PRICES:
            self.logs[k][w, i] = getattr(t.s, k)
        self.quote[w, i], self.buy[w, i], self._view = t.quote, t.buy, None

    @property
    def view(self) -> rd.View:
        """The base's readings: fill at the close of the bar after the signal bar."""
        if self._view is None:
            new = {k: np.exp(v).astype(np.float32) for k, v in self.logs.items()}
            b = replace(self.bars, **new, _cache={})
            v = rd.View(b, self.u, "long", np.arange(len(b.times)))
            v.use = self.pool
            self._view = v
        return self._view


def ever(u: wd.Universe, day: int, b: wd.Bars, btc: int) -> np.ndarray:
    k = u.eligible[day:].any(axis=0)
    if btc >= 0:
        k[btc] = True
    return np.flatnonzero(k)


def cut(b: wd.Bars) -> wd.Bars:
    """4-hour bars from hourly ones by the base's daily cut (told so many minutes it groups four
    rows)."""
    return replace(wd.to_days(replace(b, minutes=1440 // HOURS, _cache={})), minutes=60 * HOURS,
                   _cache={})


def of_world(w: wd.World) -> Panel4:
    b, u = w.spot, wd.universe(w)["spot"]
    first = int(b.times.searchsorted(pd.Timestamp(CONFIG["bars"]["warm_up"]), side="right"))
    day = -(-first // 24)
    cols = ever(u, day, b, b.col(w.code(BASE["bitcoin"])))
    rows = slice(24 * day, None)

    def part(x):
        return None if x is None else np.ascontiguousarray(x[rows][:, cols])
    names = (*PRICES, "quote", "buy", "trades", "hs")
    hourly = replace(b, times=b.times[rows], names=[b.names[i] for i in cols], asset=b.asset[cols],
                     **{k: part(getattr(b, k)) for k in names}, funding=None, more={},
                     outage=None if b.outage is None else b.outage[rows],
                     continued=None if b.continued is None else b.continued[cols], _cache={})
    small = wd.Universe(**{k: getattr(u, k)[day:][:, cols] for k in u.__dataclass_fields__})
    x = cut(hourly)
    n = len(x.times)
    last = hourly.quote[HOURS - 1:: HOURS][:n], hourly.buy[HOURS - 1:: HOURS][:n]
    with np.errstate(invalid="ignore", divide="ignore"):
        late = np.where(last[0] > 0, 2 * last[1] / last[0] - 1, 0.0).astype(np.float32)
        logs = {k: np.log(getattr(x, k).astype(float)) for k in PRICES}
    at = np.maximum(wd.day_of(np.arange(n), 60 * HOURS), 0)
    pool = small.eligible[at] & np.isfinite(logs["close"])
    pool[x.times < pd.Timestamp(CONFIG["bars"]["first_signal"])] = False
    if x.outage is not None:
        pool &= ~x.outage.astype(bool)[:, None]
    free = np.zeros(pool.shape, dtype=bool)
    btc = x.col(w.code(BASE["bitcoin"]))
    if btc >= 0:
        a, z = (pd.Timestamp(q) for q in BASE["bitcoin_volume_inflated"])
        free[(x.times >= a) & (x.times < z + pd.Timedelta(days=1)), btc] = True
    # a fill after the estimate of the spread has ended pays the last one known, never nothing
    x.hs = wd.forward_fill(x.hs)
    begin = x.times - pd.Timedelta(hours=1)                    # the last bar of a year ends at 0:00
    week = np.asarray((begin.normalize() - MONDAY).days // 7)
    return Panel4(x, small, logs, np.nan_to_num(x.quote), np.nan_to_num(x.buy), late, pool & ~free,
                  pool, small.cls[at], week - week.min(), begin.year.to_numpy(),
                  {"coins": len(cols), "bitcoin_bars_left_out": int((free & pool).sum()),
                   "unpriced_coin_days_above_the_floor": int(
                       (small.before_flags & ~small.priced).sum())})


def check(p: Panel4) -> dict:
    """What must hold on any data. A coin without a spread is never read; no window reaches over a
    halt. A jump between two bars is a change of the unit until somebody has looked at it; the
    maker of made-up markets names the coins that crash by design (``falls``)."""
    at = np.maximum(wd.day_of(np.arange(len(p.days)), 60 * HOURS), 0)
    if (p.pool & ~p.u.priced[at]).any():
        raise SystemExit("a coin without a spread is among the eligible ones")
    if p.days.max() > pd.Timestamp(BASE["locked_from"]):
        raise SystemExit("a bar of the locked years")
    c, big, known = p.logs["close"], [], set(p.notes.get("falls", ()))
    for i, a, b in p.pieces():
        if i in known:
            continue
        step = np.abs(p.logs["open"][a + 1:b, i] - c[a: b - 1, i])
        big += [(i, a + 1 + int(k)) for k in np.flatnonzero(step > JUMP)]
    if big:
        raise SystemExit(f"{len(big)} price jump(s) beyond threefold between two bars, first at "
                         f"(coin, bar) {big[0]}: a change of the unit?")
    return {"coin_bars": int(p.use.sum()), "weeks": p.weeks, **p.notes}
