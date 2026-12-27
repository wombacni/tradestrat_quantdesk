"""The 37 cells of the short level, on 5-minute bars of the perpetuals, month by month.

A decision every 15 minutes, events on every bar, fill at the open of the bar that starts 5 minutes
after the signal bar ended. Every p-value is about the group held LONG, after a round trip at 5 bp a
side and the half-spread: ``net[+1]`` holds the group with the high signal (or the event coins),
``net[-1]`` the other one. The difference before costs is kept beside it (``samples``).

Placebo: a coin's whole day of picks goes to another eligible coin of its class. The mean and
variance over all such exchanges are exact (``stats.deal_days``).
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np
import pandas as pd
from crypto_base import costs, stats
from crypto_base import readings as rd
from crypto_base import world as wd
from crypto_base.settings import CONFIG as BASE
from crypto_base.world import LARGE, SMALL, World

from . import measure as ms
from .middle_long import BTC_MONTHS, by_size, climax_marks
from .settings import C, Cell, bars

LEVEL = BASE["levels"]["short"]
DAY = 288                                                   # 5-minute bars
FEE = rd.fee(BASE["short_fee"])


class Month:
    """The tables of one month with what lies before and after it. Row 0 of a table is the bar
    ``first - before`` of the source."""

    def __init__(self, run: Run, first: int, stop: int):
        self.run, src = run, run.src
        before, after = 2 * DAY, 48 + 2 + LEVEL["wait"] // 5 + 1
        self.lo, self.hi = max(first - before, 0), min(stop + after, len(src.times))
        t = src.load(self.lo, self.hi)
        self.t, self.traded = t, t["trades"] > 0
        self.rows = np.arange(self.lo, self.hi)
        self.own = slice(first - self.lo, stop - self.lo)    # the month itself
        u, day = run.u, wd.day_of(self.rows, 5)
        self.day = np.clip(day, 0, len(u.eligible) - 1)
        self.cols = np.asarray(src.cols)
        self.use = u.eligible[self.day][:, self.cols] & (day >= 0)[:, None]
        self.cls, self.beta = u.cls[self.day][:, self.cols], u.beta[self.day][:, self.cols]
        self.level = wd.forward_fill(t["close"], BASE["identity"]["gap_days"] * DAY)
        self.times = src.times[self.lo: self.hi]
        self.hs = costs.charged(run.hs_day, costs.last_bars(t["gap"]), day)
        hour = (self.rows + 1) // 12 - 1
        paid = np.where(hour[:, None] >= 0, run.paid[np.maximum(hour, 0)], 0.0)
        ended = run.ended & (run.last_row < self.hi)
        self.fills = rd.fills(t["open"], t["close"], self.traded, ended, LEVEL["wait"] // 5,
                              self.hs, paid, run.end)
        self.offset = 1 if run.early else 2
        self.cache: dict = {}

    def keep(self, key, make):
        if key not in self.cache:
            self.cache[key] = make()
        return self.cache[key]

    def past(self, n: int):
        return self.keep(("past", n), lambda: wd.ratio(self.level, n))

    def total(self, name: str, n: int):
        return self.keep((name, n), lambda: wd.rolling_sum(np.nan_to_num(self.t[name]), n))

    def imbalance(self, n: int):
        def make():
            q = self.total("quote", n)
            with np.errstate(invalid="ignore", divide="ignore"):
                return np.where(q > 0, 2 * self.total("buy", n) / q - 1, np.nan)
        return self.keep(("imbalance", n), make)

    def f(self, h: int):
        return self.keep(("f", h), lambda: self.fills.forward(self.offset, h, self.offset - 1))

    def net_of_bitcoin(self, h: int):
        def make():
            f, j = self.f(h), self.run.btc
            return f - self.run.u.beta_btc[self.day][:, self.cols] * f[:, [j]] if j >= 0 else \
                np.full(f.shape, np.nan, dtype=np.float32)
        return self.keep(("btc", h), make)

    def plain(self, h: int) -> tuple:
        return ("raw", self.f(h)), ("net_of_bitcoin", self.net_of_bitcoin(h))

    def cost(self, h: int):
        """Fees at 5 bp a side and the half-spread at entry and exit, per signal row."""
        def make():
            a, out = self.offset - 1, np.full(self.hs.shape, np.nan, dtype=np.float32)
            m = len(out) - a - h
            out[:m] = 2 * FEE + self.hs[a: a + m] + self.hs[a + h: a + h + m]
            return out
        return self.keep(("cost", h), make)

    def without_btc(self):
        def make():
            out = self.use.copy()
            if self.run.btc >= 0:
                t = self.times
                bad = (t >= BTC_MONTHS[0]) & (t < BTC_MONTHS[1] + pd.Timedelta(days=1))
                out[np.asarray(bad), self.run.btc] = False
            return out
        return self.keep("no_btc", make)

    def small(self):
        return self.keep("small", lambda: self.use & (self.cls == SMALL)
                         & self.run.small_ok[self.day][:, None])


def _row_mean(x: np.ndarray, mask: np.ndarray) -> np.ndarray:
    k = mask & np.isfinite(x)
    n = k.sum(axis=1)
    return np.where(n > 0, np.where(k, x, 0.0).sum(axis=1) / np.maximum(n, 1), np.nan)


def _whole_days(dealer: stats.Dealer, w: np.ndarray, e: np.ndarray, cls: np.ndarray) -> np.ndarray:
    """One day in which every coin's picks go to another coin of its class."""
    c, out = w.T @ e, np.zeros(dealer.runs)
    for g in np.unique(cls):
        k = np.flatnonzero(cls == g)
        out += dealer.trace(c[np.ix_(k, k)])
    return out


