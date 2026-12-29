"""The money of the depot, hour by hour: steps 6 to 12 of the plan, for the form ``stakes`` alone.

Stakes, entry prices, free money and closing prices are those of the frozen ledger
(``v2_engine.Ledger``); the hour goes as in its ``run``. Own here are only three things the read did
not need: the first purchase in one go, a coin that is over from an hour that is known on the day,
and a list of every trade. With neither of the first two it gives the daily returns of ``run``
(``tests/test_coin_rank.py`` and ``scripts/coin_rank_proof.py`` hold them against each other).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .frozen import ve, we

NEVER = 10**9


@dataclass
class Trade:
    row: int
    coin: int
    old: float                                         # units before and after
    new: float
    price: float
    cost: float
    why: str                                           # "rule", "lost" or "ended"


@dataclass
class Incoming:
    """Money of a part on its way: above zero long, below zero short."""

    fill: int
    exit: int
    coins: np.ndarray
    money: np.ndarray


@dataclass
class Course:
    equity: np.ndarray                                 # at the end of each row, from ``start``
    funding: np.ndarray                                # received (+) or paid (-) in each row
    cost: np.ndarray
    trades: list = field(default_factory=list)
    lost: list = field(default_factory=list)           # (row, coin, worth at the last mark)
    scaled: list = field(default_factory=list)         # (row, share of the part that came in)
    uncovered: list = field(default_factory=list)      # (row, free money over equity)
    realised: float = 0.0                              # price gains of what was given back or lost
    left_out: list = field(default_factory=list)       # coins the first purchase could not trade
    ledger: ve.Ledger | None = None
    begun: np.ndarray | None = None                    # row in which each position was opened


def money_of(o: we.Order, equity: float, parts: int) -> tuple[np.ndarray, np.ndarray]:
    side = equity / parts
    return np.concatenate([o.long, o.short]), np.concatenate(
        [np.full(len(o.long), side / max(len(o.long), 1)),
         np.full(len(o.short), -side / max(len(o.short), 1))])


def run(m: we.Market, orders: list[we.Order], r: ve.Rules, start: int, stop: int | None = None,
        over: np.ndarray | None = None,
        first: list[tuple[we.Order, np.ndarray]] | None = None) -> Course:
    """From the decision on row ``start`` to the row before ``stop``. ``over``: row from which on a
    coin has ended. ``first``: the orders up to ``start`` whose parts still live, and which of their
    coins the rule would still hold (``survivors``): they are bought at the fill of ``start``, equal
    dollars a part; a coin that is not bought leaves its money idle; each part keeps its own end.
    """
    n, stop = len(m.names), len(m.times) if stop is None else stop
    over = np.full(n, NEVER) if over is None else over
    by_row = {o.row: o for o in orders if o.row >= start + bool(first)}
    x, parts, waiting = ve.Ledger(1, n, r.backing), [], []
    c = Course(*(np.zeros(stop - start) for _ in range(3)), begun=np.full(n, -1))
    equity = 1.0
    for o, keep in first or []:
        coins, money = money_of(o, 1.0, r.parts)
        waiting.append(Incoming(start + r.wait, o.row + r.wait + r.hold, coins,
                                np.where(keep, money, 0.0)))

    def drop(which: np.ndarray) -> None:
        for p in parts:
            keep = ~which[p.coins]
            p.coins, p.units, p.price = p.coins[keep], p.units[keep], p.price[keep]

    def lose(hit: np.ndarray, k: int, worth: np.ndarray) -> None:
        """What the positions are still worth becomes zero, no fee."""
        f = ve.per(x.booked, x.bought)
        nothing = ve.closing_price(x.units, x.entry, f, 0.0, r.backing)[0]
        for j in np.flatnonzero(hit):
            u = float(x.units[0, j])
            c.lost.append((k, int(j), float(worth[j])))
            c.trades.append(Trade(k, int(j), u, 0.0, float(nothing[j]), 0.0, "lost"))
            c.realised += u * (nothing[j] - x.entry[0, j])
        drop(hit)
        for w in waiting:                                      # decided before the closing
            w.money = np.where(hit[w.coins], 0.0, w.money)
        x.forget(hit[None])

    for k in range(start, stop):
        i = k - start
        before, now = m.mark[k - 1].astype(float), m.mark[k].astype(float)
        rate = r.fee + np.where(np.isfinite(m.hs[k - 1]), m.hs[k - 1], r.no_spread)
        # 1 ----------------------------------------------------------- coins that are over
        gone = we.held(parts, n).any(axis=0) & (over <= k)
        if gone.any():
            worth, free = x.worth(before)[0], x.free
            for j in np.flatnonzero(gone):
                u, last = float(x.units[0, j]), int(np.flatnonzero(m.traded[:k, j])[-1])
                hs = m.hs[last, j] if np.isfinite(m.hs[last, j]) else r.no_spread
                cost = abs(u) * before[j] * r.end_times * (r.fee + hs) if u else 0.0
                x.free += worth[j] - cost
                c.cost[i] += cost
                c.realised += u * (before[j] - x.entry[0, j]) if u else 0.0
                if u:
                    c.trades.append(Trade(k, int(j), u, 0.0, float(before[j]), cost, "ended"))
            x.forget(gone[None])
            drop(gone)
            if x.free < min(free, 0.0) - 1e-12:
                c.uncovered.append((k, x.free / equity))
        # 2 -------------------------------------------------------------------- the open
        on, price = m.traded[k], np.where(m.traded[k], m.open[k], 0.0).astype(float)
        worth = x.worth(before)[0]
        hit = on & x.used_up(price, price, r.maintenance)[0]
        if hit.any():
            lose(hit, k, worth)
        due, coming = [p for p in parts if p.exit <= k], [w for w in waiting if w.fill == k]
        if due or coming:
            for p in due:
                keep = ~on[p.coins]                            # no trade: it leaves with the next
                p.coins, p.units, p.price = p.coins[keep], p.units[keep], p.price[keep]
            parts = [p for p in parts if len(p.coins)]
            base, extra, new = we.held(parts, n).sum(axis=0)[None], np.zeros((1, n)), []
            for w in coming:
                go = on[w.coins] & (w.money != 0)
                if first and k == start + r.wait:
                    c.left_out += [int(j) for j in w.coins[~on[w.coins] & (w.money != 0)]]
                j = w.coins[go]
                new.append(we.Part(0, j, w.money[go] / price[j], price[j], k, w.exit))
                np.add.at(extra[0], j, new[-1].units)
            s = ve.share_that_fits(x, base, extra, price, rate) if coming else 1.0
            if s < 1:
                c.scaled.append((k, s))
            for p in new:
                p.units = p.units * s
            parts += [p for p in new if len(p.coins) and s > 0]
            waiting = [w for w in waiting if w.fill != k]
            old, entry, free = x.units[0].copy(), x.entry[0].copy(), x.free
            target = we.held(parts, n).sum(axis=0)[None]
            paid = x.go(target, price, rate)
            c.cost[i] += paid.sum()
            for j in np.flatnonzero(target[0] != old):
                a, z = float(old[j]), float(target[0, j])
                out = a if a * z <= 0 else a - z if abs(z) < abs(a) else 0.0
                c.realised += out * (price[j] - entry[j]) if out else 0.0
                c.trades.append(Trade(k, int(j), a, z, float(price[j]), float(paid[j]), "rule"))
                if z and a * z <= 0:
                    c.begun[j] = k
            worth = np.where(target[0] != old, x.worth(price)[0], worth)
            if x.free < min(free, 0.0) - 1e-12:
                c.uncovered.append((k, x.free / equity))
        # 3 --------------------------------------------------------------------- the bar
        hit = on & x.used_up(m.high[k], m.low[k], r.maintenance)[0]
        if hit.any():
            lose(hit, k, worth)
        # 4 ------------------------------------------------------------------- funding
        tax = np.nan_to_num(m.funding[k])
        if tax.any():
            asked = -x.units * np.where(x.units != 0, now, 0.0) * tax
            real = np.maximum(asked, -x.worth(now))
            x.booked = x.booked + real
            c.funding[i] = real.sum()
        # 5 ------------------------------------------------------------------ the close
        equity = c.equity[i] = x.equity(now)
        if equity <= 0:
            raise RuntimeError("the money is gone")
        if k in by_row:
            o = by_row[k]
            if len(o.long) and len(o.short):
                waiting.append(Incoming(k + r.wait, k + r.wait + r.hold,
                                        *money_of(o, equity, r.parts)))
    c.ledger = x
    return c


def survivors(m: we.Market, orders: list[we.Order], r: ve.Rules, until: int
              ) -> list[tuple[we.Order, np.ndarray]]:
    """The orders up to the start, each with which of its coins (long, then short) the rule would
    still hold at the open of row ``until``. Not held: a coin that was not traded at the part's own
    fill, or whose stake would have been used up since (mean entry price of the coin's living parts,
    its highs and lows; funding left aside). Only prices are compared: no gain is worked out."""
    n, live = len(m.names), []
    orders = sorted(orders, key=lambda o: o.row)
    keep = [np.ones(len(o.long) + len(o.short), dtype=bool) for o in orders]
    units, entry = np.zeros(n), np.zeros(n)
    for k in range(orders[0].row + r.wait, until + 1):
        on, price = m.traded[k], np.where(m.traded[k], m.open[k], 0.0).astype(float)
        for high, low in ((price, price), (m.high[k], m.low[k])):
            if high is not price:
                for i, o in enumerate(orders):                 # fills of this hour
                    if o.row + r.wait == k and k < until:
                        coins, money = money_of(o, 1.0, r.parts)
                        keep[i] &= on[coins]
                        live.append((i, coins, np.where(keep[i], money, 0.0) / np.where(
                            on[coins], price[coins], 1.0)))
                new = np.zeros(n)
                for i, coins, u in live:
                    np.add.at(new, coins, np.where(keep[i], u, 0.0))
                entry, units = we.entry_price(units, new, entry, price), new
                if k == until:
                    break
            limit = ve.closing_price(units, entry, 0.0, r.maintenance, r.backing)
            with np.errstate(invalid="ignore"):
                hit = on & (((units < 0) & (high >= limit)) | ((units > 0) & (low <= limit)))
            if hit.any():
                units, entry = np.where(hit, 0.0, units), np.where(hit, 0.0, entry)
                for i, o in enumerate(orders):                 # also parts decided, not yet filled
                    if o.row < k:
                        keep[i] &= ~hit[np.concatenate([o.long, o.short])]
    return list(zip(orders, keep, strict=True))
