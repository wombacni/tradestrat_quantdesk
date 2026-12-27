"""The tables every test reads: bars on a full grid, fills, and the point-in-time universe.

Time. Row t of a table is the bar that ENDED at ``times[t]``; a signal on row t may use rows up to
t. Grids have no holes: a bar without a trade has NaN prices and zero volume. Hourly grids start at
00:00 UTC, so rows 23, 47, ... end at midnight, and day d of a daily table has ended at row
``24 d + 23``. What is decided for day d holds for signals from that midnight to before the next.

A coin is a column. The same coin on the spot market and as a perpetual shares its ``asset`` code.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from .settings import CONFIG

ELIG, SUS, CLS, BETA = (CONFIG[k] for k in ("eligible", "suspicious", "classes", "beta"))
LARGE, MIDDLE, SMALL = 0, 1, 2


# ------------------------------------------------------------------------------------- bars
@dataclass
class Bars:
    """One market on one grid; tables bar x coin, float32. ``buy``: dollar volume bought by takers.
    ``hs``: half-spread a fill just after the bar is charged (a fraction). ``funding``: rate paid at
    funding times inside the bar. ``more``: open interest, ratios, depth, trades by size."""

    market: str
    minutes: int
    times: pd.DatetimeIndex
    names: list
    asset: np.ndarray
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    quote: np.ndarray
    buy: np.ndarray
    trades: np.ndarray
    hs: np.ndarray
    funding: np.ndarray | None = None
    more: dict = field(default_factory=dict)
    outage: np.ndarray | None = None          # per bar: the exchange stood still in it
    continued: np.ndarray | None = None       # coins that are no new listing (rename, hole)
    _cache: dict = field(default_factory=dict, repr=False)

    @property
    def n(self) -> int:
        return len(self.names)

    @property
    def traded(self) -> np.ndarray:
        return self._keep("traded", lambda: self.trades > 0)

    @property
    def last(self) -> np.ndarray:
        """Row of the last trade of every coin (-1: none)."""
        def make():
            t = self.traded
            return np.where(t.any(axis=0), len(t) - 1 - np.argmax(t[::-1], axis=0), -1)
        return self._keep("last", make)

    @property
    def first(self) -> np.ndarray:
        def make():
            t = self.traded
            return np.where(t.any(axis=0), np.argmax(t, axis=0), len(t))
        return self._keep("first", make)

    @property
    def ended(self) -> np.ndarray:
        """Coins whose series stopped for good: no trade for longer than the hole that starts a
        new coin. A shorter silence at the end of the data is not known to be an end."""
        gap = CONFIG["identity"]["gap_days"] * 1440 // self.minutes
        return (self.last >= 0) & (self.last < len(self.times) - 1 - gap)

    @property
    def level(self) -> np.ndarray:
        """The last traded close, carried over at most the hole that would start a new coin. Whether
        the series has ended is not known on the day, so nothing is said about it here."""
        return self._keep("level", lambda: forward_fill(
            self.close, CONFIG["identity"]["gap_days"] * 1440 // self.minutes))

    def col(self, asset: int) -> int:
        """Column of an asset (its longest series), -1 if the market has none."""
        j = np.flatnonzero(self.asset == asset)
        return int(j[np.argmax((self.last - self.first)[j])]) if len(j) else -1

    def past(self, bars: int) -> np.ndarray:
        """Return over the last ``bars`` bars."""
        return self._keep(("past", bars), lambda: ratio(self.level, bars))

    def total(self, name: str, bars: int) -> np.ndarray:
        """Sum of a volume table over the last ``bars`` bars."""
        def make():
            x = self.more[name] if name in self.more else getattr(self, name)
            return rolling_sum(np.nan_to_num(x), bars)
        return self._keep((name, bars), make)

    def imbalance(self, bars: int) -> np.ndarray:
        """(bought minus sold by takers) over all dollar volume of the last ``bars`` bars."""
        def make():
            q = self.total("quote", bars)
            with np.errstate(invalid="ignore", divide="ignore"):
                return np.where(q > 0, 2 * self.total("buy", bars) / q - 1, np.nan
                                ).astype(np.float32)
        return self._keep(("imbalance", bars), make)

    def _keep(self, key, make):
        if key not in self._cache:
            self._cache[key] = make()
        return self._cache[key]

    def forget(self, *kinds) -> None:
        for k in [k for k in self._cache if isinstance(k, tuple) and (not kinds or k[0] in kinds)]:
            del self._cache[k]


def forward_fill(x: np.ndarray, most: int | None = None) -> np.ndarray:
    """The last finite value of each column, at most ``most`` rows old."""
    rows = np.arange(len(x), dtype=np.int32)[:, None]
    at = np.maximum.accumulate(np.where(np.isfinite(x), rows, 0), axis=0)
    out = np.take_along_axis(x, at, axis=0)
    if most is not None:
        out[rows - at > most] = np.nan
    return out


def ratio(level: np.ndarray, bars: int) -> np.ndarray:
    out = np.full(level.shape, np.nan, dtype=np.float32)
    with np.errstate(invalid="ignore", divide="ignore"):
        out[bars:] = level[bars:] / level[:-bars] - 1
    return out


def rolling_sum(x: np.ndarray, n: int) -> np.ndarray:
    """Sum of the last n rows; NaN before there are n."""
    c = np.cumsum(x, axis=0, dtype=np.float64)
    out = np.full(x.shape, np.nan, dtype=np.float32)
    out[n - 1] = c[n - 1]
    out[n:] = c[n:] - c[:-n]
    return out


def lagged(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(x.shape, np.nan, dtype=np.float32)
    out[n:] = x[:-n] if n else x
    return out


def to_days(b: Bars) -> Bars:
    """Daily bars, 00:00 to 24:00 UTC, from an hourly grid."""
    per = 1440 // b.minutes
    shape = (len(b.times) // per, per, b.n)

    def cut(x):
        return x[: shape[0] * per].reshape(shape)
    t = cut(b.traded)
    some = t.any(axis=1)
    first, last = np.argmax(t, axis=1), per - 1 - np.argmax(t[:, ::-1], axis=1)

    def pick(x, at):
        out = np.take_along_axis(cut(x), at[:, None, :], axis=1)[:, 0]
        return np.where(some, out, np.nan).astype(np.float32)
    with np.errstate(invalid="ignore"):
        high = np.where(some, np.where(t, cut(b.high), -np.inf).max(axis=1), np.nan)
        low = np.where(some, np.where(t, cut(b.low), np.inf).min(axis=1), np.nan)
    ends = slice(per - 1, shape[0] * per, per)
    return Bars(b.market, 1440, b.times[ends], b.names, b.asset, pick(b.open, first),
                high.astype(np.float32), low.astype(np.float32), pick(b.close, last),
                cut(b.quote).sum(axis=1), cut(b.buy).sum(axis=1), cut(b.trades).sum(axis=1),
                b.hs[ends], None if b.funding is None else cut(b.funding).sum(axis=1),
                {k: v[ends] for k, v in b.more.items() if k in LEVEL_TABLES},
                None if b.outage is None else b.outage[ends], b.continued)


LEVEL_TABLES = ("oi", "ls_all", "ls_top", "depth")          # a value at a time, not a sum


# ------------------------------------------------------------------------------------ world
@dataclass
class World:
    """Everything one run reads. ``short``: the source of 5-minute bars of perpetuals
    (``load(first row, row after the last) -> dict of tables``), or None."""

    spot: Bars | None
    um: Bars | None
    assets: list
    rf: pd.Series | None = None               # T-bill return a day, by day label
    usdt: pd.Series | None = None             # dollars per USDT, by day label
    drawn: dict = field(default_factory=dict)  # year -> assets whose trades and depth were drawn
    short: object = None
    fine_spot: object = None                  # the same source for spot, for waiting orders
    made_up: bool = True
    notes: dict = field(default_factory=dict)

    def __post_init__(self):
        self.universe = {}

    def code(self, name: str) -> int:
        return self.assets.index(name) if name in self.assets else -1

    def markets(self) -> list[Bars]:
        return [b for b in (self.spot, self.um) if b is not None]

    def days_of(self, b: Bars) -> Bars:
        return b._keep("days", lambda: to_days(b))


# --------------------------------------------------------------------------------- universe
@dataclass
class Universe:
    """Day x coin, what is known at the midnight that ends day d. ``cls`` -1: below the floor.
    ``priced``: there is an estimate of the spread at that moment. A coin without one is never
    eligible, with or without the filters, since its trades would be charged no spread."""

    eligible: np.ndarray
    before_flags: np.ndarray           # rules 1 to 3 alone: the builder asks before spreads exist
    priced: np.ndarray
    flagged: np.ndarray
    cls: np.ndarray
    beta: np.ndarray
    beta_btc: np.ndarray
    sigma: np.ndarray                  # of 30 daily returns, a year
    usual_hour: np.ndarray             # typical size of an hourly return
    usual_day: np.ndarray
    median_hour: np.ndarray            # dollar volume
    median_day: np.ndarray
    order: np.ndarray                  # largest order taken to have no impact, USD


def rolling_median(x: np.ndarray, n: int, least: int) -> np.ndarray:
    return pd.DataFrame(x).rolling(n, min_periods=least).median().to_numpy(dtype=np.float32)


def ranked(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(rank of every value in its row, median of the row) for non-negative float32 rows: one sort
    of integers that carry the position, twice as fast as argsort."""
    n = x.shape[1]
    keys = (x.view(np.int32).astype(np.int64) << 16) | np.arange(n)
    keys.sort(axis=1)
    order = keys & 0xFFFF
    rank = np.empty(x.shape, dtype=np.float32)
    np.put_along_axis(rank, order, np.arange(n, dtype=np.float32)[None, :], axis=1)
    mid = (keys[:, [(n - 1) // 2, n // 2]] >> 16).astype(np.int32).view(np.float32)
    return rank, mid.mean(axis=1)


def hour_statistics(b: Bars, volume: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Day x coin over the last 720 hours: rank correlation (Spearman) of dollar volume with the
    size of the hourly return, median size of the return, median hourly dollar volume."""
    n, shape = ELIG["hours"], volume.shape
    corr, move, hour = (np.full(shape, np.nan, dtype=np.float32) for _ in range(3))
    size, quote = np.nan_to_num(np.abs(b.past(1))).T.copy(), np.ascontiguousarray(b.quote.T)
    alive = np.isfinite(volume) & (volume >= ELIG["dollar_volume"] / 5)
    m, scale = (n - 1) / 2, n * (n * n - 1) / 12
    for t in np.flatnonzero(alive.any(axis=1)):
        cols, end = np.flatnonzero(alive[t]), 24 * t + 24
        ra, hour[t, cols] = ranked(quote[cols, end - n:end])
        rb, move[t, cols] = ranked(size[cols, end - n:end])
        corr[t, cols] = np.einsum("ij,ij->i", ra - m, rb - m) / scale
    return corr, move, hour


def _pre(b: Bars, d: Bars) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(rules 1 to 3 of the plan, median daily dollar volume, median daily trades)."""
    k = ELIG["days"]
    has = rolling_sum(d.traded.astype(np.float32), k) == k
    volume, trades = rolling_median(d.quote, k, k), rolling_median(d.trades, k, k)
    silent = rolling_sum((~b.traded).astype(np.float32), ELIG["hours"])[23::24]
    ok = has & b.traded[23::24] & (volume >= ELIG["dollar_volume"])
    ok &= (silent <= ELIG["hours_without_trade"] * ELIG["hours"]) & (trades >= ELIG["trades_a_day"])
    return ok, volume, trades


def _classes(w: World, pre: dict) -> np.ndarray:
    """Day x asset: 0 large, 1 middle, 2 small, by the rank of the asset's dollar volume (spot plus
    perpetual) among the assets above the floor on either market; -1 else."""
    size = max(len(w.days_of(b).times) for b in w.markets())
    total, some = np.zeros((size, len(w.assets))), np.zeros((size, len(w.assets)), dtype=bool)
    above = np.zeros_like(some)
    for b in w.markets():
        d = w.days_of(b)
        off = size - len(d.times)
        for j, a in enumerate(b.asset):
            total[off:, a] += d.quote[:, j]
            some[off:, a] |= d.traded[:, j]
            above[off:, a] |= pre[b.market][0][:, j]
    med = rolling_median(np.where(some, total, np.nan), CLS["days"], CLS["least"])
    med = np.where(above, med, np.nan)
    rank = np.argsort(np.argsort(np.where(np.isfinite(med), -med, np.inf), axis=1, kind="stable"),
                      axis=1)
    out = np.where(rank < CLS["large"], LARGE, np.where(rank < CLS["middle"], MIDDLE, SMALL))
    return np.where(np.isfinite(med), out, -1).astype(np.int8)


def _flags(d: Bars, pre: np.ndarray, cls: np.ndarray, corr: np.ndarray) -> np.ndarray:
    """Suspicious volume: volume that does not go with movement, or, in the small class alone, an
    odd size of trades (large and middle coins differ in it for honest reasons)."""
    with np.errstate(invalid="ignore", divide="ignore"):
        size = rolling_median(np.where(d.trades > 0, d.quote / d.trades, np.nan), ELIG["days"],
                              ELIG["days"])
        odd = corr < SUS["rank_correlation"]
        own = np.where(pre & (cls == SMALL), size, np.nan)
        some = np.isfinite(own).any(axis=1)
        mid = np.full(len(own), np.nan)
        mid[some] = np.nanmedian(own[some], axis=1)
        rel, f = own / mid[:, None], SUS["trade_size_factor"]
        odd |= (rel > f) | (rel < 1 / f)
    return pre & odd


def slopes(y: np.ndarray, x: np.ndarray, rows: np.ndarray) -> np.ndarray:
    """Slope of every column of ``y`` on ``x`` over the plan's window, at ``rows`` of the 4-hour
    grid, cut and drawn a quarter of the way to 1; 1 where there are too few values."""
    n = BETA["days"] * 24 // BETA["bar_hours"]
    ok = np.isfinite(y) & np.isfinite(x)[:, None]
    yy, xx = np.where(ok, y, 0.0).astype(float), np.where(ok, np.nan_to_num(x)[:, None], 0.0)

    def window(v):
        c = np.vstack([np.zeros((1, v.shape[1])), np.cumsum(v, axis=0, dtype=float)])
        return c[rows + 1] - c[np.maximum(rows + 1 - n, 0)]
    m, sx, sy, sxy, sxx = (window(v) for v in (ok, xx, yy, xx * yy, xx * xx))
    with np.errstate(invalid="ignore", divide="ignore"):
        b = (sxy - sx * sy / m) / (sxx - sx * sx / m)
    b = np.where((m >= BETA["least"]) & np.isfinite(b), b, 1.0)
    b = np.clip(b, BETA["low"], BETA["high"])
    return (b + BETA["shrink"] * (1 - b)).astype(np.float32)


def four_hour_returns(b: Bars) -> np.ndarray:
    return ratio(b.level[3::4], 1)


def _universe(w: World, b: Bars, pre: tuple, cls_asset: np.ndarray) -> Universe:
    d, (ok, volume, _) = w.days_of(b), pre
    size = len(d.times)
    cls = np.where(ok, cls_asset[-size:][:, b.asset], -1).astype(np.int8)
    corr, move, hour = hour_statistics(b, volume)
    flagged = _flags(d, ok, cls, corr)
    priced = np.isfinite(b.hs[23::24][:size])
    el = ok & priced & ~flagged
    r4 = four_hour_returns(b)
    force = np.vstack([np.zeros((1, b.n), dtype=bool), el[:-1]]).repeat(6, axis=0)
    with np.errstate(invalid="ignore"):
        usable = force & np.isfinite(r4)
        count = usable.sum(axis=1)
        market = np.where(count > 0, np.where(usable, r4, 0).sum(axis=1) / np.maximum(count, 1),
                          np.nan)
    ends = np.arange(size) * 6 + 5
    btc = b.col(w.code(CONFIG["bitcoin"]))
    daily = d.past(1)
    shape = (size, b.n)
    o = CONFIG["order"]
    return Universe(
        el, ok, priced, flagged, cls, slopes(r4, market, ends),
        slopes(r4, r4[:, btc], ends) if btc >= 0 else np.ones(shape, np.float32),
        pd.DataFrame(daily).rolling(30, min_periods=30).std().to_numpy(np.float32) * np.sqrt(365),
        1.4826 * move, 1.4826 * rolling_median(np.abs(daily), 30, 30), hour, volume,
        np.minimum(o["share_of_volume"] * volume, o["most_usd"]))


def universe(w: World, with_flagged: bool = False) -> dict[str, Universe]:
    """market -> :class:`Universe`. Order of the rules: floor and age, then classes, then the
    filters against made volume (one of them needs the class). ``with_flagged``: keep
    those coins."""
    if not w.universe:
        pre = {b.market: _pre(b, w.days_of(b)) for b in w.markets()}
        cls = _classes(w, pre)
        w.universe = {b.market: _universe(w, b, pre[b.market], cls) for b in w.markets()}
    if not with_flagged:
        return w.universe
    return {k: replace(u, eligible=u.before_flags & u.priced) for k, u in w.universe.items()}


def day_of(rows: np.ndarray, minutes: int) -> np.ndarray:
    """The universe row in force for signals on ``rows`` of a grid (-1: before the first)."""
    per = 1440 // minutes
    return (np.asarray(rows) + 1) // per - 1
