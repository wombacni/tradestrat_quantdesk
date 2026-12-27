"""The decisions, the table of 58 columns, the targets, and when each outcome is known.

Row t of the hourly tables is the bar that ended at ``times[t]``; a column at a decision on row t
reads rows up to t. Decisions come every four hours. The fill is the open of the bar that starts one
hour after the decision, for every holding time.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from crypto_base import levels as lv
from crypto_base import readings as rd
from crypto_base import world as wd
from crypto_base.settings import CONFIG as BASE
from crypto_base.world import Bars, World
from tests_crypto_map.geometry import median_range
from tests_crypto_map.settings import CONFIG as MAP

from .settings import CONFIG, HOURS

F, W, NODES = CONFIG["features"], CONFIG["walk"], MAP["nodes"]
GROUPS = ("returns", "volatility", "trading", "balance", "place", "positioning", "market", "coin")
MARKS = ("no_perpetual", "no_positioning", "short_history")
EXIT = 2                                    # rows from the decision to the fill bar
OVER = BASE["identity"]["gap_days"] * 24    # hours after which a silent coin counts as ended


# -------------------------------------------------------------------------------------- ranks
def ranks(x: np.ndarray, use: np.ndarray) -> np.ndarray:
    """Rank of every used, finite value in its row, from -1 to 1, equal values alike; NaN else."""
    ok = use & np.isfinite(x)
    n = ok.sum(axis=1)[:, None]
    v = np.where(ok, x, np.inf)
    order = np.argsort(v, axis=1, kind="stable")
    s = np.take_along_axis(v, order, axis=1)
    rows, cols = x.shape
    new = np.ones(x.shape, dtype=bool)
    new[:, 1:] = s[:, 1:] != s[:, :-1]
    group = np.cumsum(new.ravel()) - 1
    at = np.tile(np.arange(cols, dtype=float), rows)
    mean = (np.bincount(group, weights=at) / np.bincount(group))[group].reshape(rows, cols)
    out = np.empty(x.shape)
    np.put_along_axis(out, order, mean, axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(n > 1, 2 * out / np.maximum(n - 1, 1) - 1, 0.0)
    return np.where(ok, out, np.nan).astype(np.float32)


class Sums:
    """Sums of the last n rows at chosen rows, from one running total."""

    def __init__(self, x: np.ndarray):
        self.c = np.zeros((len(x) + 1, x.shape[1]))
        np.cumsum(np.nan_to_num(x), axis=0, dtype=float, out=self.c[1:])

    def at(self, rows: np.ndarray, n: int) -> np.ndarray:
        out = self.c[rows + 1] - self.c[np.maximum(rows + 1 - n, 0)]
        out[rows + 1 < n] = np.nan
        return out


def past(level: np.ndarray, rows: np.ndarray, n: int) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        out = level[rows].astype(float) / level[np.maximum(rows - n, 0)] - 1
    out[rows < n] = np.nan
    return out


def share(buy: np.ndarray, quote: np.ndarray) -> np.ndarray:
    """(bought minus sold) over all."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(quote > 0, 2 * buy / quote - 1, np.nan)


def rolled(x: np.ndarray, n: int, largest: bool) -> np.ndarray:
    """Largest (smallest) finite value of the last n rows."""
    from scipy.ndimage import maximum_filter1d, minimum_filter1d

    fill = -np.inf if largest else np.inf
    f = maximum_filter1d if largest else minimum_filter1d
    y = f(np.where(np.isfinite(x), x, fill), n, axis=0, origin=(n - 1) // 2, mode="constant",
          cval=fill)
    return np.where(np.isfinite(y), y, np.nan)


