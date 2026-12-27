"""Charts of coins: 1-hour, 4-hour and daily bars cut from the shared base's hourly tables, their
fine bars and the volume by price from its 5-minute source, all with the side of every trade.

Time. Row t of a chart is the bar that ENDED at ``days[t]`` (UTC). A day ends at 00:00 UTC. Nothing
here opens a raw file: tables come from ``crypto_base.tables.load``, which holds no locked day.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
from crypto_base import fake as base_fake
from crypto_base import readings as rd
from crypto_base import world as wd
from tests_chart_patterns import data as parent
from tests_chart_patterns.levels import F, median_range
from tests_chart_patterns.patterns import windows
from tests_chart_patterns.pictures import S as SEQUENCE

from .settings import BASE, CONFIG, Spec

PRICES = ("open", "high", "low", "close")
SUMS = ("quote", "buy", "trades")
LOOK_BACK = SEQUENCE["days"]                                # bars the networks read, 60


# ------------------------------------------------------------------------------------- markets
@dataclass
class Market:
    """One market from the warm-up on, only the coins that are ever eligible: hourly bars, universe
    by day, the source of fine bars and its columns here (-1: none)."""

    bars: wd.Bars
    u: wd.Universe
    source: object = None
    at: np.ndarray | None = None            # source column of every coin
    first: int = 0                          # hourly row of the first bar kept
    btc: int = -1
    cols: np.ndarray | None = None          # columns in the world's hourly tables


def of_bars(b: wd.Bars, rows: slice, cols: np.ndarray) -> wd.Bars:
    def cut(x):
        return None if x is None else np.ascontiguousarray(x[rows][:, cols])
    return replace(b, times=b.times[rows], names=[b.names[i] for i in cols], asset=b.asset[cols],
                   **{k: cut(getattr(b, k)) for k in (*PRICES, *SUMS, "hs", "funding")},
                   more={k: cut(v) for k, v in b.more.items() if k in ("oi",)},
                   outage=None if b.outage is None else b.outage[rows],
                   continued=None if b.continued is None else b.continued[cols], _cache={})


def market(w: wd.World, name: str = "spot", start=None, cols=None, stop=None) -> Market:
    """``stop``: only coins that were eligible before it (the charts of the pre-training)."""
    b = w.spot if name == "spot" else w.um
    u = wd.universe(w)[name]
    first = int(b.times.searchsorted(pd.Timestamp(start or CONFIG["warm_up"]), side="right"))
    first = -(-first // 24) * 24
    day = first // 24
    if cols is None:
        last = len(u.eligible) if stop is None else int(b.times.searchsorted(pd.Timestamp(stop),
                                                                              side="right")) // 24
        ever = u.eligible[day:last].any(axis=0)
        j = b.col(w.code(BASE["bitcoin"]))
        if j >= 0:
            ever[j] = True
        cols = np.flatnonzero(ever)
    small = {k: getattr(u, k)[day:][:, cols] for k in u.__dataclass_fields__}
    source = w.fine_spot if name == "spot" else w.short
    at = None
    if source is not None:
        back = {int(c): k for k, c in enumerate(source.cols)}
        at = np.array([back.get(int(c), -1) for c in cols])
    out = Market(of_bars(b, slice(first, None), cols), wd.Universe(**small), source, at, first,
                 cols=cols)
    out.btc = out.bars.col(w.code(BASE["bitcoin"]))
    return out


# --------------------------------------------------------------------------------------- charts
@dataclass
class Chart(parent.Bars):
    """The parent's bars with the side of the trades. ``h_*``: the ``k`` fine bars of each bar.
    ``share``: share of the volume bought by takers, 0.5 where nothing traded. ``bar``: the same
    bars as the shared base knows them (fills, funding, last trades)."""

    spec: Spec | None = None
    bar: wd.Bars | None = None
    quote: np.ndarray | None = None
    net: np.ndarray | None = None           # bought minus sold, dollars
    share: np.ndarray | None = None
    h_share: np.ndarray | None = None
    late: np.ndarray | None = None          # bought minus sold over all, last quarter of the bar
    typ: np.ndarray | None = None           # finest bars there are: log typical price
    units: np.ndarray | None = None         # and their volume in coins
    signed: np.ndarray | None = None        # of it bought minus sold (kept on request)
    per: int = 0                            # finest bars in a bar


def cut(b: wd.Bars, hours: int, shift: int = 0) -> wd.Bars:
    """Bars of ``hours`` hours from hourly ones. ``shift``: hours the first bar begins late."""
    if shift:
        n = (len(b.times) - shift) // hours * hours
        b = of_bars(b, slice(shift, shift + n), np.arange(b.n))
    # the base's daily cut groups 1440 / minutes rows: told so many minutes, it groups ``hours``
    out = wd.to_days(replace(b, minutes=1440 // hours, _cache={}))
    return replace(out, minutes=60 * hours, _cache={})


def bought(buy: np.ndarray, quote: np.ndarray) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(quote > 0, buy / quote, 0.5).astype(np.float32)


def coins(quote: np.ndarray, close: np.ndarray) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where((quote > 0) & (close > 0), quote / close, 0.0).astype(np.float32)


def chart(m: Market, spec: Spec, stop=None, fine: bool = True, prices: bool = True,
          signed: bool = False) -> Chart:
    """``stop``: no bar that ends after it. ``fine``: with the fine bars of the second trunk.
    ``prices``: with the finest bars, for the volume by price."""
    b = m.bars
    if stop is not None:
        n = int(b.times.searchsorted(pd.Timestamp(stop), side="right")) // 24 * 24
        b = of_bars(b, slice(0, n), np.arange(b.n))
    bar = cut(b, spec.hours, spec.shift)
    x = {k: getattr(bar, k) for k in PRICES}
    c = Chart(bar.times, *(x[k] for k in PRICES), coins(bar.quote, bar.close), x["close"],
              spec=spec, bar=bar, quote=bar.quote, net=2 * bar.buy - bar.quote,
              share=bought(bar.buy, bar.quote))
    if fine or prices:
        fill_fine(c, m, b, fine, prices, signed)
    return c


def blocks(n: int, size: int) -> list[tuple[int, int]]:
    return [(a, min(a + size, n)) for a in range(0, n, size)]


def fill_fine(c: Chart, m: Market, hourly: wd.Bars, fine: bool, prices: bool, signed: bool
              ) -> None:
    s, n = c.spec, len(c.days)
    finest = int(round((m.source.times[1] - m.source.times[0]) / pd.Timedelta(minutes=1)))
    c.per = s.minutes // finest
    shape = (n, hourly.n, s.k)
    zero = int(m.source.times.get_loc(c.days[0])) + 1 - c.per       # source row of the first bar
    have, at = np.flatnonzero(m.at >= 0), m.at[m.at >= 0]
    if fine:
        c.h_high, c.h_low, c.h_close = (np.full(shape, np.nan, dtype=np.float32) for _ in range(3))
        c.h_volume, c.h_share = np.zeros(shape, np.float32), np.full(shape, 0.5, np.float32)
        c.late = np.zeros(shape[:2], dtype=np.float32)
    if prices:
        c.typ = np.full((n * c.per, hourly.n), np.nan, dtype=np.float32)
        c.units = np.zeros((n * c.per, hourly.n), dtype=np.float32)
        c.signed = np.zeros((n * c.per, hourly.n), dtype=np.float32) if signed else None
    group = s.fine // finest
    for a, z in blocks(n, max(30 * 24 // s.hours, 1)):
        t = m.source.load(zero + a * c.per, zero + z * c.per)
        t = {k: t[k][:, at] for k in (*PRICES, *SUMS)}
        if prices:
            rows = slice(a * c.per, z * c.per)
            with np.errstate(invalid="ignore", divide="ignore"):
                c.typ[rows, have] = np.log((t["high"] + t["low"] + t["close"]) / 3)
            c.units[rows, have] = coins(t["quote"], t["close"])
            if signed:
                c.signed[rows, have] = c.units[rows, have] * (2 * bought(t["buy"], t["quote"]) - 1)
        if fine:
            q = base_fake.squeeze(t, group) if group > 1 else t

            def by_bar(x, z=z, a=a):
                return x.reshape(z - a, s.k, len(at)).transpose(0, 2, 1)
            for k in ("high", "low", "close"):
                getattr(c, f"h_{k}")[a:z, have] = by_bar(q[k])
            c.h_volume[a:z, have] = by_bar(coins(q["quote"], q["close"]))
            c.h_share[a:z, have] = by_bar(bought(q["buy"], q["quote"]))
            last = max(1, s.k // 4)
            buy, quote = (by_bar(q[k])[:, :, -last:].sum(axis=2) for k in ("buy", "quote"))
            c.late[a:z, have] = 2 * bought(buy, quote) - 1
    if fine:
        c.covered = np.ones(shape[:2], dtype=bool)       # a bar without a trade is a bar


# --------------------------------------------------------------------------------- what is where
def usable(c: Chart, m: Market, first=None) -> np.ndarray:
    """Bars x coins: eligible at the midnight in force, from the first signal day on, no
    standstill of the exchange in the last hour. ``m.first`` is a midnight, so the universe's day
    of a bar follows from the bar's end alone."""
    day = days_of(c, m)
    use = m.u.eligible[np.maximum(day, 0)] & (day >= 0)[:, None] & np.isfinite(c.close)
    use[c.days < pd.Timestamp(first or CONFIG["first_signal"])] = False
    use[: LOOK_BACK - 1] = False                             # a window may not begin before row 0
    return use & ~near_standstill(c)[:, None]


