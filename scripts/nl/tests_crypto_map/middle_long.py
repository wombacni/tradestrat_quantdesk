"""The cells of the middle and long level that choose coins: T2, T3, B1 to B7, K1 to K6.

One function per family, all on a :class:`crypto_base.readings.View`. Rows are decisions (every four
hours, every day) or, for events, every hour. Trend books, drawdown rules and D are in ``trend``,
pairs in ``pairs``, broken levels and the geometry tests in ``geometry``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from crypto_base import readings as rd
from crypto_base import stats
from crypto_base import world as wd
from crypto_base.settings import CONFIG as BASE
from crypto_base.world import LARGE, MIDDLE, SMALL, World

from . import measure as ms
from .settings import CONFIG, C, Cell, bars, minutes

BTC_MONTHS = [pd.Timestamp(x) for x in BASE["bitcoin_volume_inflated"]]


class Bench:
    """One market at one level: its bars, its universe, the views on decisions and on every hour."""

    def __init__(self, w: World, market: str, level: str, early=False, end="last_close",
                 flagged=False, only=None, start=None, calm=False):
        self.w, self.market, self.level = w, market, level
        hourly = w.spot if market == "spot" else w.um
        self.hourly, self.b = hourly, hourly if level == "middle" else w.days_of(hourly)
        self.u = wd.universe(w, flagged)[market]
        self.btc, self.eth = (hourly.col(w.code(BASE[k])) for k in ("bitcoin", "ether"))
        first = BASE["perpetuals_from"] if market == "um" else rd.first_broad_month(self.b, self.u)
        self.start = pd.Timestamp(start or first)
        self.early, self.end = early, end
        self.only = only(hourly) if callable(only) else only
        self.calm = calm
        self.rows = rd.signal_rows(self.b, level, start=self.start, calm=calm)
        self.v = self.view(self.rows)
        self.clock = ms.Clock(self.b.times[self.rows], level)
        self._all = None

    def view(self, rows: np.ndarray) -> rd.View:
        return rd.View(self.b, self.u, self.level, rows, self.early, self.end, self.only)

    @property
    def every(self) -> tuple[rd.View, ms.Clock]:
        """View and clock on every bar (events of the middle level come every hour)."""
        if self.level == "long":
            return self.v, self.clock
        if self._all is None:
            rows = rd.signal_rows(self.b, self.level, step=60, start=self.start, calm=self.calm)
            self._all = self.view(rows), ms.Clock(self.b.times[rows], self.level)
        return self._all

    def forget(self, *kinds) -> None:
        """Drop tables that can be computed again (all, or those of some kinds)."""
        for v in (self.v, self._all[0] if self._all else None):
            if v is not None:
                for k in [k for k in v.cache if not kinds or k[0] in kinds]:
                    del v.cache[k]
                if not kinds:
                    v.out.cache.clear()
        if not kinds:
            self.b.forget()

    def without_btc(self, use: np.ndarray, view: rd.View) -> np.ndarray:
        """Bitcoin leaves cells on volume in the months of its zero-fee offer."""
        if self.btc < 0:
            return use
        t = self.b.times[view.rows]
        out = use.copy()
        out[(t >= BTC_MONTHS[0]) & (t < BTC_MONTHS[1] + pd.Timedelta(days=1)), self.btc] = False
        return out

    def small_years(self, view: rd.View) -> np.ndarray:
        """Per row: the year has enough small coins a day to be measured."""
        year = self.b.times[view.rows].year
        count = pd.Series((view.use & (view.cls == SMALL)).sum(axis=1), index=year)
        good = count.groupby(level=0).mean() >= BASE["small_measurable"]
        return good.reindex(year).to_numpy(bool)

    def drawn(self, view: rd.View) -> np.ndarray:
        """Coins whose trades by size and depth were drawn for the year of the row."""
        year = self.b.times[view.rows].year.to_numpy()
        out = np.zeros(view.use.shape, dtype=bool)
        for y, mask in self.w.drawn.items():
            out[year == y] = mask[self.b.asset]
        return out


# ---------------------------------------------------------------------------------- groups
def by_signal(bench: Bench, cell: Cell, x: np.ndarray, use=None, small=False, back=None,
              n: int = 5, among=None, arm=None, keep=False) -> ms.Result:
    """Top minus bottom n-tile of a signal (rows x coins)."""
    use = bench.v.use if use is None else use
    top, bottom = rd.outer(x, use, n, small, among)
    return groups(bench, cell, top, bottom, use, back, arm, keep, own=use is not bench.v.use)


def groups(bench: Bench, cell: Cell, top, bottom, use, back=None, arm=None, keep=False,
           own=False) -> ms.Result:
    """``own``: the readings compare with the coins of ``use`` only."""
    v, out = bench.v, ms.Result(cell)
    for k, name in enumerate(cell.readings):
        e = _own(v, name, cell.h, back, use) if own else v.reading(name, cell.h, back)
        out.samples.append(ms.spread(bench.clock, top, bottom, e, use, v.cls, arm, seed=k))
    e = rd.e_vol(v.f(cell.h), use, v.u.sigma[v.day]) if own else v.e_vol(cell.h)
    out.vol = ms.spread(bench.clock, top, bottom, e, use, v.cls, arm, lean=True)
    out.beside = {k: ms.spread(bench.clock, top, bottom, x, use, v.cls, arm, lean=True)
                  for k, x in plain_returns(bench, v, cell.h)}
    if keep:
        out.held = {1: (bench, v.rows, top if arm is None else top & (arm == 0)[:, None]),
                    -1: (bench, v.rows, bottom if arm is None else top & (arm == 1)[:, None])}
        out.tails = _tails(v, cell, top, bottom, use, out.samples[0].estimate())
    return out


def plain_returns(bench: Bench, v: rd.View, h: int) -> tuple:
    return ("raw", v.f(h)), ("net_of_bitcoin", v.net_of_bitcoin(h, bench.btc))


def _own(v: rd.View, name: str, h: int, back, use) -> np.ndarray:
    f = v.f(h)
    if name == "e1":
        return rd.e1(f, use, v.cls)
    e = rd.eb(f, use, v.beta)
    return e if name == "eb" else rd.e2(e, use, rd.tiles(v.at(v.b.past(back)), use))


def _tails(v, cell, top, bottom, use, est) -> dict:
    e = v.reading(cell.readings[0] if cell.readings[0] in ("e1", "eb") else "eb", cell.h)
    sign = 1.0 if est >= 0 else -1.0
    a, b = (top, bottom) if est >= 0 else (bottom, top)
    # the second number, turned round, is what a short of the other group would have made
    return stats.tails(e[a & use], e[b & use], 1.0) | {
        "direction": sign, "held": float(np.nanmean(e[a & use])) if (a & use).any() else np.nan,
        "other_group": float(np.nanmean(e[b & use])) if (b & use).any() else np.nan}


def strength(b: Bench, c: Cell, keep=False) -> ms.Result:                          # T2
    return by_signal(b, c, b.v.at(b.b.past(c.of["n"])), keep=keep)


def against_bitcoin(b: Bench, c: Cell, keep=False) -> ms.Result:                   # T3
    past = b.v.at(b.b.past(c.of["n"]))
    x = past - b.u.beta_btc[b.v.day] * past[:, [b.btc]]
    arm = None
    if c.of.get("filter"):
        level = pd.Series(b.b.level[:, b.btc])
        mean = level.rolling(C["T3"]["filter"]["mean_days"]).mean()
        up = (level > mean).to_numpy()
        arm = np.where(mean.notna(), np.where(up, 0, 1), -1)[b.rows]
    return by_signal(b, c, x, arm=arm, keep=keep)


def imbalance(b: Bench, c: Cell, keep=False) -> ms.Result:                         # B1
    use = b.without_btc(b.v.use, b.v)
    return by_signal(b, c, b.v.at(b.b.imbalance(c.of["n"])), use, back=c.of["n"], keep=keep)


def divergence(b: Bench, c: Cell, keep=False) -> ms.Result:                        # B2
    n, use = c.of["n"], b.without_btc(b.v.use, b.v)
    third = rd.tiles(b.v.at(b.b.past(n)), use, 3)
    inside = use & (third == (0 if c.of["end"] == "fallen" else 2))
    x = b.v.at(b.b.imbalance(n))
    top, bottom = rd.outer(x, inside, 3, among=use)
    return groups(b, c, top, bottom, use, back=n, keep=keep, own=True)


QUADRANTS = {"new_longs": (2, 2), "shorts_closing": (2, 0), "new_shorts": (0, 2),
             "longs_closing": (0, 0)}


def positioning(b: Bench, c: Cell, keep=False) -> ms.Result:                       # B4
    v, k = b.v, C["B4"]
    back_ratio, back_funding = (bars(k[x], b.level) for x in ("back_ratio", "back_funding"))
    if "quadrant" in c.of:
        n = bars(k["n"], b.level)
        change = v.at(wd.ratio(b.b.more["oi"], n))
        use = v.use & np.isfinite(change)
        r, o = QUADRANTS[c.of["quadrant"]]
        pick = (rd.tiles(v.at(b.b.past(n)), use, 3) == r) & (rd.tiles(change, use, 3) == o)
        g = BASE["groups"]
        fine = (pick.sum(axis=1) >= g["least_group"]) & (use.sum(axis=1) >= g["least"])
        pick &= fine[:, None]
        return groups(b, c, pick, use & ~pick & fine[:, None], use, back=n, keep=keep, own=True)
    if c.of["signal"] == "funding":
        x, back = v.at(wd.rolling_sum(b.b.funding, back_funding)), back_funding
        x = np.where(v.at(b.b.traded | np.isfinite(b.b.level)), x, np.nan)
    else:
        x, back = v.at(b.b.more["ls_all"]), back_ratio
        if c.of["signal"] == "top_over_all":
            x = v.at(b.b.more["ls_top"]) / x
    return by_signal(b, c, x, v.use & np.isfinite(x), back=back, keep=keep)


def resting(b: Bench, c: Cell, keep=False) -> ms.Result:                           # B6
    v = b.v
    use = v.use & b.drawn(v) & (b.b.times[v.rows] >= pd.Timestamp(C["B6"]["from"]))[:, None]
    x = v.at(b.b.more["depth"])
    return by_signal(b, c, x, use & np.isfinite(x), back=bars(C["B6"]["back"], b.level), keep=keep)


def by_size(net, vol, net10, vol10, net100, vol100, large) -> np.ndarray:
    """Imbalance of large orders minus that of the rest; the cut depends on the size class."""
    big, bigv = np.where(large, net100, net10), np.where(large, vol100, vol10)
    with np.errstate(invalid="ignore", divide="ignore"):
        x = big / bigv - (net - big) / (vol - bigv)
    return np.where((bigv > 0) & (vol - bigv > 0), x, np.nan)


def large_orders(b: Bench, c: Cell, keep=False) -> ms.Result:                      # B7
    v = b.v
    t = [v.at(b.b.total(k, c.of["n"])) for k in ("net", "vol", "net10", "vol10", "net100",
                                                  "vol100")]
    x = by_size(*t, v.cls == LARGE)
    use = b.without_btc(v.use & b.drawn(v), v)
    return by_signal(b, c, x, use & np.isfinite(x), back=c.of["n"], keep=keep)


# ---------------------------------------------------------------------------------- events
def climax_marks(ret, usual, quote, median_hour, share_bought, side: str):
    """(marks of a climax, moves of the same direction and size without volume or one side,
    size of the move in usual hours)."""
    k, sign = C["B3"], -1.0 if side == "selling" else 1.0
    with np.errstate(invalid="ignore", divide="ignore"):
        size = sign * ret / usual
        with_side = 1 - share_bought if side == "selling" else share_bought
        far, heavy = size >= k["usual_hours"], quote >= k["volume"] * median_hour
        pushed = with_side >= k["one_sided"]
    return far & heavy & pushed, (size >= k["usual_hours"] - k["match"]) & ~heavy & ~pushed, size


def _hourly_climax(b: Bench, side: str):
    v, _ = b.every
    q = v.at(b.b.quote)
    with np.errstate(invalid="ignore", divide="ignore"):
        share = v.at(b.b.buy) / q
    return climax_marks(v.at(b.b.past(1)), b.u.usual_hour[v.day], q, b.u.median_hour[v.day],
                        share, side)


def climax(b: Bench, c: Cell, keep=False) -> ms.Result:                            # B3
    v, clock = b.every
    use, silence = b.without_btc(v.use, v), bars(C["B3"]["silence"], b.level)
    hit, plain, size = _hourly_climax(b, c.of["side"])
    r, k = ms.once(hit & use, silence)
    r2, k2 = ms.once(plain & use, silence)
    e, by_vol = v.eb(c.h), v.e_vol(c.h)
    t = b.b.times[v.rows]
    key = (t.year * 12 + t.month).to_numpy() * 3
    less, less_vol = (ms.matched(key[r] + v.cls[r, k], size[r, k], key[r2] + v.cls[r2, k2],
                                 size[r2, k2], y[r2, k2], C["B3"]["match"]) for y in (e, by_vol))
    out = ms.Result(c, [ms.events(clock, r, k, e, use, v.cls, less=less)])
    out.vol = _against_volatility(clock, v, r, k, c.h, less=less_vol)
    out.beside = _events_plain(b, clock, v, r, k, c.h)          # the events alone, no matched moves
    return _kept(out, b, v, r, k, e, keep)


def forced(b: Bench, c: Cell, keep=False) -> ms.Result:                            # B3L
    v, clock = b.every
    use = b.without_btc(v.use, v)
    hit, _, _ = _hourly_climax(b, "selling")
    r, k = ms.once(hit & use, bars(C["B3"]["silence"], b.level))
    change = v.at(wd.ratio(b.b.more["oi"], 1))[r, k]
    arm = np.where(change <= -C["B3L"]["fall"], 0, np.where(change > -C["B3L"]["no_fall"], 1, -1))
    e = v.eb(c.h)
    out = ms.Result(c, [ms.events(clock, r, k, e, use, v.cls, arm)])
    out.vol = _against_volatility(clock, v, r, k, c.h, arm)
    out.beside = _events_plain(b, clock, v, r, k, c.h, arm)
    return _kept(out, b, v, r, k, e, keep, arm)


def _against_volatility(clock, v, r, k, h, arm=None, less=0.0):
    """The events read against coins of the same volatility class."""
    s, x = clock.sample(), v.e_vol(h)[r, k] - less
    for a in (0, 1) if arm is not None else (0,):
        at = np.ones(len(r), dtype=bool) if arm is None else arm == a
        s.add(clock.unit[r[at]], x[at], a)
    return s


def _events_plain(b: Bench, clock, v, r, k, h, arm=None) -> dict:
    return {name: ms.by_arm(clock, clock.unit[r], x[r, k], arm)
            for name, x in plain_returns(b, v, h)}


def _kept(out: ms.Result, b: Bench, v, r, k, e, keep, arm=None) -> ms.Result:
    if keep:
        def mask(at):
            m = np.zeros(v.use.shape, dtype=bool)
            m[r[at], k[at]] = True
            return m
        first = np.ones(len(r), dtype=bool) if arm is None else arm == 0
        out.held = {1: (b, v.rows, mask(first))}
        if arm is not None:
            out.held[-1] = (b, v.rows, mask(arm == 1))
        sign = 1.0 if out.samples[0].estimate() >= 0 else -1.0
        out.tails = stats.tails(e[r[first], k[first]], None if arm is None else
                          e[r[arm == 1], k[arm == 1]], sign) | {"direction": sign}
    return out


def broken(b: Bench, c: Cell, found: dict, keep=False) -> ms.Result:               # B5
    """``found``: way -> (rows of the hourly table, coins), from ``geometry.scan``."""
    v, clock = b.every
    use = b.without_btc(v.use, v)
    at = np.full(len(b.b.times), -1)
    at[v.rows] = np.arange(len(v.rows))
    r, k = found[c.of["way"]]
    r = at[r]
    ok = r >= 0
    r, k = r[ok], k[ok]
    ok = use[r, k]
    r, k = r[ok], k[ok]
    back = bars(C["B5"]["back"], b.level)
    es = [v.reading(x, c.h, back) for x in c.readings]
    out = ms.Result(c, [ms.events(clock, r, k, e, use, v.cls, seed=i) for i, e in enumerate(es)])
    out.vol = _against_volatility(clock, v, r, k, c.h)
    out.beside = _events_plain(b, clock, v, r, k, c.h)
    return _kept(out, b, v, r, k, es[0], keep)


# ----------------------------------------------------------------------------- small coins
def _small(b: Bench, view=None) -> np.ndarray:
    v = view or b.v
    return v.use & (v.cls == SMALL) & b.small_years(v)[:, None]


def basket(f: np.ndarray, use: np.ndarray) -> np.ndarray:
    return rd.market_mean(f, use)


def class_series(b: Bench) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(4-hour returns of the large class, of the small class, day x 1 beta of small on large)."""
    r4 = wd.four_hour_returns(b.hourly)
    day = np.repeat(np.arange(len(b.u.eligible)), 6) - 1           # known at the bar's start
    ok = np.isfinite(r4) & np.where(day[:, None] >= 0, b.u.eligible[np.maximum(day, 0)], False)
    cls = b.u.cls[np.maximum(day, 0)]
    large, small = (basket(r4, ok & (cls == g)) for g in (LARGE, SMALL))
    ends = np.arange(len(b.u.eligible)) * 6 + 5
    return large, small, wd.slopes(small[:, None], large, ends)[:, 0]