# ------------------------------------------------------------------------------ the decisions
@dataclass
class Grid:
    """Decisions x coins of the spot market. ``vol``: own volatility a day, from the hourly returns
    of 30 days. ``known[h]``: the row at whose end every outcome of the decision is known."""

    w: World
    b: Bars
    u: wd.Universe
    rows: np.ndarray
    use: np.ndarray
    cls: np.ndarray
    beta: np.ndarray
    vol: np.ndarray
    hs: np.ndarray                             # half-spread at the fill
    f: dict = field(default_factory=dict)
    e1: dict = field(default_factory=dict)
    eb: dict = field(default_factory=dict)
    e_vol: dict = field(default_factory=dict)  # against coins of the same volatility class
    known: dict = field(default_factory=dict)

    @property
    def times(self) -> pd.DatetimeIndex:
        return self.b.times[self.rows]

    @property
    def day(self) -> np.ndarray:
        return wd.day_of(self.rows, 60)

    @property
    def midnight(self) -> np.ndarray:
        return (self.rows + 1) % 24 == 0

    def moments(self, h: int) -> np.ndarray:
        """Decisions of a holding time: every four hours, or at 00:00 UTC."""
        return np.arange(len(self.rows)) if h < 24 else np.flatnonzero(self.midnight)


def known_rows(b: Bars, rows: np.ndarray, use: np.ndarray, f: np.ndarray, h: int) -> np.ndarray:
    """Per decision: the last row any of its outcomes needs. A coin that stands still is sold at its
    next trade; one that never trades again is known to be over after the hole that ends a coin."""
    n = len(b.times)
    at = np.minimum.accumulate(np.where(b.traded, np.arange(n)[:, None], n)[::-1], axis=0)[::-1]
    due = rows + EXIT + h
    inside = due < n
    out = np.full(len(rows), n + OVER)
    row = np.where(inside, due, n - 1)
    got = np.where(at[row] < n, at[row], due[:, None] + OVER)
    got = np.where(use & np.isfinite(f), got, 0)
    out[inside] = np.maximum(got.max(axis=1), due)[inside]
    return out


def own_volatility(b: Bars, rows: np.ndarray, hours: int = 720, least: int = 240) -> np.ndarray:
    """Volatility a day, from hourly log returns."""
    r = hourly_returns(b)
    s, q, n = Sums(r), Sums(r * r), Sums(np.isfinite(r))
    return _spread(s, q, n, np.maximum(rows, 0), hours, least) * np.sqrt(24)


def _spread(s: Sums, q: Sums, n: Sums, rows, hours: int, least: int) -> np.ndarray:
    first = np.maximum(rows + 1 - hours, 0)
    a, b, k = (x.c[rows + 1] - x.c[first] for x in (s, q, n))
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.sqrt(np.maximum(b - a * a / k, 0) / (k - 1))
    return np.where(k >= least, out, np.nan)


def hourly_returns(b: Bars) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        x = np.log(b.level)
    out = np.full(x.shape, np.nan, dtype=np.float32)
    out[1:] = x[1:] - x[:-1]
    return out


def make_grid(w: World, start=None, end=None) -> Grid:
    b, u = w.spot, wd.universe(w)["spot"]
    rows = rd.signal_rows(b, "middle", start=start or W["start"])
    rows = rows[b.times[rows] < pd.Timestamp(end or W["end"]) + pd.Timedelta(days=1)]
    day = wd.day_of(rows, 60)
    vol = own_volatility(b, rows)
    use = u.eligible[day] & np.isfinite(vol)
    g = Grid(w, b, u, rows, use, u.cls[day], u.beta[day], vol,
             np.nan_to_num(b.hs[np.minimum(rows + EXIT - 1, len(b.hs) - 1)]))
    out = rd.Outcomes(b, "middle")
    for h in HOURS:
        f = out.fills.forward(out.form.offset, h, out.paid_from)[rows]
        g.f[h], g.known[h] = f, known_rows(b, rows, use, f, h)
        g.e1[h], g.eb[h] = rd.e1(f, use, g.cls), rd.eb(f, use, g.beta).astype(np.float32)
        g.e_vol[h] = rd.e_vol(f, use, u.sigma[day])
    return g