def days_of(c: Chart, m: Market) -> np.ndarray:
    hour = ((c.days - m.bars.times[0]) / pd.Timedelta(hours=1)).to_numpy().round().astype(int)
    return wd.day_of(hour, 60)


def near_standstill(c: Chart) -> np.ndarray:
    return np.zeros(len(c.days), bool) if c.bar.outage is None else c.bar.outage.astype(bool)


def zero_fee(c: Chart, m: Market) -> np.ndarray:
    """Bitcoin's months without fees, in which its volume says nothing: these cells leave."""
    out = np.zeros(c.close.shape, dtype=bool)
    if m.btc >= 0:
        a, b = (pd.Timestamp(x) for x in BASE["bitcoin_volume_inflated"])
        out[(c.days >= a) & (c.days < b + pd.Timedelta(days=1)), m.btc] = True
    return out


class Frame(rd.View):
    """The base's readings on every bar of a chart: fill at the close of the next bar (the base's
    ``long`` form), an order without a trade waits a day at most."""

    def __init__(self, c: Chart, m: Market, use: np.ndarray, end: str = "last_close"):
        super().__init__(c.bar, m.u, "long", np.arange(len(c.days)), end=end)
        self.day = np.maximum(days_of(c, m), 0)
        self.use, self.cls, self.beta = use, m.u.cls[self.day], m.u.beta[self.day]

    def cost_side(self) -> np.ndarray:
        """Fee and half-spread of one side at the fill of a signal on each row."""
        hs = np.nan_to_num(self.b.hs)
        return rd.HEADLINE + np.concatenate([hs[1:], hs[-1:]])

    def round_trip(self, h: int) -> np.ndarray:
        return 2 * rd.HEADLINE + self.spreads(h)


