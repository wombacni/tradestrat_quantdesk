"""Books of what passes: long only, no leverage, picks at equal weight in overlapping slices.

A book lives on its level's own decision grid (15 minutes, 4 hours, a day; events on every bar) and
is marked at the fill prices of that grid; days are sums of its steps. The weights engine of the
bench takes daily prices and one fixed cost a coin, so the finished daily path goes through
``bench.series.run_series``, which books the T-bill, checks the run and writes the register row.

    slices   the last H / step decisions share the account; a decision without picks stays cash
    events   the live events share the account equally, one position a coin (an event of a coin
             that is still held is skipped), at most a twentieth of the book in one
    classes  the comparison: the book's weight in each size class spread over all eligible coins of
             that class at the moment of the pick. It pays no costs, which is hard on the book
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd
from crypto_base import costs, stats
from crypto_base import readings as rd
from crypto_base import world as wd
from crypto_base.settings import CONFIG as BASE
from crypto_base.world import World

from .middle_long import Bench
from .settings import CONFIG, ID, Cell
from .trend import drawdown, owner_measure

V = CONFIG["verdict"]
EVENTS = ("B3", "B3L", "B5", "K3", "K5", "P1", "P2", "P3")
CAP = CONFIG["event_books"]["most"]


@dataclass
class Path:
    """Daily sums, by the day of the fill: return before costs, fees, half-spreads, comparison."""

    days: pd.DatetimeIndex
    gross: np.ndarray
    turnover: np.ndarray
    spread: np.ndarray
    compare: np.ndarray
    exposure: np.ndarray
    entries: int
    trades: np.ndarray = field(default_factory=lambda: np.zeros(0))
    round_trips: int = 0                                  # positions that were entered and left

    def cost(self, fee: str = BASE["headline_fee"]) -> np.ndarray:
        return self.turnover * rd.fee(fee) + self.spread

    def net(self, fee: str = BASE["headline_fee"]) -> np.ndarray:
        return self.gross - self.cost(fee)


class Walker:
    """Holds the weights from step to step; blocks of steps can be pushed one after another."""

    def __init__(self, coins: int, slices: int, events: bool):
        self.now, self.m, self.events = np.zeros(coins), slices, events
        self.old = np.zeros((slices - 1, coins)) if slices > 1 else np.zeros((0, coins))
        self.old_like = self.old.copy()
        self.busy = np.zeros(coins, dtype=int)            # steps a coin's last event is still held
        self.steps: list = []
        self.entries = self.exits = 0

    def targets(self, picks: np.ndarray, use: np.ndarray, cls: np.ndarray):
        """(weights after each decision, the comparison's), steps x coins."""
        k = len(picks)
        if self.events:
            picks = self._single(picks)
        n = picks.sum(axis=1, keepdims=True)
        own = picks / np.maximum(n, 1)
        like = np.zeros_like(own)
        for g in range(3):
            mine = use & (cls == g)
            share = (own * (cls == g)).sum(axis=1, keepdims=True)
            like += np.where(mine, share / np.maximum(mine.sum(axis=1, keepdims=True), 1), 0.0)
        # a new listing has no class yet: middle and small coins together stand for it
        rest = use & (cls >= wd.MIDDLE)
        share = (own * (cls < 0)).sum(axis=1, keepdims=True)
        like += np.where(rest, share / np.maximum(rest.sum(axis=1, keepdims=True), 1), 0.0)
        if self.events:                                   # counts of picks, scaled further down
            own, like = own * n, like * n
        a, b = np.vstack([self.old, own]), np.vstack([self.old_like, like])
        self.old, self.old_like = a[len(a) - self.m + 1:], b[len(b) - self.m + 1:]
        w, v = _rolled(a, self.m, k), _rolled(b, self.m, k)
        if self.events:
            live = np.maximum(w.sum(axis=1, keepdims=True), 1)
            scale = np.minimum(1 / live, CAP)
            return w * scale, v * scale
        return w / self.m, v / self.m

    def _single(self, picks: np.ndarray) -> np.ndarray:
        """Events of coins that are not held already."""
        out = np.zeros(picks.shape, dtype=bool)
        for t in range(len(picks)):
            out[t] = picks[t] & (self.busy <= 0)
            self.busy = np.where(out[t], self.m, self.busy) - 1
        return out

    def push(self, days: np.ndarray, picks, use, cls, ret: np.ndarray, hs: np.ndarray) -> None:
        """``ret``: steps x coins, from this step's fill to the next one. ``hs``: half-spread at
        the fill."""
        w, like = self.targets(picks, use, cls)
        ret, hs = np.nan_to_num(ret), np.nan_to_num(hs)
        for k in range(len(w)):
            trade = np.abs(w[k] - self.now)
            self.entries += int(((w[k] > 1e-12) & (self.now <= 1e-12)).sum())
            self.exits += int(((w[k] <= 1e-12) & (self.now > 1e-12)).sum())
            g = float(w[k] @ ret[k])
            self.steps.append((days[k], g, trade.sum(), float(trade @ hs[k]),
                               float(like[k] @ ret[k]), w[k].sum()))
            self.now = w[k] * (1 + ret[k]) / max(1 + g, 1e-9)

    def path(self) -> Path:
        t = pd.DataFrame(self.steps, columns=["day", "gross", "turnover", "spread", "compare",
                                              "exposure"])
        g = t.groupby("day")
        s = g[["gross", "turnover", "spread", "compare"]].sum().join(g["exposure"].mean())
        s = s.reindex(pd.date_range(s.index[0], s.index[-1]), fill_value=0.0)
        return Path(s.index, *(s[k].to_numpy() for k in ("gross", "turnover", "spread", "compare",
                                                         "exposure")), self.entries,
                    round_trips=self.exits)


def _rolled(x: np.ndarray, m: int, k: int) -> np.ndarray:
    """Sums of the last m rows for the last k rows of x (fewer where x begins)."""
    c = np.vstack([np.zeros((1, x.shape[1])), np.cumsum(x, axis=0)])
    end = np.arange(len(x) - k, len(x)) + 1
    return np.maximum(c[end] - c[np.maximum(end - m, 0)], 0.0)


# ----------------------------------------------------------------------- middle and long level
def bench_path(b: Bench, rows: np.ndarray, picks: np.ndarray, h: int, events: bool,
               end: str | None = None) -> Path:
    """Path of picks (signal rows x coins) of one bench, held ``h`` bars."""
    step = int(np.diff(rows).min()) if len(rows) > 1 else 1  # the first two may lie apart
    grid = np.arange(rows[0], rows[-1] + 1, step)           # rows lost to a standstill: no picks
    at = np.searchsorted(grid, rows)
    full = np.zeros((len(grid), picks.shape[1]), dtype=bool)
    full[at] = picks
    out = rd.Outcomes(b.b, b.level, b.early, end or b.end)
    off, size = out.form.offset, len(b.b.times)
    keep = grid + off + step < size
    grid, full = grid[keep], full[keep]
    full &= out.fills.ok[grid + off]                        # an order without a fill is void
    price = out.fills.price
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = price[grid + off + step] / price[grid + off] - 1
    if out.fills.paid is not None:
        p = out.paid_from
        ret = ret - (out.fills.paid[grid + p + step] - out.fills.paid[grid + p])
    day = np.maximum(wd.day_of(grid, b.b.minutes), 0)
    w = Walker(b.b.n, max(h // step, 1), events)
    w.push(_days(b.b.times[grid + out.paid_from]), full, b.u.eligible[day], b.u.cls[day], ret,
           b.b.hs[grid + out.paid_from])
    return w.path()


def _days(t: pd.DatetimeIndex) -> np.ndarray:
    return pd.DatetimeIndex(t).normalize().to_numpy()


def four_books(w: World, market: str, level: str) -> dict[str, Path]:
    """What a passing book must add to: all coins, trend of 28 days, the last losers, the
    winners of 28 days. The short level uses those of the middle one."""
    where = "long" if level == "long" else "middle"
    b = Bench(w, market, where)
    v, per = b.v, 1440 // b.b.minutes
    past = v.at(b.b.past(28 * per))
    back = 7 * per if where == "long" else per
    winners = rd.outer(past, v.use)[0]
    losers = rd.outer(v.at(b.b.past(back)), v.use)[1]
    rising = v.use & (past > 0)
    rising[:, [j for j in (b.btc, b.eth) if j >= 0]] = False
    hold = {"all_coins": (v.use, 1), "trend_28": (rising, 1), "losers": (losers, back),
            "winners_28": (winners, 7 * per)}
    hold["basket"] = (v.use & (v.cls == wd.SMALL), 1)
    out = {}
    for name, (pick, h) in hold.items():
        out[name] = bench_path(b, v.rows, pick, h, False)
    # the trend book holds part of its account: scaled by the share of coins that rise
    share = pd.Series(rising.sum(axis=1) / np.maximum(v.use.sum(axis=1), 1),
                      index=_days(b.b.times[v.rows])).groupby(level=0).mean()
    p = out["trend_28"]
    k = share.reindex(p.days).fillna(0.0).to_numpy()
    p.gross, p.turnover, p.spread = p.gross * k, p.turnover * k, p.spread * k
    return out


# --------------------------------------------------------------------------------- short level
def short_path(run, cell: Cell, side: int) -> Path:
    """The same for a short cell, month by month, from the picks kept by ``short.Run``."""
    from .short import Month

    events, step = cell.family in EVENTS, 1 if cell.family in EVENTS else 3
    n = len(run.cols)
    w = Walker(n, max(cell.h // step, 1), events)
    for first, stop in run.edges:
        m = Month(run, first, stop)
        rows = np.arange(m.own.start, m.own.stop)
        rows = rows[(m.rows[rows] >= run.first) & ((m.rows[rows] + 1) % step == 0)]
        rows = rows[rows + m.offset + step < len(m.rows)]
        if not len(rows):
            continue
        picks = np.zeros((len(m.rows), n), dtype=bool)
        for part in run.picks[cell.name]:
            if part[0].size == 0 or not first <= part[0][0] < stop:
                continue
            if events:
                keep = part[2] == (0 if side == 1 else 1)
                picks[part[0][keep] - m.lo, part[1][keep]] = True
            else:
                bits = np.unpackbits(part[1 if side == 1 else 2], axis=1, count=n).astype(bool)
                picks[part[0] - m.lo] = bits
        o = m.offset
        price, paid = m.fills.price, m.fills.paid
        with np.errstate(invalid="ignore", divide="ignore"):
            ret = price[rows + o + step] / price[rows + o] - 1
        ret = ret - (paid[rows + o - 1 + step] - paid[rows + o - 1])
        w.push(_days(m.times[rows + o - 1]), picks[rows] & m.fills.ok[rows + o], m.use[rows],
               m.cls[rows], ret, m.hs[rows + o - 1])
    return w.path()


# ----------------------------------------------------------------------------------- judging
def regress(path: Path, four: dict[str, Path], level: str, after: bool) -> dict:
    from bench.stats import newey_west_alpha

    y = pd.Series(path.net() if after else path.gross, index=path.days)
    x = pd.DataFrame({k: pd.Series(p.net() if after else p.gross, index=p.days)
                      for k, p in four.items()})
    x = x.reindex(y.index).dropna()
    y = y.loc[x.index]
    # a cell that is one of the four is not regressed on itself
    x = x[[k for k in x if not np.allclose(x[k], y, rtol=0, atol=1e-10) and x[k].std() > 0]]
    if len(x) < 100 or y.std() == 0:
        return {"alpha": np.nan, "t": np.nan}
    fit = newey_west_alpha(y, x, lags=V["newey_west"][level], ppy=365)
    return {"alpha": float(fit["alpha_ann"]), "t": float(fit["t_alpha"])}


def chances(path: Path) -> dict:
    """How often the book trades and how long it sits still."""
    on, years = path.exposure > 1e-9, len(path.days) / 365
    flat = best = 0
    for x in on:
        flat = 0 if x else flat + 1
        best = max(best, flat)
    net = path.net()
    up, down = net[on & (net > 0)], net[on & (net < 0)]
    return {"entries_a_year": path.entries / years,
            "round_trips_a_year": path.round_trips / years,
            "share_of_days_invested": float(on.mean()),
            "longest_flat_days": int(best),
            "hit_rate_days": float(len(up) / max(len(up) + len(down), 1)),
            "average_gain_day": float(up.mean()) if len(up) else np.nan,
            "average_loss_day": float(down.mean()) if len(down) else np.nan,
            "turnover_a_year": float(path.turnover.sum() / years)}


def concentration(path: Path) -> dict:
    """Share of the book's gain over its comparison that comes from the best month, and the best
    one in a hundred days."""
    d = pd.Series(path.net() - path.compare, index=path.days)
    total = d.sum()
    if not total > 0:
        return {"from_best_month": np.nan, "from_best_days": np.nan}
    months = d.groupby([d.index.year, d.index.month]).sum()
    k = max(1, len(d) // 100)
    return {"from_best_month": float(months.max() / total),
            "from_best_days": float(d.nlargest(k).sum() / total)}


def timed(cell: Cell) -> bool:
    """Cells that time a basket of the small class instead of choosing coins."""
    return cell.readings == ("basket",)


def judge(cell: Cell, path: Path, four: dict[str, Path], draws: int) -> dict:
    """Points 4 and 5 of the plan's section 6, and the numbers beside them."""
    level, diff = cell.level, path.net() - path.compare
    if timed(cell):
        # against the same basket (K6: against all coins) held all the time, at equal exposure
        base = four["all_coins"] if cell.family == "K6" else four["basket"]
        k = path.exposure.mean() / max(base.exposure.mean(), 1e-9)
        same = pd.Series(base.gross * k, index=base.days).reindex(path.days).fillna(0.0)
        path = replace(path, compare=same.to_numpy())
        diff = path.net() - path.compare
    books = {k: p for k, p in four.items() if k != "basket"}
    got = stats.interval(diff, V["block_days"][level], draws, 1)
    before, after = (regress(path, books, level, x) for x in (False, True))
    years = pd.Series(diff, index=path.days).groupby(path.days.year).sum()
    return {"a_day_low": got["low"], "a_day": got["mean"], "a_day_high": got["high"],
            "alpha_t_before": before["t"], "alpha_t_after": after["t"],
            "alpha_after": after["alpha"], "pays": bool(got["low"] > 0),
            "adds": bool(min(before["t"], after["t"]) >= V["alpha_t"])
            if np.isfinite([before["t"], after["t"]]).all() else False,
            **{f"net_{k}_a_year": float(path.net(k).mean() * 365) for k in BASE["fees_bps"]},
            "largest_loss": float(drawdown(path.net())), **concentration(path), **chances(path),
            **{f"year_{y}": float(v) for y, v in years.items()}}


def through_bench(path: Path, cell: str, book: str, panel, team, register: bool, usdt=None):
    """The daily path as a run of the bench: turned into dollars, T-bill deducted, one register row
    on real data."""
    from bench import engine, series

    if panel is None:
        return None
    start, end = engine.eval_window(panel.prices.index, panel.eval_start, panel.eval_end)
    days = panel.prices.index[start: end + 1]

    def on(x):
        return pd.Series(x, index=path.days).reindex(days).fillna(0.0)
    info = None if not register else engine.RunInfo(
        team=team, candidate=ID, hypothesis_id="books", purpose="dev",
        params={"cell": cell, "book": book})
    gross = on(path.gross)
    if usdt is not None:
        change = usdt.reindex(days).ffill().pct_change().fillna(0.0)
        gross = (1 + gross) * (1 + change) - 1
    return series.run_series(panel, gross, info=info, cost=on(path.cost()),
                             exposure=on(path.exposure), lag=1, cash="zero", basis="total",
                             note=f"{ID} {cell}: path on the {book} grid, marked at its fills",
                             register=register)


# ------------------------------------------------------------------------- the waiting order
def waiting(fine, hourly: wd.Bars, u: wd.Universe, level: str, rows: np.ndarray, cols: np.ndarray,
            h_minutes: int, fee: str = BASE["headline_fee"], most: int = 20000) -> dict:
    """Buying with a limit order at the close of the bar before the fill bar, against buying at
    once, on the same signals (a random ``most`` of them). ``rows``: of the 5-minute grid, the last
    bar that had ended at the signal. Unfilled parts earn nothing and count."""
    if fine is None or not len(rows):
        return {}
    back = {int(c): k for k, c in enumerate(fine.cols)}
    good = np.array([int(c) in back for c in cols])
    rows, cols = rows[good], cols[good]
    if len(rows) > most:
        pick = np.sort(np.random.default_rng(BASE["seed"]).choice(len(rows), most, replace=False))
        rows, cols = rows[pick], cols[pick]
    delay = BASE["levels"][level]["bar"] // 5                 # one full bar of the level
    span, hold = BASE["waiting"]["bars"][level], h_minutes // 5
    size, order = len(fine.times), np.argsort(rows, kind="stable")
    shares, wait_r, now_r, block, table = [], [], [], None, None
    enter, leave, instant = (rd.fee(fee, waiting=True), rd.fee(fee), rd.fee(fee))
    for k in order:
        r, j = int(rows[k]) + delay, back[int(cols[k])]
        if r + max(span, hold) + 14 >= size:
            continue
        if block is None or r + max(span, hold) + 14 >= block[1] or r < block[0]:
            block = (r, min(r + 40 * 288 + max(span, hold), size))
            table = fine.load(*block)
        a = r - block[0]
        limit = float(table["close"][a, j])
        tail = np.flatnonzero(table["trades"][a + 1 + hold:, j] > 0)
        first = np.flatnonzero(table["trades"][a + 1: a + 14, j] > 0)
        if not np.isfinite(limit) or not len(tail) or not len(first):
            continue
        s = slice(a + 1, a + 1 + span)
        out = float(table["open"][a + 1 + hold + tail[0], j])
        price = float(table["open"][a + 1 + first[0], j])
        d = max(wd.day_of(np.array([rows[k]]), 5)[0], 0)
        usd, hs = _order(u, d, cols[k]), float(np.nan_to_num(hourly.hs[
            min(24 * (d + 1) - 1, len(hourly.hs) - 1), cols[k]]))
        p = np.concatenate([table[x][s, j] for x in ("open", "high", "low", "close")])
        got, _ = costs.waiting_fill(limit, usd, table["low"][s, j], (table["quote"] - table["buy"]
                                                                     )[s, j], costs.price_step(p),
                                    span)
        shares.append(got)
        wait_r.append(got * (out / limit - 1 - enter - leave - hs))
        now_r.append(out / price - 1 - 2 * instant - 2 * hs)
    if not shares:
        return {}
    return {"orders": len(shares), "filled": float(np.mean(shares)),
            "waiting_mean": float(np.mean(wait_r)), "immediate_mean": float(np.mean(now_r))}


def _order(u: wd.Universe, day: int, col: int) -> float:
    """The largest order without impact; a new listing without 30 days of volume gets that of a coin
    at the floor."""
    usd = float(u.order[day, col])
    return usd if np.isfinite(usd) else float(BASE["order"]["share_of_volume"]
                                              * BASE["eligible"]["dollar_volume"])


def larger_orders(b: Bench, rows: np.ndarray, picks: np.ndarray) -> float:
    """Extra cost a side of orders of 5,000 USD by the square-root rule, mean over the picks."""
    r, k = np.nonzero(picks)
    return extra_cost(b.u, wd.day_of(rows[r], b.b.minutes), k)


def extra_cost(u: wd.Universe, day: np.ndarray, cols: np.ndarray) -> float:
    d = np.maximum(day, 0)
    x = costs.impact(BASE["order"]["beside_usd"], u.median_day[d, cols], u.sigma[d, cols]
                     / np.sqrt(365))
    return float(np.nanmean(x)) if len(x) else np.nan


__all__ = ["Path", "bench_path", "four_books", "judge", "owner_measure", "short_path"]