# ------------------------------------------------------------------- the perpetual of each coin
class Perp:
    """Values of perpetuals at the spot decisions, in the columns of the spot coins. Where an asset
    has several series the one that traded in the last 24 hours counts."""

    def __init__(self, w: World, rows: np.ndarray):
        self.b = w.um
        spot = w.spot
        self.shift = int(np.searchsorted(spot.times, self.b.times[0])) if self.b is not None else 0
        self.rows, self.n = rows - self.shift, spot.n
        self.mates = []
        if self.b is None:
            return
        live = Sums(self.b.traded).at(np.maximum(self.rows, 0), 24)
        self.live = (np.nan_to_num(live) > 0) & (self.rows >= 24)[:, None]
        for j, a in enumerate(spot.asset):
            self.mates += [(j, int(k)) for k in np.flatnonzero(self.b.asset == a)]

    def place(self, x: np.ndarray) -> np.ndarray:
        """``x``: decisions x perpetuals."""
        out = np.full((len(self.rows), self.n), np.nan)
        for j, k in self.mates:
            out[:, j] = np.where(np.isnan(out[:, j]) & self.live[:, k], x[:, k], out[:, j])
        return out

    def at(self, make) -> np.ndarray:
        """``make(rows)``: decisions x perpetuals, for valid rows of the perpetual tables."""
        if self.b is None:
            return np.full((len(self.rows), self.n), np.nan)
        return self.place(make(np.maximum(self.rows, 0)))


def premium(spot_level: np.ndarray, perp_level: np.ndarray) -> np.ndarray:
    """Log of perpetual over spot. Some perpetuals are quoted for 1,000 or a million coins: whole
    powers of ten are taken out."""
    with np.errstate(invalid="ignore", divide="ignore"):
        x = np.log(perp_level.astype(float) / spot_level)
    return x - np.round(x / np.log(10)) * np.log(10)


# ------------------------------------------------------------------------- bars of five minutes
def quarter_tables(w: World, first: int) -> tuple[np.ndarray, np.ndarray] | None:
    """(bought by takers, all dollar volume) of the first 5 minutes of each quarter of an hour,
    summed by hour, from hour ``first`` on. None without 5-minute bars."""
    src = w.fine_spot
    if src is None:
        return None
    b, cols = w.spot, np.asarray(src.cols)
    buy, quote = (np.zeros(b.close.shape, dtype=np.float32) for _ in range(2))
    step = 24 * 30
    for a in range(max(first, 0), len(b.times), step):
        z = min(a + step, len(b.times))
        t = src.load(12 * a, 12 * z)
        for out, k in ((buy, "buy"), (quote, "quote")):
            x = np.nan_to_num(t[k]).reshape(z - a, 12, len(cols))
            out[a:z, cols] = x[:, ::3].sum(axis=1)
    return buy, quote


# ----------------------------------------------------------------------------- volume at price
def node_distances(g: Grid) -> tuple[np.ndarray, np.ndarray]:
    """(to the nearest node above, below), in median daily ranges; ``node_cap`` where none is."""
    b, k = g.b, NODES["middle"]
    size, window = median_range(b, k["range_hours"]), k["window_hours"]
    up, down = (np.full(g.use.shape, np.nan) for _ in range(2))
    with np.errstate(invalid="ignore", divide="ignore"):
        level = np.log(b.level.astype(float))
    hour = (g.rows + 1) % 24
    for d in np.unique(g.day):                               # decisions of the day after day d
        mine = np.flatnonzero(g.day == d)
        t0 = 24 * d + 23
        if t0 + 1 < window:
            continue
        width = size[d] * NODES["bucket"]
        cols = np.flatnonzero(g.use[mine].any(axis=0) & (width > 1e-5))
        if not len(cols):
            continue
        s = slice(t0 + 1 - window, min(t0 + 25, len(b.times)))
        h, lo, q = b.high[s][:, cols], b.low[s][:, cols], b.quote[s][:, cols]
        if len(h) < window + 24:                             # the last day of the data
            fill = np.full((window + 24 - len(h), len(cols)), np.nan, dtype=np.float32)
            h, lo, q = np.vstack([h, fill]), np.vstack([lo, fill]), np.vstack([q, fill * 0])
        w = width[cols].astype(float)
        profile, edge = lv.day_profiles(h, lo, np.nan_to_num(q), w, window)
        node = lv.nodes(profile[hour[mine]], NODES["factor"])
        far = lv.centres(edge, w, profile.shape[2])[None] - level[g.rows[mine]][:, cols][:, :, None]
        for out, sign in ((up, 1.0), (down, -1.0)):
            x = np.where(node & (sign * far > 0), sign * far, np.inf).min(axis=2) / size[d, cols]
            out[np.ix_(mine, cols)] = np.minimum(x, F["node_cap"])
    return up, down