def large_lead_state(b: Bench, n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(return of the large class over the last n bars, top fifth of its own past, bottom fifth)."""
    k, v = C["K1"], b.v
    past = basket(v.at(b.b.past(n)), v.use & (v.cls == LARGE))
    per = 1440 // minutes("4h") if b.level == "middle" else 1
    days = k["days_long"] if n * b.b.minutes >= 1440 else k["days"]
    return (past, *ms.rolling_share(past, days * per, k["share"]))


def large_lead(b: Bench, c: Cell, keep=False) -> ms.Result:                        # K1
    v, small = b.v, _small(b)
    _, high, low = large_lead_state(b, c.of["n"])
    f = v.f(c.h)
    beta = class_series(b)[2][v.day]
    x = basket(f, small) - beta * basket(f, v.use & (v.cls == LARGE))
    out = ms.Result(c, [ms.shifted(b.clock, x, ms.states(high, low), 42, 500, c.h)])
    out.beside = {k: ms.by_arm(b.clock, b.clock.unit, basket(y, small), ms.states(high, low))
                  for k, y in plain_returns(b, v, c.h)}
    if keep:
        out.held = {s: (b, v.rows, small & m[:, None]) for s, m in ((1, high), (-1, low))}
    return out


def late_followers(b: Bench, c: Cell, keep=False) -> ms.Result:                    # K1b
    v, small = b.v, _small(b)
    past, high, _ = large_lead_state(b, c.of["n"])
    lag = v.at(b.b.past(c.of["n"])) - v.beta * past[:, None].astype(np.float32)
    use = small & high[:, None] & np.isfinite(lag)
    _, late = rd.outer(lag, use, small=True)
    rest = use & ~late & late.any(axis=1)[:, None]
    return groups(b, c, late, rest, small, keep=keep)


def extremes(b: Bench, c: Cell, keep=False) -> ms.Result:                          # K2
    v, small = b.v, _small(b)
    x = v.at(b.b.past(bars(C["K2"]["n"], b.level)))
    use = small & np.isfinite(x)
    order = np.argsort(np.where(use, -x if c.of["end"] == "best" else x, np.inf), axis=1,
                       kind="stable")
    rank = np.argsort(order, axis=1)
    pick = use & (rank < C["K2"]["pick"]) & (
        use.sum(axis=1) >= BASE["groups"]["small_least"])[:, None]
    # against the small class: every reading is already relative, so the rest is the other arm
    return groups(b, c, pick, use & ~pick & pick.any(axis=1)[:, None], use, keep=keep)


def quiet_volume(b: Bench, c: Cell, keep=False) -> ms.Result:                      # K5
    v, clock = b.every
    k, day = C["K5"], bars("24h", b.level)
    small = _small(b, v)
    with np.errstate(invalid="ignore"):
        hit = (v.at(b.b.total("quote", day)) >= k["volume"] * b.u.median_day[v.day]) & (
            np.abs(v.at(b.b.past(day))) <= b.u.usual_day[v.day])
    r, i = ms.once(hit & small, bars(k["silence"], b.level))
    arm = None
    if c.of.get("split"):
        daily = b.w.days_of(b.hourly).imbalance(1)
        usual = wd.rolling_median(daily, 30, 30)[v.day]
        with np.errstate(invalid="ignore"):
            above = v.at(b.b.imbalance(day)) - usual
        arm = np.where(np.isfinite(above), np.where(above > 0, 0, 1), -1)[r, i]
    es = [v.reading(x, c.h) for x in c.readings]
    out = ms.Result(c, [ms.events(clock, r, i, e, small, v.cls, arm, seed=j)
                        for j, e in enumerate(es)])
    out.vol = _against_volatility(clock, v, r, i, c.h, arm)
    out.beside = _events_plain(b, clock, v, r, i, c.h, arm)
    return _kept(out, b, v, r, i, es[0], keep, arm)


def weekend(b: Bench, c: Cell, keep=False) -> ms.Result:                           # K4, middle
    v = b.v
    t = b.b.times[v.rows]
    midnight = np.asarray(t.hour == 0)
    x = np.where(midnight, basket(v.f(c.h), _small(b)), np.nan)
    late = np.asarray(t.day_of_week >= 5)
    arm = np.where(midnight, np.where(late, 0, 1), -1)
    out = ms.Result(c, [ms.dealt_in_unit(b.clock, x, arm, b.clock.unit)])
    out.beside = {k: ms.dealt_in_unit(
        b.clock, np.where(midnight, basket(y, _small(b)), np.nan), arm, b.clock.unit)
        for k, y in plain_returns(b, v, c.h)}
    if keep:
        out.held = {s: (b, v.rows, _small(b) & (arm == a)[:, None]) for s, a in ((1, 0), (-1, 1))}
    return out


def premium(b: Bench, c: Cell, keep=False) -> ms.Result:                           # K6
    v, small = b.v, _small(b)
    if "signal" not in c.of:
        good = b.small_years(v)[:, None]
        large, k = v.use & (v.cls == LARGE) & good, ms.Result(c)
        k.samples.append(ms.spread(b.clock, small, large, v.f(c.h), small | large, v.cls,
                                   one_class=True))
        k.vol = ms.spread(b.clock, small, large, v.e_vol(c.h), small | large, v.cls, lean=True)
        k.beside = {name: ms.spread(b.clock, small, large, x, small | large, v.cls, lean=True)
                    for name, x in plain_returns(b, v, c.h)}
        if keep:
            k.held = {1: (b, v.rows, small), -1: (b, v.rows, large)}
        return k
    k = C["K6"]
    if c.of["signal"] == "lottery":
        x = pd.DataFrame(b.b.past(1)).rolling(k["lottery_days"]).max().to_numpy(np.float32)
    else:
        with np.errstate(invalid="ignore", divide="ignore"):
            each = np.where(b.b.quote > 0, np.abs(b.b.past(1)) / b.b.quote, np.nan)
        x = pd.DataFrame(each).rolling(k["illiquid_days"], min_periods=25).mean().to_numpy()
    return by_signal(b, c, v.at(x), small, small=True, keep=keep)


def listings(b: Bench, perp: wd.Bars | None, after: int) -> tuple[np.ndarray, np.ndarray]:
    """(daily rows, coins) of the signals of K3. ``after`` 1 or 7: end of the first or seventh day
    of a new spot pair, with a median daily volume since then above the floor. 0: end of the first
    day of the first perpetual on a coin with 30 days of spot."""
    d, rows, cols = b.b, [], []
    floor = BASE["eligible"]["dollar_volume"]
    if after:
        new = ~d.continued if d.continued is not None else np.ones(d.n, dtype=bool)
        for i in np.flatnonzero(new & (d.first > 0) & (d.first < len(d.times))):
            t = d.first[i] + after - 1
            if t < len(d.times) and np.isfinite(d.hs[t, i]) and np.median(
                    d.quote[d.first[i]: t + 1, i]) >= floor:                 # and has a spread
                rows.append(t)
                cols.append(i)
        return np.array(rows, dtype=int), np.array(cols, dtype=int)
    if perp is None:
        return np.zeros(0, dtype=int), np.zeros(0, dtype=int)
    p = b.w.days_of(perp)
    shift = len(d.times) - len(p.times)                             # both end on the same day
    for a in np.unique(p.asset):
        j = np.flatnonzero((p.asset == a) & (p.first < len(p.times)))
        i = np.flatnonzero(d.asset == a)
        if len(j) and len(i):
            t = int(p.first[j].min()) + shift
            live = i[(d.first[i] + C["K3"]["spot_days"] <= t) & (d.last[i] >= t)]
            if p.first[j].min() > 0 and len(live) and b.u.eligible[t, live[0]]:
                rows.append(t)
                cols.append(live[0])
    return np.array(rows, dtype=int), np.array(cols, dtype=int)


def new_listing(b: Bench, c: Cell, keep=False) -> ms.Result:                       # K3
    v = b.v
    at = np.full(len(b.b.times), -1)
    at[v.rows] = np.arange(len(v.rows))
    r, k = listings(b, b.w.um, c.of["after"])
    r = at[r]
    r, k = r[r >= 0], k[r >= 0]
    pool = v.use & ((v.cls == MIDDLE) | (v.cls == SMALL)) & b.small_years(v)[:, None]
    f, own = v.f(c.h), ms.Result(c)
    mean, market = basket(f, pool), rd.market_mean(f, v.use)
    s1, s2 = b.clock.sample(), b.clock.sample()
    for s, less, beta in ((s1, mean, None), (s2, market, b.u.beta[v.day])):
        # a coin without 60 days of history has a beta of 1
        e = f - (less[:, None] if beta is None else beta * less[:, None])
        x = e[r, k]
        mu, var = _pool_moments(e, pool, r)
        s.add(b.clock.unit[r], np.where(np.isfinite(mu), x, np.nan), 0, mu, var)
        if stats.deals_wanted():
            dealer = stats.Dealer([BASE["seed"], c.of["after"], c.h])
            for row in r[np.isfinite(mu) & np.isfinite(x)]:
                y = e[row, pool[row] & np.isfinite(e[row])]
                s.deal(0, b.clock.unit[row], dealer.pick(y))
    own.samples = [s1, s2]
    own.beside = _events_plain(b, b.clock, v, r, k, c.h)
    if keep:
        mask = np.zeros(v.use.shape, dtype=bool)
        mask[r, k] = True
        own.held = {1: (b, v.rows, mask)}
    return own


def _pool_moments(e, pool, rows) -> tuple[np.ndarray, np.ndarray]:
    k = pool[rows] & np.isfinite(e[rows])
    n, v = np.maximum(k.sum(axis=1), 1), np.where(k, e[rows], 0.0).astype(float)
    m = v.sum(axis=1) / n
    return np.where(k.any(axis=1), m, np.nan), np.maximum((v * v).sum(axis=1) / n - m * m, 0)


# ------------------------------------------------------------------------------------- all
FAMILIES = {"T2": strength, "T3": against_bitcoin, "B1": imbalance, "B2": divergence,
            "B3": climax, "B3L": forced, "B4": positioning, "B6": resting, "B7": large_orders,
            "K1": large_lead, "K1b": late_followers, "K2": extremes, "K3": new_listing,
            "K4": weekend, "K5": quiet_volume, "K6": premium}
ON_PERPETUALS = ("B3L", "B4", "B6")


def market_of(cell: Cell) -> str:
    return "um" if cell.family in ON_PERPETUALS else "spot"


def run(w: World, cells: list[Cell], found: dict | None = None, keep=False, other=False,
        **variant) -> dict[str, ms.Result]:
    """All cells of the two levels that this module knows. ``other``: on the other market."""
    out = {}
    for level in ("middle", "long"):
        for market in ("spot", "um"):
            mine = [c for c in cells if c.level == level and (c.family in FAMILIES or
                                                              c.family == "B5")
                    and (market_of(c) != market if other else market_of(c) == market)]
            if other:
                mine = [c for c in mine if c.family not in (*ON_PERPETUALS, "K3", "B7", "B5")]
            if not mine or (w.spot if market == "spot" else w.um) is None:
                continue
            b = Bench(w, market, level, **variant)
            if not len(b.rows):
                out |= {c.name: ms.Result(c, [b.clock.sample() for _ in c.readings])
                        for c in mine}
                continue
            family = None
            for c in mine:
                if c.family != family:
                    b.forget("e2", "fifth")
                    family = c.family
                if c.family == "B5":
                    out[c.name] = broken(b, c, found.broken, keep)
                else:
                    out[c.name] = FAMILIES[c.family](b, c, keep)
            b.forget()
    return out


__all__ = ["CONFIG", "Bench", "run"]