# ------------------------------------------------------------------------------ volume by price
def profile(c: Chart, use: np.ndarray, chunk: int = 3000, what: str = "units") -> np.ndarray:
    """Bars x coins x buckets: the share of the volume of the last 20 bars traded in each price
    bucket, from the finest bars there are. Buckets as in the parent: half a median range wide,
    centred on the close of t; a fine bar counts at the mean of its high, low and close; what lies
    outside is left out of the buckets and not of the total."""
    n, m = F["sessions"] * c.per, F["buckets"]
    out = np.zeros((*c.close.shape, m), dtype=np.float32)
    span = median_range(c)
    t, i = np.nonzero(use & np.isfinite(c.close) & (span > 0))
    keep = t >= F["sessions"] - 1
    t, i = t[keep], i[keep]
    # a coin's bars lie next to each other
    typ, whole = (np.ascontiguousarray(x.T) for x in (c.typ, c.units))
    v = whole if what == "units" else np.ascontiguousarray(getattr(c, what).T)
    size = max(1, chunk * 960 // n)
    order = np.lexsort((t, i))
    back = np.arange(n)
    for a in range(0, len(t), size):
        tt, ii = t[order[a: a + size]], i[order[a: a + size]]
        first = (tt + 1) * c.per - n
        rows = first[:, None] + back
        p, w = typ[ii[:, None], rows], v[ii[:, None], rows]
        ok = np.isfinite(p)
        now = np.log(c.close[tt, ii]).astype(np.float32)[:, None]
        width = (F["width"] * span[tt, ii]).astype(np.float32)[:, None]
        k = np.floor((np.where(ok, p, now) - now) / width).astype(np.int32) + m // 2
        ok &= (k >= 0) & (k < m)
        flat = (np.arange(len(tt))[:, None] * m + np.clip(k, 0, m - 1)).ravel()
        got = np.bincount(flat, weights=np.where(ok, w, 0.0).ravel(), minlength=len(tt) * m)
        total = whole[ii[:, None], rows].sum(axis=1, dtype=np.float64)[:, None]
        out[tt, ii] = np.divide(got.reshape(-1, m), total, out=np.zeros((len(tt), m)),
                                where=total > 0)
    return out


__all__ = ["Chart", "Frame", "Market", "chart", "cut", "market", "profile", "usable", "windows"]
