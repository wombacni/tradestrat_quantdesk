"""The book, hour by hour (plan, section 2, steps 6 to 13, and the safe form).

Row k is the bar that ENDS at ``times[k]``. One hour goes in this order:

    1  a coin that will never trade again is closed at its last close
    2  fills at the open of bar k: parts that are due go out, the new part comes in
    3  the bar: gain to the close, forced closing (safe form), funding on what is still held
    4  equity at the close; then, if this is a decision hour, the next part is sized

A part is one decision: units of the best fifth (above zero) and of the worst (below zero), fixed at
the fill. All living parts in a coin are one position; only its change is traded and costs.
Money is in units of the first equity (1.0). ``q`` has two rows: units held by long and by short
parts; its sum over the rows is the net position.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

HOUR = pd.Timedelta(hours=1)


@dataclass
class Market:
    """Perpetuals, bars x coins. ``mark``: last traded close, carried on."""

    times: pd.DatetimeIndex
    names: list
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    mark: np.ndarray
    traded: np.ndarray
    hs: np.ndarray                      # half-spread, a fraction; NaN: not known
    funding: np.ndarray                 # rate paid at stamps inside the bar, else 0

    @property
    def last(self) -> np.ndarray:
        """Row of the last trade of every coin, -1 without any."""
        t = self.traded
        return np.where(t.any(axis=0), len(t) - 1 - np.argmax(t[::-1], axis=0), -1)


@dataclass(frozen=True)
class Rules:
    """``parts``: equal parts of the equity, each long and short. ``cap``, ``margin``: the safe form
    (None: off); ``free``: the most of the equity that margins may bind."""

    parts: int = 42
    hold: int = 168                     # hours
    wait: int = 2                       # rows from the decision to the fill bar
    fee: float = 5e-4
    spread_times: float = 1.0
    no_spread: float = 20e-4
    end_times: float = 3.0
    cap: float | None = None
    margin: float | None = None
    close_at: float = 0.36
    free: float | None = None


@dataclass
class Order:
    """A decision: which coins (columns, no repeats), long and short."""

    row: int
    long: np.ndarray
    short: np.ndarray


@dataclass
class Part:
    number: int                         # of the order
    coins: np.ndarray
    units: np.ndarray                   # above zero long, below zero short
    price: np.ndarray                   # fill price
    entry: int                          # row of the fill
    exit: int                           # row at whose open it is due


@dataclass
class Waiting:
    number: int
    fill: int
    equity: float                       # at the decision
    coins: np.ndarray
    money: np.ndarray                   # above zero long, below zero short


@dataclass
class Book:
    """``days``: labels of the days (00:00 to 00:00). Money tables are days x coins in units of the
    first equity; ``price`` and ``funding`` have long parts in row 0, short ones in row 1."""

    names: list
    days: pd.DatetimeIndex
    equity: np.ndarray                  # days + 1
    price: np.ndarray                   # days x 2 x coins
    funding: np.ndarray                 # days x 2 x coins, above zero: received
    cost: np.ndarray                    # days x coins
    traded: np.ndarray                  # money traded a day
    gross: np.ndarray                   # sum of |net position| over equity, mean of the day's hours
    short: np.ndarray                   # largest net short over equity in any hour of the day
    margins: np.ndarray                 # margins over equity, day's mean and largest (days x 2)
    counts: dict = field(default_factory=dict)
    scaled: list = field(default_factory=list)      # days on which free cash cut a part
    # (row, coin, money lost, would the price of the coin's last new part have closed it too)
    forced: list = field(default_factory=list)
    deals: pd.DataFrame | None = None   # every piece of a part from its fill to its end
    money: dict = field(default_factory=dict)       # order -> money meant for each side

    def frame(self) -> pd.DataFrame:
        """Daily returns on the equity at the start of the day: net = price + funding - cost."""
        e = self.equity[:-1]
        out = pd.DataFrame({"net": np.diff(self.equity) / e,
                            "price": self.price.sum(axis=(1, 2)) / e,
                            "funding": self.funding.sum(axis=(1, 2)) / e,
                            "cost": self.cost.sum(axis=1) / e, "turn": self.traded / e,
                            "exposure": self.gross, "short": self.short}, index=self.days)
        return out

    def by_coin(self, days=None) -> np.ndarray:
        """Net contribution, days x coins, on the equity at the start of the day."""
        x = (self.price + self.funding).sum(axis=1) - self.cost
        return x / self.equity[:-1, None]


def entry_price(old: np.ndarray, new: np.ndarray, entry: np.ndarray, price: np.ndarray
                ) -> np.ndarray:
    """Mean entry price of net positions that go from ``old`` to ``new`` units at ``price``."""
    same = old * new > 0
    more = same & (np.abs(new) > np.abs(old))
    out = np.where(same, entry, price)                       # a change of side or a start: price
    grown = np.abs(new) - np.abs(old)
    mixed = (np.abs(old) * entry + grown * price) / np.where(more, np.abs(new), 1.0)
    return np.where(new == 0, 0.0, np.where(more, mixed, out))


def held(parts: list[Part], n: int) -> np.ndarray:
    """Units of all parts by coin: row 0 long parts, row 1 short parts."""
    if not parts:
        return np.zeros((2, n))
    c, u = np.concatenate([p.coins for p in parts]), np.concatenate([p.units for p in parts])
    return np.stack([np.bincount(c, np.maximum(u, 0), n), np.bincount(c, np.minimum(u, 0), n)])


def sized(o: Order, number: int, equity: float, net: np.ndarray, mark: np.ndarray, r: Rules
          ) -> Waiting:
    """The money of a new part. ``net``: units held after the parts that are due have gone."""
    side = equity / r.parts
    long = np.full(len(o.long), side / max(len(o.long), 1))
    short = np.full(len(o.short), side / max(len(o.short), 1))
    if r.cap is not None and len(o.short):
        now = -net[o.short] * mark[o.short]                  # money already short, longs taken off
        allowed = np.minimum(short, np.maximum(r.cap * equity - now, 0.0))
        long = long * (1 - (short - allowed).sum() / side)
        short = allowed
    return Waiting(number, o.row + r.wait, equity, np.concatenate([o.long, o.short]),
                   np.concatenate([long, -short]))


def fitting(q: np.ndarray, base: np.ndarray, new: np.ndarray, entry: np.ndarray,
            price: np.ndarray, limit: float, margin: float) -> float:
    """The largest share of the new part with which the margins stay within ``limit``; 0 if even
    without it they do not. ``q``: net before the fill, ``base``: after the parts due have gone."""
    def bound(s):
        after = base + s * new
        return margin * (np.abs(after) * entry_price(q, after, entry, price)).sum()
    if bound(1.0) <= limit:
        return 1.0
    if bound(0.0) > limit:
        return 0.0
    low, high = 0.0, 1.0
    for _ in range(40):
        mid = (low + high) / 2
        low, high = (mid, high) if bound(mid) <= limit else (low, mid)
    return low


def run(m: Market, orders: list[Order], r: Rules, first: int | None = None) -> Book:
    """The book from the first decision to the last bar."""
    n, stop = len(m.names), len(m.times)
    start = orders[0].row if first is None else first
    by_row = {o.row: (i, o) for i, o in enumerate(orders)}
    if len(by_row) != len(orders):
        raise ValueError("two decisions on one row")
    day_of = ((m.times - HOUR).normalize() - (m.times[start] - HOUR).normalize()).days.to_numpy()
    size = day_of[-1] + 1
    b = Book(m.names, (m.times[start] - HOUR).normalize() + pd.to_timedelta(np.arange(size), "D"),
             np.ones(size + 1), np.zeros((size, 2, n)), np.zeros((size, 2, n)), np.zeros((size, n)),
             np.zeros(size), np.zeros(size), np.zeros(size), np.zeros((size, 2)),
             {k: 0 for k in ("orders", "empty", "no trade at the fill", "closed late", "ended",
                             "forced", "dropped before the fill")})
    end_of = m.last
    parts, waiting, deals = [], [], []
    q, entry, equity = np.zeros((2, n)), np.zeros(n), 1.0
    fresh = np.zeros(n)                 # price of the last new part in a coin; described only

    def leave(p: Part, go: np.ndarray, k: int, price: np.ndarray, why: str) -> None:
        """The marked coins of a part end at ``price`` in row k."""
        if go.any():
            c = p.coins[go]
            deals.append((np.full(len(c), p.number), c, p.units[go], np.full(len(c), p.entry),
                          p.price[go], np.full(len(c), k), price[c], np.full(len(c), why)))
            p.coins, p.units, p.price = p.coins[~go], p.units[~go], p.price[~go]

    for k in range(start, stop):
        d = day_of[k]
        before, now = m.mark[k - 1].astype(float), m.mark[k].astype(float)
        side_cost = r.fee + r.spread_times * np.where(np.isfinite(m.hs[k - 1]), m.hs[k - 1],
                                                      r.no_spread)
        paid = 0.0
        # 1 ----------------------------------------------------------- coins that are over
        over = np.flatnonzero(q.any(axis=0) & (end_of < k))
        if len(over):
            for p in parts:
                leave(p, np.isin(p.coins, over), k, before, "ended")
            value = np.abs(q[:, over].sum(axis=0)) * before[over]
            last = m.hs[end_of[over], over]
            fee = r.end_times * (r.fee + r.spread_times * np.where(np.isfinite(last), last,
                                                                   r.no_spread))
            b.cost[d, over] += value * fee
            b.traded[d] += value.sum()
            paid += (value * fee).sum()
            b.counts["ended"] += len(over)
            q[:, over] = 0.0
            entry[over] = 0.0
        # 2 ----------------------------------------------------------------------- fills
        new, price, on = q, None, m.traded[k]
        due = [p for p in parts if p.exit <= k]
        coming = [w for w in waiting if w.fill == k]
        if due or coming:
            price = np.where(on, m.open[k], 0.0).astype(float)
            for p in due:
                go = on[p.coins]
                b.counts["closed late"] += int((~go).sum()) if p.exit == k else 0
                leave(p, go, k, price, "due" if p.exit == k else "late")
            parts = [p for p in parts if len(p.coins)]
            for w in coming:
                go = on[w.coins] & (w.money != 0)
                b.counts["no trade at the fill"] += int((~on[w.coins]).sum())
                c = w.coins[go]
                units = w.money[go] / price[c]
                if r.free is not None and len(c):
                    base = held(parts, n).sum(axis=0)
                    extra = np.bincount(c, units, n)
                    s = fitting(q.sum(axis=0), base, extra, entry, price, r.free * w.equity,
                                r.margin)
                    if s < 1:
                        b.scaled.append(b.days[d])
                        units = units * s
                if len(c) and units.any():
                    parts.append(Part(w.number, c, units, price[c], k, k + r.hold))
                    fresh[c] = price[c]
            waiting = [w for w in waiting if w.fill != k]
            new = held(parts, n)
            change = new.sum(axis=0) - q.sum(axis=0)
            value = np.where(on, np.abs(change) * price, 0.0)
            b.cost[d] += value * side_cost
            b.traded[d] += value.sum()
            paid += (value * side_cost).sum()
            entry = entry_price(q.sum(axis=0), new.sum(axis=0), entry, price)
        # 3 --------------------------------------------------------------------- the bar
        some = q.any(axis=0) | new.any(axis=0)
        gain = np.zeros((2, n))
        gain[:, some] = q[:, some] * (now - before)[some]
        if price is not None:
            gain[:, on] += (new - q)[:, on] * (now - price)[on]
        q = new
        if r.margin is not None:
            net = q.sum(axis=0)
            hit = on & (((net < 0) & (m.high[k] >= (1 + r.close_at) * entry))
                        | ((net > 0) & (m.low[k] <= (1 - r.close_at) * entry)))
            if hit.any():
                out = entry * np.where(net < 0, 1 + r.margin, 1 - r.margin)
                gain[:, hit] += q[:, hit] * (out - now)[hit]
                for p in parts:
                    leave(p, hit[p.coins], k, out, "forced")
                for w in waiting:                             # decided before the closing
                    lost = hit[w.coins] & (w.money != 0)
                    b.counts["dropped before the fill"] += int(lost.sum())
                    w.money = np.where(lost, 0.0, w.money)
                for c in np.flatnonzero(hit):
                    also = (m.high[k, c] >= (1 + r.close_at) * fresh[c] if net[c] < 0
                            else m.low[k, c] <= (1 - r.close_at) * fresh[c])
                    b.forced.append((k, int(c), float(r.margin * abs(net[c]) * entry[c]),
                                     bool(also)))
                b.counts["forced"] += int(hit.sum())
                q = np.where(hit, 0.0, q)
                entry = np.where(hit, 0.0, entry)
        rate = np.nan_to_num(m.funding[k])
        flow = np.zeros((2, n))
        if rate.any():
            flow = -q * np.where(q.any(axis=0), now, 0.0) * rate
        b.price[d] += gain
        b.funding[d] += flow
        # 4 ------------------------------------------------------------------ the close
        equity += gain.sum() + flow.sum() - paid
        if equity <= 0:
            raise RuntimeError(f"the equity is gone on {m.times[k]}")
        b.equity[d + 1:] = equity
        net = q.sum(axis=0)
        worth = np.where(net != 0, net * now, 0.0)
        b.gross[d] += np.abs(worth).sum() / equity / 24
        b.short[d] = max(b.short[d], -worth.min() / equity)
        if r.margin is not None:
            x = r.margin * (np.abs(net) * entry).sum() / equity
            b.margins[d] = b.margins[d, 0] + x / 24, max(b.margins[d, 1], x)
        if k in by_row:
            i, o = by_row[k]
            b.counts["orders"] += 1
            b.money[i] = equity / r.parts
            if len(o.long) and len(o.short):
                stay = held([p for p in parts if p.exit > k + r.wait], n).sum(axis=0)
                waiting.append(sized(o, i, equity, stay, np.nan_to_num(now), r))
            else:
                b.counts["empty"] += 1
    final = m.mark[-1].astype(float)
    for p in parts:
        leave(p, np.ones(len(p.coins), bool), stop, final, "open")
    columns = ("part", "coin", "units", "entry", "entry_price", "exit", "exit_price", "why")
    b.deals = pd.DataFrame({c: np.concatenate([x[i] for x in deals]) if deals else []
                            for i, c in enumerate(columns)})
    return b


def gains_of_deals(m: Market, deals: pd.DataFrame) -> pd.DataFrame:
    """Gain of every piece from its own prices and stamps, without the hourly path: a second
    reckoning. The stamps of rows ``entry`` to ``exit`` - 1 fall into the time it was held."""
    c, a, z = (deals[x].to_numpy(int) for x in ("coin", "entry", "exit"))
    mark, rate = np.nan_to_num(m.mark).astype(float), np.nan_to_num(m.funding).astype(float)
    paid = np.vstack([np.zeros((1, mark.shape[1])), np.cumsum(mark * rate, axis=0)])
    u = deals["units"].to_numpy(float)
    return pd.DataFrame({
        "price": u * (deals["exit_price"] - deals["entry_price"]).to_numpy(float),
        "funding": -u * (paid[z, c] - paid[a, c])}, index=deals.index)