# ------------------------------------------------------------------------- columns for the market
def _own_year(x: np.ndarray) -> np.ndarray:
    """A series on the 4-hour grid in units of its own past year, a third of it, cut at 1."""
    r = pd.Series(x).rolling(365 * 6, min_periods=F["past_year_least"] * 6)
    with np.errstate(invalid="ignore", divide="ignore"):
        z = (x - r.mean().to_numpy()) / r.std().to_numpy()
    return np.clip(np.where(np.isfinite(z), z, 0.0) / 3, -1, 1)


def market_columns(w: World, u: wd.Universe, rows: np.ndarray) -> dict[str, np.ndarray]:
    b, d = w.spot, w.days_of(w.spot)
    grid = np.arange(3, len(b.times), 4)
    day = wd.day_of(grid, 60)
    use = u.eligible[np.maximum(day, 0)] & (day >= 0)[:, None]
    out = {f"market_{n}h": _own_year(rd.market_mean(past(b.level, grid, n), use))
           for n in (24, 168, 672)}
    mean = pd.DataFrame(d.level).rolling(50, min_periods=50).mean().to_numpy()
    mean = np.where((day >= 0)[:, None], mean[np.maximum(day, 0)], np.nan)
    level, j = b.level[grid], b.col(w.code(BASE["bitcoin"]))
    out["bitcoin_above_50d"] = np.where(np.isfinite(mean[:, j]), np.where(
        level[:, j] > mean[:, j], 1.0, -1.0), 0.0)
    ok = use & np.isfinite(mean)
    with np.errstate(invalid="ignore"):
        above = (ok & (level > mean)).sum(axis=1)
    count = ok.sum(axis=1)
    out["breadth"] = _own_year(np.where(count > 0, above / np.maximum(count, 1), np.nan))
    paid = np.full(len(grid), np.nan)
    if w.um is not None:
        shift = int(np.searchsorted(b.times, w.um.times[0]))
        k = grid - shift
        good, e = k >= 71, wd.universe(w)["um"].eligible
        r = k[good]
        volume = np.where(e[np.maximum(wd.day_of(r, 60), 0)], Sums(w.um.quote).at(r, 72), 0.0)
        total = volume.sum(axis=1)
        paid[good] = np.where(total > 0, (Sums(w.um.funding).at(r, 72) * volume).sum(axis=1)
                              / np.maximum(total, 1e-9), np.nan)
    out["market_funding"] = _own_year(paid)
    at = (rows + 1) // 4 - 1
    return {k: v[at] for k, v in out.items()}


# --------------------------------------------------------------------------------- the 58 columns
@dataclass
class Table:
    """One row per decision and eligible coin, in the order of the decisions."""

    x: np.ndarray                              # rows x inputs
    names: list
    groups: list                               # group of each input, "marks" for the three marks
    m: np.ndarray                              # number of the decision
    i: np.ndarray                              # coin
    y: dict                                    # holding time -> target, NaN: no outcome

    def spread(self, z: np.ndarray, shape: tuple) -> np.ndarray:
        out = np.full(shape, np.nan)
        out[self.m, self.i] = z
        return out


