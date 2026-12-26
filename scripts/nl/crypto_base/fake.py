"""Made-up markets of the real size and shape, for tests, the noise check and power.

Nothing in them is linked to later returns unless an effect is planted: every coin's expected simple
return is its beta times a constant market drift. What they do hold are the traps of the plan
(``TRAPS``): prices that jump between bid and ask, thin coins with old prices, unequal volatility,
unequal betas in a rising market, coins that trade more after a rise and so change class, volatility
in clusters, a daily clock, buying that goes with the price inside the same bar, made volume, and
twins whose spread is a random walk. One factor moves almost everything, tails are
heavy, coins are born, die, and sometimes crash first.

``Maker`` draws month by month from seeded streams, so 5-minute bars need not be kept in memory:
``Maker.load(first row, stop)`` returns any stretch. ``world()`` gives the hourly tables.
"""

from __future__ import annotations

from collections import OrderedDict

import numpy as np
import pandas as pd

from .settings import CONFIG
from .world import Bars, World, to_days

TRAPS = ("bounce", "stale", "volatility", "betas", "class_change", "clusters", "clock", "flow",
         "made_volume", "wandering")
FIELDS = ("open", "high", "low", "close", "quote", "buy", "trades")
SECTORS = 8


def _smooth(rng, days: int, n: int, keep: float) -> np.ndarray:
    """Stationary AR(1) day by day, unit variance."""
    shock = rng.normal(0, np.sqrt(1 - keep**2), (days, n)).astype(np.float32)
    shock[0] /= np.sqrt(1 - keep**2)
    for t in range(1, days):
        shock[t] += keep * shock[t - 1]
    return shock


