"""The book with fixed, fully paid stakes (plan of version 2, section 2, steps 6 to 12).

The hour goes as in the parent (``week_rank/wr_engine.py``); what stands behind a position is new:

    free money                        a new part never takes it below zero
    a position   units, mean entry    its stake is units x entry price, all of it paid in
                 booked funding       above zero: received
                                      (with leverage: ``backing`` 0.5 of that)
    equity = free money + for each position: stake + units x (price - entry) + booked funding

One hour, row k:

    1  a coin that will never trade again is closed at its last close
    2  the open: a stake that is already used up there is lost before anything is paid back; then
       the parts that are due and the new part are booked as one net change a coin, with as much of
       the new part as the free money reaches
    3  the bar: gain to the close; stakes that the hour's high (short) or low (long) uses up are
       lost
    4  funding, booked to the stakes that are left
    5  equity at the close; at a decision hour the next part is sized

``netting`` True: one position a coin over all parts. False, "the dearer way": each has its own.
Positions stand in tables slots x coins: one slot with netting, else one for each living part.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1] / "week_rank"))
import wr_engine as we  # noqa: E402

HOUR = pd.Timedelta(hours=1)
COUNTS = ("orders", "empty", "no trade at the fill", "closed late", "ended", "forced",
          "forced at an open", "dropped before the fill", "funding beyond the stake")


@dataclass(frozen=True)
class Rules(we.Rules):
    """``parts``: the part of the equity a side (84). ``backing``: the stake as a share of the value
    at entry. ``maintenance`` None: no stake is ever closed. ``limited`` False: free money may go
    below zero (the parent's way, shared margin)."""

    parts: int = 84
    backing: float = 1.0
    maintenance: float | None = 0.05
    limited: bool = True
    netting: bool = True


@dataclass
class Book(we.Book):
    """``margins``: stakes over equity. ``forced``: (row, coin, worth at the last mark before, would
    the price of the coin's last new part have closed it too, units). ``uncovered``: (day, free
    money over equity, why) for each booking that took it below zero, or further below: "other side
    laid bare" by a leaving part, or "costs" above what a position was still worth."""

    opened: int = 0                     # positions begun: from nothing, or from the other side
    uncovered: list = field(default_factory=list)
    shares: list = field(default_factory=list)      # share of the new part, where below 1
    least_free: float = np.inf          # over the equity
    gap: float = 0.0                    # largest gap between the ledger and the running equity
    largest_loss: float = 0.0           # of a living position over its stake
    cover: float = np.inf               # least equity over the value of all positions, every short
    cover_at: pd.Timestamp | None = None            # at the hour's high and every long at its low


def per(x: np.ndarray, by: np.ndarray) -> np.ndarray:
    """x / by, 0 where there is nothing to divide by."""
    return np.where(by != 0, x / np.where(by != 0, by, 1.0), 0.0)


class Ledger:
    """Free money and the positions, slots x coins."""

    def __init__(self, slots: int, coins: int, backing: float = 1.0):
        self.free, self.backing = 1.0, backing
        self.units, self.entry, self.booked = (np.zeros((slots, coins)) for _ in range(3))

    @property
    def bought(self) -> np.ndarray:
        """Value at entry."""
        return np.abs(self.units) * self.entry

    @property
    def stake(self) -> np.ndarray:
        return self.backing * self.bought

    def worth(self, price: np.ndarray) -> np.ndarray:
        """What each position pays back at ``price``."""
        on = self.units != 0
        gain = np.where(on, self.units * (np.where(on, price, 0.0) - self.entry), 0.0)
        return self.stake + gain + self.booked

    def equity(self, price: np.ndarray) -> float:
        return self.free + self.worth(price).sum()

    def moves(self, target: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(units that go out, units that come in) on the way to ``target``."""
        a, z = np.abs(self.units), np.abs(target)
        same = self.units * target > 0
        return np.where(same, np.maximum(a - z, 0), a), np.where(same, np.maximum(z - a, 0), z)

    def left(self, target: np.ndarray, price: np.ndarray, rate: np.ndarray) -> float:
        """Free money after going to ``target``: what goes out pays back its share of stake, gain
        and funding; what comes in is paid in full; both pay their costs."""
        out, new = self.moves(target)
        back = (per(out, np.abs(self.units)) * self.worth(price)).sum()
        cost = ((out + new) * price * rate).sum()
        return self.free + back - self.backing * (new * price).sum() - cost

    def go(self, target: np.ndarray, price: np.ndarray, rate: np.ndarray) -> np.ndarray:
        """Trades to ``target``; gives what is paid for it, by coin."""
        out, new = self.moves(target)
        self.free = self.left(target, price, rate)
        self.entry = we.entry_price(self.units, target, self.entry, price)
        self.booked = np.where(target != 0, self.booked * (1 - per(out, np.abs(self.units))), 0.0)
        self.units = target
        return ((out + new) * price * rate).sum(axis=0)

    def forget(self, which) -> None:
        for t in (self.units, self.entry, self.booked):
            t[which] = 0.0

    def used_up(self, high: np.ndarray, low: np.ndarray, maintenance: float) -> np.ndarray:
        f = per(self.booked, self.bought)
        limit = closing_price(self.units, self.entry, f, maintenance, self.backing)
        return ((self.units < 0) & (high >= limit)) | ((self.units > 0) & (low <= limit))


def closing_price(units: np.ndarray, entry: np.ndarray, f: np.ndarray, m: float, b: float
                  ) -> np.ndarray:
    """The price at which stake, gain and funding are down to ``m`` of the position's value:
    (1 + b + f) / (1 + m) times the entry for a short, (1 - b - f) / (1 - m) for a long. ``f``:
    booked funding over the value at entry, ``b``: the backing. ``m`` 0: nothing is left."""
    return np.where(units < 0, entry * (1 + b + f) / (1 + m), entry * (1 - b - f) / (1 - m))


def share_that_fits(x: Ledger, base: np.ndarray, new: np.ndarray, price: np.ndarray,
                    rate: np.ndarray) -> float:
    """The share of the new part that comes in: all of it if the free money stays at zero or above,
    else what halving between 0 and 1 finds in 40 steps, else none."""
    def fits(s):
        return x.left(base + s * new, price, rate) >= 0
    if fits(1.0):
        return 1.0
    low, high = 0.0, 1.0
    for _ in range(40):
        mid = (low + high) / 2
        low, high = (mid, high) if fits(mid) else (low, mid)
    return low if low > 1e-9 else 0.0                         # not a share of a rounding error


def run(m: we.Market, orders: list[we.Order], r: Rules) -> Book:
    """The book from the first decision to the last bar."""
    n, stop, start = len(m.names), len(m.times), orders[0].row
    by_row = {o.row: (i, o) for i, o in enumerate(orders)}
    if len(by_row) != len(orders):
        raise ValueError("two decisions on one row")
    day0 = (m.times[start] - HOUR).normalize()
    day_of = ((m.times - HOUR).normalize() - day0).days.to_numpy()
    size = day_of[-1] + 1
    b = Book(m.names, day0 + pd.to_timedelta(np.arange(size), "D"), np.ones(size + 1),
             np.zeros((size, 2, n)), np.zeros((size, 2, n)), np.zeros((size, n)), np.zeros(size),
             np.zeros(size), np.zeros(size), np.zeros((size, 2)), dict.fromkeys(COUNTS, 0))
    slots = 1 if r.netting else (r.hold + r.wait) // 4 + 8
    x, last, slot = Ledger(slots, n, r.backing), m.last, {}
    parts, waiting, deals = [], [], []
    q, equity, fresh = np.zeros((2, n)), 1.0, np.zeros(n)     # fresh: price of the last new part

    def leave(p, go, k, price, why):
        """The marked coins of a part end at ``price`` in row k."""
        if go.any():
            c = p.coins[go]
            deals.append((np.full(len(c), p.number), c, p.units[go], np.full(len(c), p.entry),
                          p.price[go], np.full(len(c), k), price[c], np.full(len(c), why)))
            p.coins, p.units, p.price = p.coins[~go], p.units[~go], p.price[~go]

    def wanted():
        """The positions that the living parts ask for."""
        if r.netting:
            return we.held(parts, n).sum(axis=0)[None]
        out = np.zeros((slots, n))
        for p in parts:
            out[slot[p.number], p.coins] = p.units
        return out

    def short_of_money(d, value, free, why):
        """The two exceptions of step 8, counted and printed. ``free``: before the booking."""
        if x.free < min(free, 0.0) - 1e-12:
            b.uncovered.append((b.days[d], x.free / value, why))

    def lose(hit, k, high, low, marked, worth):
        """What the positions ``hit`` are still worth becomes zero, no fee. ``marked``: the price
        their gain was reckoned to so far. ``worth``: at the last mark. Gives the rest of the loss,
        by side and coin."""
        rest, f = np.zeros((2, n)), per(x.booked, x.bought)
        nothing = closing_price(x.units, x.entry, f, 0.0, r.backing)
        renewed = closing_price(x.units, np.broadcast_to(fresh, f.shape), f, r.maintenance,
                                r.backing)
        also = np.where(x.units < 0, high >= renewed, low <= renewed)
        for j, c in zip(*np.nonzero(hit), strict=True):
            b.forced.append((k, int(c), float(worth[j, c]), bool(also[j, c]),
                             float(x.units[j, c])))
        for p in parts:
            j = slot[p.number]
            go = hit[j, p.coins]
            c, u = p.coins[go], p.units[go]
            np.add.at(rest, ((u < 0).astype(int), c), u * (nothing[j, c] - marked[c]))
            leave(p, go, k, nothing[j], "lost")
        if r.netting:                                         # decided before the closing
            for w in waiting:
                off = hit[0, w.coins] & (w.money != 0)
                b.counts["dropped before the fill"] += int(off.sum())
                w.money = np.where(off, 0.0, w.money)
        b.counts["forced"] += int(hit.sum())
        x.forget(hit)
        return rest

    for k in range(start, stop):
        d = day_of[k]
        before, now = m.mark[k - 1].astype(float), m.mark[k].astype(float)
        rate = r.fee + r.spread_times * np.where(np.isfinite(m.hs[k - 1]), m.hs[k - 1], r.no_spread)
        paid, gain = 0.0, np.zeros((2, n))
        # 1 ----------------------------------------------------------- coins that are over
        over = np.flatnonzero(q.any(axis=0) & (last < k))
        if len(over):
            for p in parts:
                leave(p, np.isin(p.coins, over), k, before, "ended")
            free = x.free
            value, hs = np.abs(x.units[:, over]).sum(axis=0) * before[over], m.hs[last[over], over]
            x.free += x.worth(before)[:, over].sum()
            x.forget((slice(None), over))
            cost = value * r.end_times * (r.fee + r.spread_times * np.where(np.isfinite(hs), hs,
                                                                            r.no_spread))
            x.free -= cost.sum()
            short_of_money(d, equity, free, "costs")
            b.cost[d, over] += cost
            b.traded[d] += value.sum()
            paid += cost.sum()
            b.counts["ended"] += len(over)
            q[:, over] = 0.0
        # 2 -------------------------------------------------------------------- the open
        on, price = m.traded[k], np.where(m.traded[k], m.open[k], 0.0).astype(float)
        worth = x.worth(before)                               # at the last mark
        if r.maintenance is not None:
            hit = on & x.used_up(price, price, r.maintenance)
            if hit.any():
                gain += lose(hit, k, price, price, before, worth)
                b.counts["forced at an open"] += int(hit.sum())
                q = we.held(parts, n)
        due, coming = [p for p in parts if p.exit <= k], [w for w in waiting if w.fill == k]
        new = q
        if due or coming:
            for p in due:
                go = on[p.coins]
                b.counts["closed late"] += int((~go).sum()) if p.exit == k else 0
                leave(p, go, k, price, "due" if p.exit == k else "late")
            parts = [p for p in parts if len(p.coins)]
            for w in coming:
                go = on[w.coins] & (w.money != 0)
                b.counts["no trade at the fill"] += int((~on[w.coins]).sum())
                c = w.coins[go]
                units, base, extra = w.money[go] / price[c], wanted(), np.zeros((slots, n))
                slot[w.number] = 0 if r.netting else min(     # never one that is just being left
                    set(np.flatnonzero(~x.units.any(axis=1))) - {slot[p.number] for p in parts})
                extra[slot[w.number], c] = units
                s = share_that_fits(x, base, extra, price, rate) if r.limited else 1.0
                if s < 1:
                    b.scaled.append(b.days[d])
                    b.shares.append(s)
                if len(c) and s > 0:
                    parts.append(we.Part(w.number, c, units * s, price[c], k, k + r.hold))
                    fresh[c] = price[c]
            waiting = [w for w in waiting if w.fill != k]
            target = wanted()
            out, more = x.moves(target)
            b.opened += int(((more > 0) & (x.units * target <= 0)).sum())
            b.traded[d] += ((out + more) * price).sum()
            changed, free = (out + more) > 0, x.free
            cost = x.go(target, price, rate)
            worth = np.where(changed, x.worth(price), worth)
            if r.limited:
                short_of_money(d, equity, free, "other side laid bare" if more.any() else "costs")
            b.cost[d] += cost
            paid += cost.sum()
            new = we.held(parts, n)
        # 3 --------------------------------------------------------------------- the bar
        some = q.any(axis=0) | new.any(axis=0)
        gain[:, some] += q[:, some] * (now - before)[some]
        if new is not q:
            gain[:, on] += (new - q)[:, on] * (now - price)[on]
        q = new
        ends = np.where(on, np.where(q.sum(axis=0) < 0, m.high[k], m.low[k]), now)
        value = (np.abs(x.units) * np.where(x.units != 0, ends, 0.0)).sum()
        if value > 0 and x.equity(ends) / value < b.cover:
            b.cover, b.cover_at = float(x.equity(ends) / value), m.times[k]
        if r.maintenance is not None:
            hit = on & x.used_up(m.high[k], m.low[k], r.maintenance)
            if hit.any():
                gain += lose(hit, k, m.high[k], m.low[k], now, worth)
                q = we.held(parts, n)
        # 4 ------------------------------------------------------------------- funding
        flow, tax = np.zeros((2, n)), np.nan_to_num(m.funding[k])
        if tax.any():
            asked = -x.units * np.where(x.units != 0, now, 0.0) * tax
            real = asked if r.maintenance is None else np.maximum(asked, -x.worth(now))
            b.counts["funding beyond the stake"] += int((real > asked).sum())
            x.booked = x.booked + real
            if r.netting:                                     # both sides pay on their own units
                flow = -q * np.where(q.any(axis=0), now, 0.0) * tax
                flow += per(flow, flow.sum(axis=0)[None]) * (real - asked)
            else:
                flow = np.stack([np.where(x.units > 0, real, 0.0).sum(axis=0),
                                 np.where(x.units < 0, real, 0.0).sum(axis=0)])
        b.price[d] += gain
        b.funding[d] += flow
        # 5 ------------------------------------------------------------------ the close
        equity += gain.sum() + flow.sum() - paid
        if equity <= 0:
            raise RuntimeError(f"the equity is gone on {m.times[k]}")
        b.equity[d + 1:] = equity
        b.gap = max(b.gap, abs(x.equity(now) - equity))
        b.least_free = min(b.least_free, x.free / equity)
        stakes, held = x.stake, x.units != 0
        if held.any():
            b.largest_loss = max(b.largest_loss, 1 - (x.worth(now)[held] / stakes[held]).min())
        b.gross[d] += (np.abs(x.units) * np.where(held, now, 0.0)).sum() / equity / 24
        net = q.sum(axis=0)
        b.short[d] = max(b.short[d], -np.where(net != 0, net * now, 0.0).min() / equity)
        share = stakes.sum() / equity
        b.margins[d] = b.margins[d, 0] + share / 24, max(b.margins[d, 1], share)
        if k in by_row:
            i, o = by_row[k]
            b.counts["orders"] += 1
            b.money[i] = equity / r.parts
            if len(o.long) and len(o.short):
                stay = we.held([p for p in parts if p.exit > k + r.wait], n).sum(axis=0)
                waiting.append(we.sized(o, i, equity, stay, np.nan_to_num(now), r))
            else:
                b.counts["empty"] += 1
    for p in parts:
        leave(p, np.ones(len(p.coins), bool), stop, m.mark[-1].astype(float), "open")
    columns = ("part", "coin", "units", "entry", "entry_price", "exit", "exit_price", "why")
    b.deals = pd.DataFrame({c: np.concatenate([y[i] for y in deals]) if deals else []
                            for i, c in enumerate(columns)})
    return b
