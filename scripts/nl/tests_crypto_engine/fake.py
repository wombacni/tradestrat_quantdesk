"""Made-up markets for the engine: the shared base's maker (all its traps, true signed volume) on
half-hour bars, with the plan's effects planted into the prices.

    base          return over the 10 bars after the fill of a tight base
    accumulation  the same after a break of one of the five shapes that had been bought up over the
                  10 bars before; a negative size turns the sign
    forced        the same after a selling climax: the forced seller is gone
    balance       the parent's effect: while a coin is in a range its price drifts by this much
                  each 5 bars and standard deviation of the balance of its last 10 bars

An effect is planted on the 4-hour chart and on the daily chart, each with its own signals.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from crypto_base import fake as base
from crypto_base import world as wd
from crypto_base.settings import CONFIG as BASE
from tests_chart_patterns import patterns as pt
from tests_chart_patterns import targets as tg

from . import shapes
from .charts import Market, chart, days_of
from .settings import SIZES, spec

FIELDS = ("open", "high", "low", "close", "quote", "buy", "trades")
EFFECTS = ("base", "accumulation", "forced", "balance")
HOLD = 10


class Source:
    """The finest bars, in memory, behind the interface of ``crypto_base.tables.Fine``."""

    def __init__(self, maker: base.Maker, market: str = "spot"):
        self.maker, self.times, self.names = maker, maker.times, maker.names
        self.minutes = maker.minutes
        self.tables = {k: np.empty((len(self.times), maker.n), dtype=np.float32) for k in FIELDS}
        for m in range(len(maker.cuts) - 1):
            t = maker.bars(m, market)
            for k in FIELDS:
                self.tables[k][maker.stretch(m)] = t[k]

    @property
    def cols(self) -> np.ndarray:
        return np.arange(self.maker.n)

    def load(self, first: int, stop: int) -> dict[str, np.ndarray]:
        return {k: v[first:stop] for k, v in self.tables.items()} | {
            "still": np.zeros(stop - first, dtype=np.float32),
            "gap": np.zeros((stop - first, self.maker.n), dtype=np.float32)}

    def hourly(self) -> wd.Bars:
        k, m = 60 // self.minutes, self.maker
        t = base.squeeze(self.tables, k)
        spread = np.repeat(m.spreads_by_day(), 24, axis=0)
        return wd.Bars("spot", 60, self.times[k - 1:: k], [f"SYN{i:03d}" for i in range(m.n)],
                       np.arange(m.n), **{f: t[f].astype(np.float32) for f in FIELDS}, hs=spread,
                       outage=np.zeros(len(self.times) // k, dtype=bool),
                       continued=np.zeros(m.n, dtype=bool))

    def push(self, log_factor: np.ndarray) -> None:
        """Multiplies the prices; ``log_factor``: at the end of every fine bar."""
        before = np.vstack([np.zeros((1, self.maker.n)), log_factor[:-1]])
        now, old = (np.exp(x).astype(np.float32) for x in (log_factor, before))
        t = self.tables
        t["open"] *= old
        t["close"] *= now
        for k in ("high", "low"):
            t[k] *= np.sqrt(now * old)
        t["high"] = np.fmax(t["high"], np.fmax(t["open"], t["close"]))
        t["low"] = np.fmin(t["low"], np.fmin(t["open"], t["close"]))


def after(hit: np.ndarray, size: np.ndarray | float) -> np.ndarray:
    """Push per bar: ``size`` in equal parts over the 10 bars after the fill at t+1."""
    out = np.zeros(hit.shape)
    for k in range(2, HOLD + 2):
        out[k:] += (hit * size)[:-k] / HOLD
    return out


def pushes(c, effects: dict) -> np.ndarray:
    out = np.zeros(c.close.shape)
    k = shapes.stretch(c)
    r = shapes.Reader(c, k)
    if "base" in effects:
        out += after(pt.cooled(pt.base(c)), effects["base"])
    if "accumulation" in effects:
        hits = [pt.base(c), shapes.flag(r), shapes.cup(r)]
        turning = shapes.by_turning_points(r)
        hits += [turning["double_bottom"], turning["triangle"]]
        every = np.logical_or.reduce([pt.cooled(h) for h in hits])
        out += after(every & (accumulated(c) > 0), effects["accumulation"])
    if "forced" in effects:
        out += after(pt.cooled(shapes.selling_climax(c, k)), effects["forced"])
    if "balance" in effects:
        inside = tg.in_range(c).length > 0
        z = np.where(inside, pt.roll(2 * c.share - 1, 10, "mean"), np.nan)
        z = z - np.nanmean(z, axis=1, keepdims=True)
        z = np.nan_to_num(z / np.nanstd(z, axis=1, keepdims=True))
        for k in range(2, 7):
            out[k:] += z[:-k] * effects["balance"] / 5 / np.sqrt(5)
    return out


def accumulated(c, n: int = 10) -> np.ndarray:
    """Bought minus sold over all volume of the ``n`` bars that end at t-1."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return pt.before(c.net, n, "sum") / pt.before(c.quote, n, "sum")


def plant(source: Source, effects: dict) -> None:
    unknown = set(effects) - set(EFFECTS)
    if unknown:
        raise ValueError(f"unknown effects: {sorted(unknown)}")
    b, total = source.hourly(), np.zeros((len(source.times), source.maker.n))
    n = np.arange(b.n)
    m = Market(b, None, source, n)
    with np.errstate(all="ignore"):
        for name in SIZES:
            c = chart(m, spec(name, source.minutes), fine=False, prices=False)
            per = c.spec.minutes // source.minutes
            step = np.repeat(pushes(c, effects) / per, per, axis=0)
            total[: len(step)] += step
    source.push(np.cumsum(total, axis=0))


def world(seed: int, coins: int = 150, start="2019-07-01", end="2024-12-31", minutes: int = 30,
          effects: dict | None = None, um: bool = False, traps=base.TRAPS) -> wd.World:
    k = base.Maker(seed, minutes, coins=coins, start=start, end=end, traps=traps)
    assets, source = base.assets_of(k), Source(k)
    if effects:
        plant(source, effects)
    perpetual = base.hourly(k, "um") if um else None
    return wd.World(source.hourly(), perpetual, assets, pd.Series(0.00005, index=k.days),
                    pd.Series(1.0, index=k.days), {}, short=Source(k, "um") if um else None,
                    fine_spot=source, notes={"maker": k})


__all__ = ["EFFECTS", "Source", "accumulated", "days_of", "world"]
BITCOIN = BASE["bitcoin"]