class Maker:
    """``effects``: {"strength": drift a day of the best fifth by 28 days, "imbalance": the same by
    24-hour imbalance, "rebound": return over the 24 hours after a selling climax, "delay": share of
    the large coins' move that small coins make an hour late, "pull": days in which half of a twin
    spread closes}. The first three need an hourly grid."""

    def __init__(self, seed: int, minutes: int = 60, coins: int = 150, start="2019-01-01",
                 end="2024-12-31", traps=TRAPS, effects: dict | None = None):
        self.seed, self.minutes, self.n = seed, minutes, coins
        self.traps, self.effects = set(traps), dict(effects or {})
        unknown = (self.traps - set(TRAPS)) | (set(self.effects) - {
            "strength", "imbalance", "rebound", "delay", "pull"})
        if unknown:
            raise ValueError(f"unknown: {sorted(unknown)}")
        self.days = pd.date_range(start, end)
        self.per = 1440 // minutes
        self.times = pd.date_range(pd.Timestamp(start) + pd.Timedelta(minutes=minutes),
                                   pd.Timestamp(end) + pd.Timedelta(days=1), freq=f"{minutes}min")
        month = (self.days.year * 12 + self.days.month).to_numpy()
        cut = np.flatnonzero(np.r_[True, np.diff(month) > 0])
        self.cuts = np.r_[cut, len(self.days)]                         # first day of each month
        self._traits(np.random.default_rng([seed, 0]))
        self.cache: OrderedDict = OrderedDict()
        self._levels()

    # ------------------------------------------------------------------------ traits
    def _traits(self, rng) -> None:
        n, d = self.n, len(self.days)
        half = (n + 1) // 2
        on = self.traps.__contains__
        twin = np.arange(n) // 2                      # neighbours share listing date, size, sector
        size = rng.normal(np.log(2.6e7), 1.2, half)[twin]
        order = np.argsort(np.argsort(-size, kind="stable"), kind="stable")
        self.thin = order >= 0.35 * n
        z = (size - size.mean()) / size.std()
        self.own = 0.036 * np.exp(-0.20 * z + rng.normal(0, 0.25, half)[twin]) if on(
            "volatility") else np.full(n, 0.036)
        self.beta = np.clip(1.05 + rng.normal(0, 0.28, half)[twin], 0.3, 2.0) if on(
            "betas") else np.ones(n)
        self.beta[order == 0] = 1.0
        self.size, self.sector = size, rng.integers(0, SECTORS, half)[twin]
        self.drift = 0.0016 if on("betas") else 0.0
        self.half_spread = np.clip(0.0006 * np.exp(-0.55 * z), 0.00005, 0.004) if on(
            "bounce") else np.zeros(n)
        self.late = np.where(self.thin, rng.uniform(0.05, 0.35, n), 0.0) if on("stale") else \
            np.zeros(n)
        self.gaps = np.where(self.thin, 0.004, 0.0) if on("stale") else np.zeros(n)
        self.made = (rng.random(n) < 0.03) & (order > 5) if on("made_volume") else np.zeros(
            n, dtype=bool)
        self.ticket = np.exp(rng.normal(np.log(220), 0.25, n))
        born = np.where(rng.random(half) < 0.45, 0, rng.integers(20, max(int(0.7 * d), 21), half))
        self.born = np.where(order < 4, 0, born[twin])
        dies = (rng.random(n) < 0.12) & (order >= 4)
        room = np.maximum(d - 20 - (self.born + 60), 1)
        self.dead = np.where(dies & (self.born + 60 < d - 20),
                             self.born + 60 + (rng.random(n) * room).astype(int), d)
        self.crash = np.where((self.dead < d) & (rng.random(n) < 0.33),
                              self.dead - rng.integers(2, 6, n), -1)
        self.crash_bar = rng.integers(0, self.per, n)
        wide = 0.40 if on("clusters") else 0.0
        self.market_vol = 0.028 * np.exp(wide * _smooth(rng, d, 1, 0.97)[:, 0] - wide**2)
        self.coin_vol = (self.own * np.exp(wide * (0.6 * _smooth(rng, d, 1, 0.97) + 0.8 * _smooth(
            rng, d, n, 0.95)) - wide**2)).astype(np.float32)
        self.lean = 0.035 * _smooth(rng, d, n, 0.8)
        busy = np.exp(0.45 * rng.standard_normal((d, n)) - 0.1).astype(np.float32)
        self.busy = np.where(self.made, busy**2, busy)           # days with news or with nothing
        hours = np.arange(self.per) * self.minutes / 60
        wave = 1 + 0.35 * np.sin(2 * np.pi * (hours - 9) / 24)
        self.clock = (wave / np.sqrt((wave**2).mean())).astype(np.float32) if on(
            "clock") else np.ones(self.per, dtype=np.float32)
        t = len(self.times)
        shock = rng.normal(0, 1, t) * np.exp(rng.normal(0, 0.35, t) - 0.35**2)
        self.market_shock = shock
        sd = np.repeat(self.market_vol, self.per) * np.tile(self.clock, d) / np.sqrt(self.per)
        self.market = (shock * sd).astype(np.float32)
        self.market_var = (sd**2).astype(np.float32)
        self.group = rng.normal(0, 1, (d, SECTORS)).astype(np.float32)     # not used intraday
        # perpetuals: seven coins in ten, a while after the spot pair
        self.perp = (rng.random(n) < 0.7) | (order < 25)
        self.perp_born = np.maximum(self.born + rng.integers(0, 120, n),
                                    int(min(200, 0.1 * d)))
        self.perp_born[order < 25] = self.born[order < 25]
        if self.minutes < 60:                                   # perpetuals alone: no spot pair
            self.perp_born = self.born
        self.extra = None                                       # planted drift, bar x coin

    # ------------------------------------------------------------------------ prices
    def stretch(self, m: int) -> slice:
        return slice(self.cuts[m] * self.per, self.cuts[m + 1] * self.per)

    def returns(self, m: int) -> tuple[np.ndarray, np.ndarray]:
        """(log returns of the middle price, the same in units of the bar's usual size)."""
        rng = np.random.default_rng([self.seed, 1, m])
        s = self.stretch(m)
        rows, n = s.stop - s.start, self.n
        day = np.arange(self.cuts[m], self.cuts[m + 1]).repeat(self.per)
        clock = np.tile(self.clock, self.cuts[m + 1] - self.cuts[m])
        sd = self.coin_vol[day] * clock[:, None] / np.sqrt(self.per)
        z = rng.standard_normal((rows, n), dtype=np.float32)
        g = rng.standard_normal((rows, SECTORS), dtype=np.float32)
        tail = np.exp(0.45 * rng.standard_normal((rows, n), dtype=np.float32) - 0.45**2)
        gap = None
        if "wandering" in self.traps:                 # twins move closely together, their spread is
            z[:, 1::2] = 0.6 * z[:, 1::2] + 0.8 * z[:, 0::2][:, : n // 2]        # a random walk
        if "pull" in self.effects:                    # twins share everything but a closing gap
            z[:, 1::2] = z[:, 0::2][:, : n // 2]
            tail[:, 1::2] = tail[:, 0::2][:, : n // 2]
            sd[:, 1::2] = sd[:, 0::2][:, : n // 2]
            gap = self._gap(m, rows)
        own = (0.8 * z + 0.6 * g[:, self.sector]) * tail * sd
        own_var = sd * sd
        beta = self.beta.astype(np.float32)
        common = self.market[s][:, None] * beta
        if "delay" in self.effects:
            k, share = 60 // self.minutes, self.effects["delay"]
            before = np.r_[np.zeros(k, np.float32), self.market][s.start:s.stop]
            late = (1 - share) * self.market[s] + share * before
            common = np.where(self.thin[None, :], late[:, None] * beta, common)
        r = common + own - own_var / 2 - self.market_var[s][:, None] * beta**2 / 2
        r += (self.drift / self.per) * beta
        if gap is not None:
            r[:, 1::2] += gap[:, : n // 2]
        for i in np.flatnonzero((self.crash >= self.cuts[m]) & (self.crash < self.cuts[m + 1])):
            r[(self.crash[i] - self.cuts[m]) * self.per + self.crash_bar[i], i] += np.log(0.15)
        if self.extra is not None:
            r = r + self.extra[s]
        usual = np.sqrt(own_var + self.market_var[s][:, None] * beta**2)
        return r.astype(np.float32), (r / usual).astype(np.float32)

    def _gap(self, m: int, rows: int) -> np.ndarray:
        """Changes of the twin spreads: they close half of the gap in the planted number of days."""
        keep = 0.5 ** (1 / (self.effects["pull"] * self.per))
        if not hasattr(self, "gap_at"):
            self.gap_at = {0: np.zeros((self.n + 1) // 2)}
        rng = np.random.default_rng([self.seed, 5, m])
        x = self.gap_at[m].copy()
        shock = rng.normal(0, 0.03 * np.sqrt(1 - keep**2), (rows, len(x)))
        out = np.empty_like(shock)
        for t in range(rows):
            new = keep * x + shock[t]
            out[t], x = new - x, new
        self.gap_at[m + 1] = x
        return out.astype(np.float32)

    def _levels(self) -> None:
        """Daily closes of the middle price and the size of trading that follows it; with planted
        drifts twice, since a rebound is planted after what the tables show as a climax."""
        self._pass()
        if {"strength", "imbalance", "rebound"} & set(self.effects):
            self._plant()
            self._pass()

    def _pass(self) -> None:
        d, months = len(self.days), len(self.cuts) - 1
        daily = np.zeros((d, self.n))
        for m in range(months):
            r, _ = self.returns(m)
            daily[self.cuts[m]: self.cuts[m + 1]] = r.reshape(-1, self.per, self.n).sum(axis=1)
        start = np.random.default_rng([self.seed, 2]).normal(0, 1.5, self.n)
        self.daily = start + np.cumsum(daily, axis=0)             # log middle price at midnight
        self.before = np.vstack([start, self.daily[:-1]])
        slow = pd.DataFrame(self.daily).rolling(90, min_periods=1).mean().to_numpy()
        lift = np.clip(0.8 * (self.daily - slow), -1.2, 1.2) if "class_change" in self.traps else \
            np.zeros_like(daily)
        lift = np.vstack([np.zeros((1, self.n)), lift[:-1]])
        self.volume = np.exp(self.size + lift).astype(np.float32)

    # ------------------------------------------------------------------- planted drifts
    def _plant(self) -> None:
        kinds = {"strength", "imbalance", "rebound"} & set(self.effects)
        if self.minutes != 60:
            raise ValueError("these effects are planted on hourly panels only")
        parts = [self.returns(m) for m in range(len(self.cuts) - 1)]
        r, z = (np.concatenate(x) for x in zip(*parts, strict=True))
        extra, d = np.zeros_like(r), len(self.days)
        live = (np.arange(d)[:, None] > self.born) & (np.arange(d)[:, None] < self.dead)
        if "rebound" in kinds:
            size, last = self.effects["rebound"], np.full(self.n, -99)
            climax = np.concatenate([self._climaxes(m) for m in range(len(self.cuts) - 1)])
            for t in np.flatnonzero(climax.any(axis=1)):
                hit = np.flatnonzero(climax[t] & (t - last > 24))
                last[hit] = t
                extra[t + 2: t + 26, hit] += size / 24
        day = r.reshape(d, 24, self.n).sum(axis=1)
        if "strength" in kinds:
            for t in range(28, d - 1):
                self._push(extra, day, day[t - 28: t].sum(axis=0), live[t], t, "strength")
        if "imbalance" in kinds:
            parts = [self._share(m, z[self.stretch(m)], 3) for m in range(len(self.cuts) - 1)]
            share = np.concatenate(parts).reshape(d, 24, self.n).mean(axis=1)
            for t in range(1, d - 1):
                self._push(extra, day, share[t - 1], live[t], t, "imbalance")
        self.extra = extra

    def _climaxes(self, m: int) -> np.ndarray:
        """Hours that fell at least four usual hours on five times the usual volume, 55% sold."""
        t = self.bars(m, "spot")
        with np.errstate(invalid="ignore", divide="ignore"):
            r = np.log(t["close"] / t["open"])
            usual = 1.4826 * np.nanmedian(np.abs(r), axis=0)
            return (r < -4 * usual) & (t["quote"] >= 5 * np.nanmedian(t["quote"], axis=0)) & (
                t["buy"] <= 0.45 * t["quote"])

    def _push(self, extra, day, score, live, t, kind) -> None:
        cols = np.flatnonzero(live)
        if len(cols) >= 20:
            top = cols[np.argsort(-score[cols], kind="stable")[: len(cols) // 5]]
            extra[24 * t: 24 * t + 24, top] += self.effects[kind] / 24
            day[t, top] += self.effects[kind]

    # -------------------------------------------------------------------------- bars
    def _share(self, m: int, z: np.ndarray, stream: int) -> np.ndarray:
        """Share of the volume bought by takers: a lean of the day, and the bar's own move."""
        rng = np.random.default_rng([self.seed, 3, m, stream])
        day = np.arange(self.cuts[m], self.cuts[m + 1]).repeat(self.per)
        with_price = 0.11 * np.tanh(0.6 * z) if "flow" in self.traps else 0.0
        noise = rng.standard_normal(z.shape, dtype=np.float32) * 0.05
        return np.clip(0.5 + self.lean[day] + with_price + noise, 0.03, 0.97)

    def bars(self, m: int, market: str = "um") -> dict[str, np.ndarray]:
        """All tables of one month. A coin that is not listed, or a bar without a trade: NaN."""
        r, z = self.returns(m)
        spot, n = market == "spot", self.n
        rng = np.random.default_rng([self.seed, 4, m, int(spot)])
        rows = len(r)
        day = np.arange(self.cuts[m], self.cuts[m + 1]).repeat(self.per)
        end = self.before[self.cuts[m]] + np.cumsum(r, axis=0, dtype=np.float64)
        funding = None
        if not spot:
            funding, paid = self.funding(m)
            end = end + paid
        begin = np.vstack([end[:1] - r[:1], end[:-1]])

        def normal():
            return rng.standard_normal((rows, n), dtype=np.float32)
        side = np.where(rng.random((rows + 1, n), dtype=np.float32) < 0.5, -1.0, 1.0)
        hs = self.half_spread
        late = self.late * 2 * rng.random((rows, n), dtype=np.float32)
        close = end - late * r + side[1:] * hs
        first = begin + 0.3 * late * r + side[:-1] * hs
        sd = np.abs(r / np.where(z == 0, 1, z)) + 1e-9
        u = -2 * np.log(np.maximum(rng.random((2, rows, n), dtype=np.float32), 1e-7))
        width = close - first
        high = (first + close + np.sqrt(width**2 + sd**2 * u[0])) / 2
        low = (first + close - np.sqrt(width**2 + sd**2 * u[1])) / 2
        clock = np.tile(self.clock, self.cuts[m + 1] - self.cuts[m])
        base = (self.volume * self.busy)[day] * (0.6 if spot else 1.0) / self.per * clock[:, None]
        surge = np.where(self.made, np.exp(1.2 * normal() - 0.5),
                         (1 + np.abs(z) ** 1.5) / 1.86)
        quote = base * surge * np.exp(0.45 * normal() - 0.1)
        share = self._share(m, z, 0 if spot else 1)
        trades = np.maximum(np.round(quote / self.ticket), 1)
        listed = (day[:, None] >= (self.born if spot else self.perp_born)) & (
            day[:, None] < self.dead)
        if not spot:
            listed &= self.perp
        ok = listed & (rng.random((rows, n), dtype=np.float32) >= self.gaps)
        out = {"open": np.exp(first), "high": np.exp(high), "low": np.exp(low),
               "close": np.exp(close)}
        out = {k: np.where(ok, v, np.nan).astype(np.float32) for k, v in out.items()}
        out |= {k: np.where(ok, v, 0.0).astype(np.float32) for k, v in
                {"quote": quote, "buy": quote * share, "trades": trades}.items()}
        if funding is not None:
            out["funding"] = np.where(listed, funding, 0.0).astype(np.float32)
        lean = share - 0.5
        out |= self._beside(rng, m, z, day, listed, quote, lean, normal)
        gap = hs * (1 + 0.3 * normal()) + 0.04 * sd * np.abs(normal()) + 1e-5
        out["gap"] = np.where(ok, gap, np.nan).astype(np.float32)
        return out

    def funding(self, m: int) -> tuple[np.ndarray, np.ndarray]:
        """(rate paid in each bar, what the price has made up for it so far). A made-up perpetual
        rises by what its holder pays, else dear funding alone would forecast a loss."""
        if not hasattr(self, "rates"):
            rng = np.random.default_rng([self.seed, 6])
            d = len(self.days)
            level = 0.6 * _smooth(rng, d, 1, 0.97) + 0.8 * _smooth(rng, d, self.n, 0.9)
            self.rates = (0.0001 + 0.00015 * level).astype(np.float32)          # every 8 hours
            self.paid = np.vstack([np.zeros((1, self.n)), np.cumsum(3 * self.rates, axis=0)])
        days = np.arange(self.cuts[m], self.cuts[m + 1])
        out = np.zeros(((len(days)) * self.per, self.n), dtype=np.float32)
        for k in (1, 2, 3):
            out[k * self.per // 3 - 1:: self.per] = self.rates[days]
        return out, self.paid[self.cuts[m]] + np.cumsum(out, axis=0, dtype=float)

    def _beside(self, rng, m, z, day, listed, quote, lean, normal) -> dict:
        """Open interest, ratios, depth and trades by size: no link to later prices."""
        k = np.sqrt(self.minutes / 60)
        closing = np.where(z < -4, -0.10 * rng.random(z.shape, dtype=np.float32), 0.0)
        change = 0.006 * k * normal() + 0.001 * z + closing
        big, whale = 0.35 * quote, 0.08 * quote
        out = {"oi_change": change,
               "ls_all": np.exp(0.3 * self.lean[day] / 0.035 - 0.03 * z + 0.05 * normal()),
               "ls_top": np.exp(-0.2 * self.lean[day] / 0.035 + 0.1 * normal()),
               "depth": np.tanh(0.25 * normal() + self.lean[day]),
               "net": 2 * lean * quote, "vol": quote,
               "net10": big * np.tanh(3 * lean + 0.3 * normal()), "vol10": big,
               "net100": whale * np.tanh(3 * lean + 0.6 * normal()), "vol100": whale}
        return {a: np.where(listed, b, np.nan if a in ("depth", "ls_all", "ls_top") else 0.0
                            ).astype(np.float32) for a, b in out.items()}

    # ------------------------------------------------------------------- what tests read
    def load(self, first: int, stop: int, market: str = "um") -> dict[str, np.ndarray]:
        """Rows ``first`` to ``stop`` of every table (the interface of ``tables.Fine``)."""
        edges = self.cuts * self.per
        a, b = np.searchsorted(edges, [first, stop - 1], side="right") - 1
        parts = []
        for m in range(a, b + 1):
            if (m, market) not in self.cache:
                self.cache[m, market] = self.bars(m, market)
                while len(self.cache) > 3:
                    self.cache.popitem(last=False)
            t = self.cache[m, market]
            s = slice(max(first - edges[m], 0), min(stop, edges[m + 1]) - edges[m])
            parts.append({k: v[s] for k, v in t.items()})
        out = {k: np.concatenate([p[k] for p in parts]) if len(parts) > 1 else parts[0][k]
               for k in parts[0]}
        return out | {"still": np.zeros(stop - first, dtype=np.float32)}

    @property
    def cols(self) -> np.ndarray:
        return np.arange(self.n)

    @property
    def names(self) -> list[str]:
        return [f"SYN{i:03d}" for i in range(self.n)]

    def spreads_by_day(self) -> np.ndarray:
        d = len(self.days)
        return np.tile(np.maximum(self.half_spread, 0.00005).astype(np.float32), (d, 1))

    @property
    def hs_day(self) -> np.ndarray:
        return self.spreads_by_day()


def assets_of(maker: Maker) -> list[str]:
    """The two largest coins that live from the first day to the last are Bitcoin and Ether."""
    names = maker.names
    whole = np.flatnonzero((maker.born == 0) & (maker.dead == len(maker.days)))
    big = whole[np.argsort(-maker.size[whole], kind="stable")[:3]]
    big = [big[0], next(j for j in big[1:] if j // 2 != big[0] // 2)]
    names[big[0]], names[big[1]] = CONFIG["bitcoin"], CONFIG["ether"]
    return names


def hourly(maker: Maker, market: str) -> Bars:
    """The hourly tables, put together from the maker's own bars."""
    k = 60 // maker.minutes
    rows = len(maker.times) // k
    keep = [*FIELDS, "funding", "oi_change", "ls_all", "ls_top", "depth", "net", "vol", "net10",
            "vol10", "net100", "vol100"]
    out = {f: np.empty((rows, maker.n), dtype=np.float32) for f in keep}
    for m in range(len(maker.cuts) - 1):
        t = maker.bars(m, market)
        s = maker.stretch(m)
        if k > 1:
            t = squeeze(t, k)
        for f in keep:
            out[f][s.start // k: s.stop // k] = t.get(f, 0.0)
    more = {f: out.pop(f) for f in keep[8:]}
    more["oi"] = np.exp(np.cumsum(more.pop("oi_change"), axis=0) + 10).astype(np.float32)
    funding = out.pop("funding") if market == "um" else None
    out.pop("funding", None)
    spread = np.repeat(maker.spreads_by_day(), 24, axis=0)
    b = Bars(market, 60, maker.times[k - 1:: k], maker.names, np.arange(maker.n), **out, hs=spread,
             funding=funding, more=more, outage=np.zeros(rows, dtype=bool),
             continued=np.zeros(maker.n, dtype=bool))
    if market == "um":
        gone = ~(b.trades > 0).any(axis=0)
        more["oi"][:, gone] = np.nan
    return b


def squeeze(t: dict, k: int) -> dict:
    """k bars into one."""
    def cut(x):
        return x.reshape(-1, k, x.shape[1])
    live = cut(t["trades"]) > 0
    some = live.any(axis=1)
    first, last = np.argmax(live, axis=1), k - 1 - np.argmax(live[:, ::-1], axis=1)
    out = {}
    for name, x in t.items():
        if name == "still":
            continue
        y = cut(x)
        if name in ("open", "close"):
            at = first if name == "open" else last
            v = np.take_along_axis(y, at[:, None], axis=1)[:, 0]
            out[name] = np.where(some, v, np.nan)
        elif name == "high":
            out[name] = np.where(some, np.where(live, y, -np.inf).max(axis=1), np.nan)
        elif name == "low":
            out[name] = np.where(some, np.where(live, y, np.inf).min(axis=1), np.nan)
        elif name in ("ls_all", "ls_top", "depth", "gap"):
            out[name] = y[:, -1]
        else:
            out[name] = y.sum(axis=1)
    return out


def world(seed: int, minutes: int = 60, **more) -> World:
    """``minutes`` 60: spot and perpetuals, hourly, for the middle and long level. 5: perpetuals
    only, with the 5-minute source for the short level."""
    k = Maker(seed, minutes, **more)
    assets = assets_of(k)
    spot = hourly(k, "spot") if minutes == 60 else None
    if spot is not None:
        names = [f"SYN{i:03d}" for i in range(k.n)]
        spot.names = names
    um = hourly(k, "um")
    rng = np.random.default_rng([seed, 9])
    years = sorted(set(k.days.year))
    drawn = {int(y): np.isin(np.arange(k.n), rng.choice(k.n, int(0.75 * k.n), replace=False))
             for y in years}
    rf = pd.Series(0.00005, index=k.days)
    return World(spot, um, assets, rf, pd.Series(1.0, index=k.days), drawn,
                 short=k if minutes == 5 else None, notes={"maker": k})


__all__ = ["TRAPS", "Maker", "World", "hourly", "squeeze", "to_days", "world"]