def coin_columns(g: Grid) -> tuple[dict, dict]:
    """({name: (group, decisions x coins)}, {mark: decisions x coins}), before ranking."""
    w, b, u, r, day = g.w, g.b, g.u, g.rows, g.day
    d, out = w.days_of(b), {}

    def put(group, name, x):
        out[name] = (group, x)
    # returns
    for n in (1, 4, 24, 72, 168, 336, 672, 1344):
        put("returns", f"ret_{n}h", past(b.level, r, n))
    for n in (24, 168, 672):
        own = out[f"ret_{n}h"][1]
        put("returns", f"ret_beta_{n}h", own - g.beta * rd.market_mean(own, g.use)[:, None])
    # volatility
    x = hourly_returns(b)
    s, q, k = Sums(x), Sums(x * x), Sums(np.isfinite(x))
    for n in (24, 168):
        put("volatility", f"vol_{n}h", _spread(s, q, k, r, n, n // 2))
    put("volatility", "vol_30d", g.vol)
    with np.errstate(invalid="ignore", divide="ignore"):
        put("volatility", "vol_24h_over_30d", out["vol_24h"][1] / g.vol)
    del x, s, q, k
    put("volatility", "best_day_28d", rolled(d.past(1), 28, True)[day])
    # trading
    quote, buy, trades = Sums(b.quote), Sums(b.buy), Sums(b.trades)
    days = BASE["eligible"]["days"]
    usual_trades = wd.rolling_median(d.trades, days, days)[day]
    with np.errstate(invalid="ignore", divide="ignore"):
        q24, t24 = quote.at(r, 24), trades.at(r, 24)
        put("trading", "volume_1h", b.quote[r] / u.median_hour[day])
        put("trading", "volume_24h", q24 / u.median_day[day])
        put("trading", "size", np.log(u.median_day[day]))
        put("trading", "trades_24h", t24 / usual_trades)
        put("trading", "trade_size", q24 / t24 / (u.median_day[day] / usual_trades))
        each = np.where(d.quote > 0, np.abs(d.past(1)) / d.quote, np.nan)
    put("trading", "illiquidity", pd.DataFrame(each).rolling(30, min_periods=25).mean()
        .to_numpy()[day])
    # balance of buyers and sellers
    for n in (1, 4, 24, 168, 672):
        put("balance", f"imb_{n}h", share(buy.at(r, n), quote.at(r, n)))
    del buy, trades, quote
    put("balance", "imb_24h_minus_7d", out["imb_24h"][1] - out["imb_168h"][1])
    for n in (24, 168):
        put("balance", f"imb_minus_ret_{n}h", ranks(out[f"imb_{n}h"][1], g.use)
            - ranks(out[f"ret_{n}h"][1], g.use))
    five = quarter_tables(w, int(r[0]) - 24)
    put("balance", "imb_quarter_24h", np.full(g.use.shape, np.nan) if five is None else share(
        Sums(five[0]).at(r, 24), Sums(five[1]).at(r, 24)))
    del five
    # place
    with np.errstate(invalid="ignore", divide="ignore"):
        for n in (24, 168, 672):
            hi, lo = rolled(b.high, n, True)[r], rolled(b.low, n, False)[r]
            put("place", f"place_{n}h", (b.level[r] - lo) / np.where(hi > lo, hi - lo, np.nan))
        high = np.where((r[:, None] - b.first[None, :]) >= 2159, rolled(b.close, 2160, True)[r],
                        np.nan)
        put("place", "below_high_90d", np.log(b.level[r] / high))
    for name, x in zip(("node_above", "node_below"), node_distances(g), strict=True):
        put("place", name, x)
    # positioning, from the perpetual
    p = Perp(w, r)
    for n in (24, 168):
        put("positioning", f"funding_{n}h", p.at(lambda k, n=n: Sums(p.b.funding).at(k, n)))
    for n in (24, 168):
        put("positioning", f"oi_change_{n}h", p.at(lambda k, n=n: past(p.b.more["oi"], k, n)))
    put("positioning", "ratio_all", p.at(lambda k: p.b.more["ls_all"][k]))
    put("positioning", "ratio_top", p.at(lambda k: p.b.more["ls_top"][k]))
    put("positioning", "imb_perp_minus_spot", p.at(lambda k: share(
        Sums(p.b.buy).at(k, 24), Sums(p.b.quote).at(k, 24))) - out["imb_24h"][1])
    perp = p.at(lambda k: p.b.level[k])
    put("positioning", "perp_over_spot", premium(b.level[r], perp))
    marks = {"no_perpetual": ~np.isfinite(perp),
             "no_positioning": ~(np.isfinite(out["oi_change_24h"][1])
                                 & np.isfinite(out["ratio_all"][1])),
             "short_history": ~np.logical_and.reduce([np.isfinite(out[n][1]) for n in (
                 "ret_1344h", "below_high_90d", "best_day_28d", "imb_672h")])}
    # the coin itself
    put("coin", "age", np.log((r[:, None] - b.first[None, :]).clip(1) / 24 + 1))
    put("coin", "beta", g.beta)
    return out, marks


def inflated(g: Grid, k: np.ndarray | None = None) -> np.ndarray:
    """Decisions x coins on which a volume says nothing: Bitcoin in the months of its zero-fee
    offer. Columns made of volume count as missing there."""
    t = g.times if k is None else g.times[k]
    out = np.zeros((len(t), g.use.shape[1]), dtype=bool)
    j = g.b.col(g.w.code(BASE["bitcoin"]))
    first, last = (pd.Timestamp(x) for x in BASE["bitcoin_volume_inflated"])
    if j >= 0:
        out[(t >= first) & (t < last + pd.Timedelta(days=1)), j] = True
    return out


def targets(g: Grid) -> dict[int, np.ndarray]:
    """Return less that of the size class, over own volatility for that time, cut."""
    cut = CONFIG["target_cut"]
    with np.errstate(invalid="ignore", divide="ignore"):
        return {h: np.clip(g.e1[h] / (g.vol * np.sqrt(h / 24)), -cut, cut) for h in HOURS}


def build(g: Grid) -> Table:
    m, i = np.nonzero(g.use)
    columns, marks = coin_columns(g)
    hour = ((g.rows + 1) % 24 // 4 - 2.5) / 2.5
    weekend = (g.times.day_of_week.to_numpy() >= 5).astype(float)
    alike = {k: ("market", v) for k, v in market_columns(g.w, g.u, g.rows).items()}
    clock = {"hour_block": ("coin", hour), "weekend": ("coin", weekend)}
    classes = {f"class_{n}": ("coin", (g.cls == c)) for c, n in enumerate(BASE["classes"]["names"])}
    names = [*columns, *classes, *alike, *clock, *marks]
    x, groups, bent = np.empty((len(m), len(names)), dtype=np.float32), [], inflated(g)
    for k, name in enumerate(names):
        if name in columns:
            group, v = columns.pop(name)
            of_volume = group in ("trading", "balance") or name == "imb_perp_minus_spot"
            v = np.nan_to_num(ranks(v, g.use & ~bent if of_volume else g.use))[m, i]
        elif name in marks:
            group, v = "marks", marks[name][m, i]
        elif name in classes:
            group, v = classes[name][0], classes[name][1][m, i]
        else:
            group, v = (alike | clock)[name]
            v = v[m]
        x[:, k] = v
        groups.append(group)
    y = {h: v[m, i].astype(np.float32) for h, v in targets(g).items()}
    return Table(x, names, groups, m, i, y)