class Run:
    """State that goes from month to month, and the samples of every cell."""

    def __init__(self, w: World, cells: list[Cell], found=None, early: bool = False,
                 keep: bool = False, flagged: bool = False, calm: bool = False,
                 end: str = "last_close"):
        self.w, self.cells, self.src = w, cells, w.short
        o = BASE["outage"]                              # bars after a standstill without signal
        self.still = (o["before_minutes"] + calm * 60 * o["after_hours"]) // 5
        self.u, self.early, self.end = wd.universe(w, flagged)["um"], early, end
        b, self.found, self.keep = w.um, found, keep
        self.cols = np.asarray(self.src.cols)
        btc = b.col(w.code(BASE["bitcoin"]))
        self.btc = int(np.flatnonzero(self.cols == btc)[0]) if btc in self.cols else -1
        self.ended = b.ended[self.cols]
        self.last_row = (b.last[self.cols] + 1) * 12
        self.paid = np.cumsum(np.nan_to_num(b.funding), axis=0, dtype=float)[:, self.cols]
        self.hs_day = self.src.hs_day
        self.small_ok = self._small_years()
        times = self.src.times
        first = int(np.searchsorted(times, np.datetime64(LEVEL["start"]), side="left"))
        first = max(first, 40 * DAY)                         # the universe needs its history
        first = (first + 1) // DAY * DAY - 1                 # from a midnight decision on
        self.clock = ms.Clock(times[first:], "short")
        self.first = first
        self.net = {c.name: {s: [self.clock.sample() for _ in c.readings] for s in (1, -1)}
                    for c in self.cells}
        self.vol = {c.name: self.clock.sample() for c in self.cells}
        self.beside = {c.name: {k: self.clock.sample() for k in ("raw", "net_of_bitcoin")}
                       for c in self.cells}
        self.dealers: dict = {}
        self.gross = {c.name: [self.clock.sample() for _ in c.readings] for c in self.cells}
        self.silent: dict = defaultdict(lambda: np.full(len(self.cols), -10**9))
        self.series: dict = defaultdict(list)
        self.past_large: dict = defaultdict(lambda: np.zeros(0))
        self.picks: dict = defaultdict(list)

    def _small_years(self) -> np.ndarray:
        days = self.w.days_of(self.w.um).times
        count = pd.Series((self.u.eligible & (self.u.cls == SMALL)).sum(axis=1), index=days.year)
        return (count.groupby(level=0).mean() >= BASE["small_measurable"]).reindex(
            days.year).to_numpy(bool)

    def unit(self, rows: np.ndarray) -> np.ndarray:
        return self.clock.unit[rows - self.first]

    # ------------------------------------------------------------------------- sorts
    def decisions(self, m: Month) -> np.ndarray:
        """Rows of the month's table with a decision; none within an hour after a standstill."""
        step = LEVEL["step"] // 5
        r = np.arange(m.own.start, m.own.stop)
        r = r[(m.rows[r] + 1) % step == 0]
        still = m.t["still"]
        if still.any():
            near = pd.Series(still).rolling(self.still, min_periods=1).max().to_numpy()
            r = r[near[r] == 0]
        return r

    def readings(self, m: Month, c: Cell, r: np.ndarray, use, back=None, own: str = ""
                 ) -> list[np.ndarray]:
        """``own``: name of the cell's own pool of coins, "" for all eligible ones."""
        use = use if own else m.use
        key = ("rd", c.h, back, own, len(r))

        def make():
            f, cls, beta, k = m.f(c.h)[r], m.cls[r], m.beta[r], use[r]
            out = {"e1": rd.e1(f, k, cls), "eb": rd.eb(f, k, beta)}
            sigma = self.u.sigma[m.day[r]][:, m.cols]
            out["e_vol"] = rd.e_vol(f, k, sigma)
            if back:
                out["e2"] = rd.e2(out["eb"], k, rd.tiles(m.past(back)[r], k))
            return out
        got = m.keep(key, make)
        return [got[x] for x in (*c.readings, "e_vol")]

    def sort(self, m: Month, c: Cell, r, top, bottom, use, back=None, own: str = "") -> None:
        """Top and bottom groups at the decisions ``r``: every side after costs, day by day."""
        cost, cls = m.cost(c.h)[r], m.cls[r]
        rows = m.rows[r]
        unit = self.unit(rows)
        fit = use[r]
        *readings, by_vol = self.readings(m, c, r, use, back, own)
        x = np.where(fit & np.isfinite(by_vol), by_vol, np.nan)
        diff = _row_mean(x, top) - _row_mean(x, bottom)
        self.vol[c.name].add(unit, diff)
        for name, y in m.plain(c.h):
            y = np.where(fit, y[r], np.nan)
            self.beside[c.name][name].add(unit, _row_mean(y, top) - _row_mean(y, bottom))
        dealer = self.dealer(c)
        for k, e in enumerate(readings):
            fine = fit & np.isfinite(e) & np.isfinite(cost)
            a, b = top & fine, bottom & fine
            na, nb = a.sum(axis=1), b.sum(axis=1)
            ok = (na > 0) & (nb > 0)
            v = np.where(fine, e, 0.0)
            wa = (a / np.maximum(na, 1)[:, None] * ok[:, None]).astype(np.float32)
            wb = (b / np.maximum(nb, 1)[:, None] * ok[:, None]).astype(np.float32)
            self.gross[c.name][k].add(unit[ok], ((wa - wb) * v).sum(axis=1)[ok])
            net = np.where(fine, e - cost, np.nan)
            mean = np.where(fine, net, 0.0).sum(1) / np.maximum(fine.sum(1), 1)
            net = np.where(fine, net, mean[:, None]).astype(np.float32)
            for side, w, pick in ((1, wa, a), (-1, wb, b)):
                s = self.net[c.name][side][k]
                x = (w * net).sum(axis=1)
                s.add(unit[ok], x[ok])
                for g in range(3):
                    mine = pick & (cls == g)
                    n = mine.sum(axis=1)
                    s.add_class(unit[ok], np.where(n > 0, np.where(mine, net, 0).sum(1)
                                                   / np.maximum(n, 1), np.nan)[ok], 0, g)
                for d in np.unique(unit[ok]):
                    at = np.flatnonzero((unit == d) & ok)
                    who = np.flatnonzero(fit[at].any(axis=0))   # depth may begin during the day
                    mu, var = stats.deal_days(w[np.ix_(at, who)], net[np.ix_(at, who)],
                                              cls[at[0], who])
                    s.mu[d, 0] += mu
                    s.var[d, 0] += var
                    if dealer is not None:
                        s.deal(0, d, _whole_days(dealer, w[np.ix_(at, who)], net[np.ix_(at, who)],
                                                 cls[at[0], who]))
        if self.keep:
            self.picks[c.name].append((rows, np.packbits(top, axis=1), np.packbits(bottom, axis=1)))

    # ------------------------------------------------------------------------- events
    def once(self, m: Month, hit: np.ndarray, key: str, silence: int):
        """Events of the month, silence kept across the month's end."""
        r, k = np.nonzero(hit[m.own])
        r = r + m.own.start
        last, keep = self.silent[key], np.zeros(len(r), dtype=bool)
        for i, (row, c) in enumerate(zip(m.rows[r].tolist(), k.tolist(), strict=True)):
            if row - last[c] >= silence:
                keep[i], last[c] = True, row
        r, k = r[keep], k[keep]
        good = m.rows[r] >= self.first
        return r[good], k[good]

    def event(self, m: Month, c: Cell, r, k, es, use, arm=None, less=None) -> None:
        """``less``: what matched moves made, for the reading itself and against volatility."""
        if not len(r):
            return
        less, less_vol = (None, 0.0) if less is None else less
        dealer = self.dealer(c)
        by_vol = self.by_vol(m, c.h)[r, k] - less_vol
        for a in (0, 1) if arm is not None else (0,):
            at = np.ones(len(r), dtype=bool) if arm is None else arm == a
            self.vol[c.name].add(self.unit(m.rows[r[at]]), by_vol[at], a)
            for name, y in m.plain(c.h):
                self.beside[c.name][name].add(self.unit(m.rows[r[at]]), y[r[at], k[at]], a)
        cost, unit = m.cost(c.h), self.unit(m.rows[r])
        g = m.cls[r, k]
        for i, e in enumerate(es):
            pool = use & np.isfinite(e) & np.isfinite(cost)
            x, own = e[r, k].astype(float), cost[r, k]
            mu, var = stats.pick_moments(e, pool, m.cls, r, k)
            mu_n, var_n = stats.pick_moments(e - cost, pool, m.cls, r, k)
            if less is not None:
                x, mu, mu_n = x - less, mu - less, mu_n - less
            x = np.where(np.isfinite(mu), x, np.nan)
            for a in (0, 1) if arm is not None else (0,):
                at = np.ones(len(r), dtype=bool) if arm is None else arm == a
                self.gross[c.name][i].add(unit[at], x[at], a, mu[at], var[at], g[at])
                # the side that holds arm a pays; the other arm is only looked at
                held = 1 if a == 0 else -1
                self.net[c.name][held][i].add(unit[at], (x - own)[at], 0, mu_n[at], var_n[at],
                                              g[at])
                if arm is not None:
                    self.net[c.name][-held][i].add(unit[at], x[at], 1, mu[at], var[at], g[at])
                if dealer is not None:
                    at = at & np.isfinite(x)
                    own_less = None if less is None else less[at]
                    stats.deal_picks(self.net[c.name][held][i], dealer, 0, unit[at], e - cost, pool,
                                     m.cls, r[at], k[at], own_less)
                    if arm is not None:
                        stats.deal_picks(self.net[c.name][-held][i], dealer, 1, unit[at], e, pool,
                                         m.cls, r[at], k[at], own_less)
        if self.keep:
            self.picks[c.name].append((m.rows[r], k, np.zeros(len(r)) if arm is None else arm))

    def by_vol(self, m: Month, h: int) -> np.ndarray:
        return m.keep(("e_vol", h), lambda: rd.e_vol(m.f(h), m.use, self.u.sigma[m.day][:, m.cols]))

    def dealer(self, c: Cell):
        if not stats.deals_wanted():
            return None
        if c.name not in self.dealers:
            self.dealers[c.name] = stats.Dealer([BASE["seed"], len(self.dealers)])
        return self.dealers[c.name]

    # --------------------------------------------------------------------- one month
    def month(self, first: int, stop: int) -> None:
        m = Month(self, first, stop)
        r = self.decisions(m)
        r = r[m.rows[r] >= self.first]
        by = defaultdict(list)
        for c in self.cells:
            by[c.family].append(c)
        self._groups(m, r, by)
        self._events(m, by)
        self._baskets(m, r, by)

    def _groups(self, m: Month, r, by) -> None:
        ranked: dict = {}

        def outer(key, x, use):
            if key not in ranked:
                ranked[key] = rd.outer(x[r], use[r])
            return ranked[key]
        for c in by["T4"]:
            n = c.of["n"]
            self.sort(m, c, r, *outer(("past", n), m.past(n), m.use), m.use)
        for c in by["B1"]:
            n, use = c.of["n"], m.without_btc()
            self.sort(m, c, r, *outer(("imb", n), m.imbalance(n), use), use, back=n, own="no_btc")
        if by["B6"] or by["B7"]:
            drawn = self.drawn(m)
        for c in by["B6"]:
            late = m.times >= pd.Timestamp(C["B6"]["from"])
            if not late.any():
                continue
            x = m.t["depth"]
            use = m.keep("depth_use", lambda x=x, late=late: m.use & drawn & np.isfinite(x)
                         & np.asarray(late)[:, None])
            self.sort(m, c, r, *outer("depth", x, use), use, back=bars(C["B6"]["back"], "short"),
                      own="depth")
        for c in by["B7"]:
            n = c.of["n"]
            if "net" not in m.t:                             # no trades by size on perpetuals
                continue
            x = by_size(*(m.total(k, n) for k in ("net", "vol", "net10", "vol10", "net100",
                                                  "vol100")), m.cls == LARGE)
            use = m.keep("size_use", lambda x=x: m.without_btc() & drawn & np.isfinite(x))
            self.sort(m, c, r, *outer("size", x, use), use, back=n, own="size")

    def drawn(self, m: Month) -> np.ndarray:
        year, out = m.times.year.to_numpy(), np.zeros(m.use.shape, dtype=bool)
        for y, mask in self.w.drawn.items():
            out[year == y] = mask[self.w.um.asset[self.cols]]
        return out

    def _events(self, m: Month, by) -> None:
        day, u = m.day, self.u
        usual, median = u.usual_hour[day][:, m.cols], u.median_hour[day][:, m.cols]
        r1, q1 = m.past(12), m.total("quote", 12)
        with np.errstate(invalid="ignore", divide="ignore"):
            share = m.total("buy", 12) / q1
        still = m.t["still"]
        calm = np.ones(len(m.rows), dtype=bool)
        if still.any():
            calm = pd.Series(still).rolling(self.still, min_periods=1).max().to_numpy() == 0
        silence = bars(C["B3"]["silence"], "short")
        no_btc = m.without_btc() & calm[:, None]
        ok = {}

        def eb(h):
            return m.keep(("eb", h), lambda: rd.eb(m.f(h), m.use, m.beta))
        for side in ("selling", "buying"):
            hit, plain, size = climax_marks(r1, usual, q1, median, share, side)
            ok[side] = (*self.once(m, hit & no_btc, side, silence),
                        *self.once(m, plain & no_btc, f"{side} plain", silence), size)
        for c in by["B3"]:
            r, k, r2, k2, size = ok[c.of["side"]]
            e = eb(c.h)
            less = [ms.matched(m.cls[r, k].astype(float), size[r, k], m.cls[r2, k2].astype(float),
                               size[r2, k2], y[r2, k2], C["B3"]["match"])
                    for y in (e, self.by_vol(m, c.h))]
            self.event(m, c, r, k, [e], no_btc, less=less)
        for c in by["B3L"]:
            r, k = ok["selling"][:2]
            change = self.oi_change(m)[r, k]
            arm = np.where(change <= -C["B3L"]["fall"], 0,
                           np.where(change > -C["B3L"]["no_fall"], 1, -1))
            self.event(m, c, r, k, [eb(c.h)], no_btc, arm)
        for c in by["B5"]:
            rows, cols = self.found.broken[c.of["way"]]
            at = np.full(self.w.um.n, -1)
            at[self.cols] = np.arange(len(self.cols))
            r, k = rows * 12 + 11 - m.lo, at[cols]
            good = (r >= m.own.start) & (r < m.own.stop) & (k >= 0)
            r, k = r[good], k[good]
            good = no_btc[r, k] & (m.rows[r] >= self.first)
            e, past = eb(c.h), m.past(bars(C["B5"]["back"], "short"))
            e2 = m.keep(("e2", c.h), lambda e=e, p=past: rd.e2(e, m.use, rd.tiles(p, m.use)))
            self.event(m, c, r[good], k[good], [e, e2], no_btc)
        for c in by["K5"]:
            small = m.small() & calm[:, None]
            with np.errstate(invalid="ignore"):
                hit = (q1 >= C["K5"]["hour_volume"] * median) & (np.abs(r1) <= usual)
            r, k = self.once(m, hit & small, "K5", bars(C["K5"]["silence"], "short"))
            self.event(m, c, r, k, [rd.e1(m.f(c.h), m.use, m.cls), eb(c.h)], small)

    @staticmethod
    def oi_change(m: Month) -> np.ndarray:
        """Change of open interest over the last hour (a share)."""
        if "oi" in m.t:
            return wd.ratio(m.t["oi"], 12)
        return np.expm1(m.total("oi_change", 12))

    def _baskets(self, m: Month, r, by) -> None:
        small, large = m.small()[r], (m.use & (m.cls == LARGE))[r]
        if by["K1"] or by["K1b"]:
            for n in sorted({c.of["n"] for c in (*by["K1"], *by["K1b"])}):
                past = rd.market_mean(m.past(n)[r], large)
                window = C["K1"]["days"] * DAY // 3
                whole = np.r_[self.past_large[n][-window:], past]
                high, low = ms.rolling_share(whole, window, C["K1"]["share"])
                high, low = high[-len(past):], low[-len(past):]
                self.past_large[n] = whole
                for c in by["K1b"]:
                    if c.of["n"] == n:
                        self._late(m, c, r, small, past, high)
                for c in by["K1"]:
                    if c.of["n"] == n:
                        f = m.f(c.h)[r]
                        k = small & np.isfinite(f)
                        self.series[c.name].append(np.column_stack([
                            m.rows[r], rd.market_mean(f, k), rd.market_mean(f, large),
                            rd.market_mean(m.cost(c.h)[r], k), high, low, m.day[r],
                            rd.market_mean(m.net_of_bitcoin(c.h)[r], k)]))
        if by["K4"]:
            at = r[(m.rows[r] + 1) % (DAY // 6) == 0]
            h = by["K4"][0].h
            f, use = m.f(h)[at], m.small()[at]
            self.series["K4"].append(np.column_stack([
                m.rows[at], rd.market_mean(f, use), rd.market_mean(m.cost(h)[at], use),
                rd.market_mean(m.net_of_bitcoin(h)[at], use)]))

    def _late(self, m: Month, c: Cell, r, small, past, high) -> None:
        lag = m.past(c.of["n"])[r] - m.beta[r] * past[:, None]
        use = small & high[:, None] & np.isfinite(lag)
        _, late = rd.outer(lag, use, small=True)
        rest = use & ~late & late.any(axis=1)[:, None]
        # "top" is the rest, "bottom" the late coins: +1 of the result must hold the late ones
        self.sort(m, c, r, late, rest, m.small())

    # --------------------------------------------------------------------------- end
    def finish(self) -> dict[str, ms.Result]:
        out = {}
        for c in self.cells:
            if c.family == "K1":
                self._lead(c)
            elif c.family == "K4":
                self._clock(c)
            out[c.name] = ms.Result(c, self.gross[c.name], self.net[c.name],
                                    beside=self.beside[c.name])
            if c.readings != ("basket",):
                out[c.name].vol = self.vol[c.name]
        return out

    def _lead(self, c: Cell) -> None:
        """K1: the small basket less beta times the large one, after the large class did well
        (+1) or badly (-1), against its mean at all moments."""
        t = np.concatenate(self.series[c.name])
        beta = self.beta_small()[t[:, 6].astype(int)]
        x = t[:, 1] - beta * t[:, 2]
        clock = self.clock.part(self.unit(t[:, 0].astype(int)))
        high, low = t[:, 4] == 1, t[:, 5] == 1
        self.gross[c.name] = [ms.shifted(clock, x, ms.states(high, low), 96, 200, 1)]
        self.beside[c.name] = {k: ms.by_arm(clock, clock.unit, t[:, j], ms.states(high, low))
                               for k, j in (("raw", 1), ("net_of_bitcoin", 7))}
        away = x - (np.nanmean(x) if np.isfinite(x).any() else 0.0) - t[:, 3]
        for side, on in ((1, high), (-1, low)):
            self.net[c.name][side] = [ms.shifted(clock, away, np.where(on, 0, -1), 96, 200, 2)]

    def beta_small(self) -> np.ndarray:
        if not hasattr(self, "_beta"):
            from .middle_long import class_series

            class Like:
                hourly, u = self.w.um, self.u
            self._beta = class_series(Like)[2]
        return self._beta

    def _clock(self, c: Cell) -> None:
        """K4: one 4-hour block of the day against the mean of the other five."""
        t = np.concatenate(self.series["K4"])
        rows = t[:, 0].astype(int)
        clock = self.clock.part(self.unit(rows))
        block = (self.src.times[rows].hour // 4).to_numpy()
        arm = np.where(block == c.of["block"], 0, 1)
        self.gross[c.name] = [ms.dealt_in_unit(clock, t[:, 1], arm, clock.unit)]
        self.beside[c.name] = {k: ms.dealt_in_unit(clock, t[:, j], arm, clock.unit)
                               for k, j in (("raw", 1), ("net_of_bitcoin", 3))}
        for side in (1, -1):
            # one round trip a day: the held block's (or the other blocks') gain less its cost
            s = ms.dealt_in_unit(clock, side * t[:, 1], arm, clock.unit)
            paid = np.bincount(clock.unit[arm == 0], weights=np.nan_to_num(t[arm == 0, 2]),
                               minlength=clock.size) * (s.n[:, 0] > 0)
            s.s[:, 0] -= paid
            s.mu[:, 0] -= paid
            if s.drawn is not None:
                n = np.maximum(s.n[:, 0], 1)
                s.drawn[0] -= (paid * s.weights()[:, 0] / n).sum()
            self.net[c.name][side] = [s]


def run(w: World, cells: list[Cell], found=None, say=None, stop_after: int | None = None,
        **more) -> dict[str, ms.Result]:
    """All short cells. ``stop_after``: only so many months (time measurement)."""
    return walk(w, cells, found, say, stop_after, **more)[0]


def walk(w: World, cells: list[Cell], found=None, say=None, stop_after=None, **more
         ) -> tuple[dict[str, ms.Result], Run | None]:
    """The results and the run itself, which holds the picks for the books."""
    cells = [c for c in cells if c.level == "short" and c.control == "price"]
    if w.short is None or not cells:
        return {}, None
    r = Run(w, cells, found, **more)
    times = r.src.times
    starts = times - pd.Timedelta(minutes=5)
    m = (starts.year * 12 + starts.month).to_numpy()
    cut = np.r_[0, np.flatnonzero(np.diff(m)) + 1, len(m)]
    # a month's table begins with the decision at its first midnight, the last row of the old month
    edges = [(max(int(a) - 1, 0), int(z) - 1) for a, z in zip(cut, cut[1:], strict=False)]
    edges = [(a, z) for a, z in edges if z > r.first][:stop_after]
    r.edges = edges
    for i, (a, z) in enumerate(edges):
        r.month(a, z)
        if say and i % 12 == 11:
            say(f"  short level: {i + 1}/{len(edges)} months")
    return r.finish(), r


__all__ = ["Run", "run", "walk"]
