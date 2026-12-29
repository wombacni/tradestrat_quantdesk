"""Second person's engine for steps 6 to 12 of ml_coin_week_rank_v2 (and fill, holding, netting of
the first plan).

Written from the plan text alone. Rows: row t is the hourly bar that ENDS at times[t]. A part
decided on row r fills at the open of row r + 2 and leaves at the open of row r + 2 + 168.

A position (one per coin, or one per part and coin in the dearer way) is units q (signed), mean
entry price p and booked funding f. Stake = |q| p; worth at price x = |q| p + q (x - p) + f."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

HOLD, FILL, SLOTS = 168, 2, 64


@dataclass
class Data:
    """rows x coins. ``mark``: last traded close. ``traded``: the bar has a trade."""

    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    mark: np.ndarray
    traded: np.ndarray
    hs: np.ndarray
    funding: np.ndarray


@dataclass
class Rules:
    maintenance: float = 0.05
    cap: float | None = None
    netted: bool = True
    fee: float = 0.0005
    missing: float = 0.0020
    parts_a_side: int = 84
    end_times: int = 3
    halvings: int = 40


def book(q, p, f, d, price):
    """One net change ``d`` of the positions at ``price`` (arrays over coins, d != 0). Returns the
    new (q, p, f) and what it gives back to free money (negative: takes), before costs."""
    new = q + d
    new = np.where(np.abs(new) * price < 1e-12, 0.0, new)
    worth = np.abs(q) * p + q * (price - p) + f
    cash = np.zeros(len(q))
    np_, nf = p.copy(), f.copy()
    opened = (q == 0) & (new != 0)
    flip = (q != 0) & (new != 0) & (np.sign(q) != np.sign(new))
    shut = (q != 0) & (new == 0)
    same = (q != 0) & (new != 0) & (np.sign(q) == np.sign(new))
    more = same & (np.abs(new) > np.abs(q))
    less = same & ~more
    k = opened
    cash[k] = -np.abs(new[k]) * price[k]
    np_[k], nf[k] = price[k], 0.0
    k = flip
    cash[k] = worth[k] - np.abs(new[k]) * price[k]
    np_[k], nf[k] = price[k], 0.0
    k = shut
    cash[k] = worth[k]
    np_[k], nf[k] = 0.0, 0.0
    k = more
    added = np.abs(new[k]) - np.abs(q[k])
    np_[k] = (np.abs(q[k]) * p[k] + added * price[k]) / np.abs(new[k])
    cash[k] = -added * price[k]
    k = less
    share = (np.abs(q[k]) - np.abs(new[k])) / np.abs(q[k])
    cash[k] = share * worth[k]
    nf[k] = f[k] * (1 - share)
    return new, np_, nf, cash


def halve(ok, steps: int) -> float:
    """The share of the new part: 1 if it fits, else what halving between 0 and 1 finds, else 0."""
    if ok(1.0):
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(steps):
        mid = 0.5 * (lo + hi)
        if ok(mid):
            lo = mid
        else:
            hi = mid
    return lo


class Book:
    def __init__(self, data: Data, orders: dict, rules: Rules):
        """``orders``: decision row -> (coins bought, coins sold)."""
        self.d, self.orders, self.r = data, orders, rules
        rows, coins = data.open.shape
        self.coins = coins
        self.units = np.zeros((SLOTS, coins))  # what each living part holds
        self.exit = np.full(SLOTS, -1)  # row at which it is due; -1: free slot
        shape = coins if rules.netted else (SLOTS, coins)
        self.q, self.p, self.f = np.zeros(shape), np.zeros(shape), np.zeros(shape)
        self.free = 1.0
        t = data.traded
        self.last = np.where(t.any(axis=0), rows - 1 - np.argmax(t[::-1], axis=0), -10)
        self.pending = None  # (fill row, top, low, money at h, row h)
        self.opened = 0
        self.lost: list = []
        self.scaled: list = []  # (row, share)
        self.intended: list = []  # money of the new parts, per fill
        self.below: list = []  # (row, amount, amount over equity)
        self.funding_capped = 0
        self.gap_beyond = 0  # closed at an open with a worth below zero
        self.largest_error = 0.0
        self.cash = np.zeros(coins)  # bookkeeping only: paid back less paid in, by coin
        self.side = {"long": 0.0, "short": 0.0}  # bookkeeping only: price, funding and lost stakes

    # ------------------------------------------------------------------ helpers
    def worth(self, price):
        return np.abs(self.q) * self.p + self.q * (price - self.p) + self.f

    def equity(self, t) -> float:
        held = self.q != 0
        if not held.any():
            return self.free
        return self.free + float(
            np.where(held, self.worth(np.nan_to_num(self.d.mark[t])), 0.0).sum()
        )

    def by_side(self, amount, q):
        """Bookkeeping: ``amount`` (same shape as ``q``) goes to the side of the position."""
        self.side["long"] += float(np.where(q > 0, amount, 0.0).sum())
        self.side["short"] += float(np.where(q < 0, amount, 0.0).sum())

    def by_coin(self):
        """Gain of every coin since the start: what it paid back less what it took, plus what it is
        worth."""
        mark = self.now if self.r.netted else np.broadcast_to(self.now, self.q.shape)
        worth = np.where(self.q != 0, self.worth(mark), 0.0)
        return self.cash + (worth if self.r.netted else worth.sum(axis=0))

    def rate(self, row, coins):
        h = self.d.hs[row, coins].astype(float) if row >= 0 else np.full(len(coins), np.nan)
        return self.r.fee + np.where(np.isfinite(h), h, self.r.missing)

    def under(self, price, cols):
        """Held positions of ``cols`` (mask over coins) at or below the maintenance margin at
        ``price``."""
        held = (self.q != 0) & cols
        with np.errstate(invalid="ignore"):
            return held & (self.worth(price) <= self.r.maintenance * np.abs(self.q) * price)

    def forced(self, hit, t, where, price, before, run):
        """Positions ``hit`` are gone; no fee. ``price``: what the running equity holds them at.
        ``before``: their worth at the last mark before this hour, NaN for a position opened in this
        hour."""
        if not hit.any():
            return
        now = self.worth(price)
        for at in zip(*np.nonzero(hit), strict=True):
            stake = float(np.abs(self.q[at]) * self.p[at])
            money = float(before[at]) if np.isfinite(before[at]) else stake
            self.lost.append(
                (
                    int(at[-1]),
                    t,
                    "long" if self.q[at] > 0 else "short",
                    money,
                    float(now[at]),
                    stake,
                    where,
                )
            )
        run["equity"] -= float(np.where(hit, now, 0.0).sum())
        self.by_side(-np.where(hit, now, 0.0), self.q)
        self.q[hit], self.p[hit], self.f[hit] = 0.0, 0.0, 0.0
        if self.r.netted:
            cols = np.flatnonzero(hit)
            self.units[:, cols] = 0.0
            if self.pending is not None:
                self.pending[1][np.isin(self.pending[1], cols)] = -1
                self.pending[2][np.isin(self.pending[2], cols)] = -1
        else:
            self.units[hit] = 0.0

    # ------------------------------------------------------------------ one hour
    def step(self, t: int, run: dict) -> None:
        d, r = self.d, self.r
        traded = d.traded[t]
        op = np.nan_to_num(d.open[t].astype(float))
        prev = np.nan_to_num(d.mark[t - 1].astype(float)) if t else np.zeros(self.coins)
        mark = np.nan_to_num(d.mark[t].astype(float))
        self.now = mark
        fill_row = False
        before = np.where(
            self.q != 0, self.worth(prev), np.nan
        )  # at the last mark before this hour
        # coins that never trade again: closed at their last close, three times fee and half-spread
        ended = self.last == t - 1
        if ended.any():
            held = (self.q != 0) & ended
            if held.any():
                cols = np.flatnonzero(ended)
                rate = np.zeros(self.coins)
                rate[cols] = r.end_times * self.rate(t - 1, cols)
                back = float(np.where(held, self.worth(prev), 0.0).sum())
                cost = float(np.where(held, np.abs(self.q) * prev * rate, 0.0).sum())
                self.free += back - cost
                value = np.where(held, self.worth(prev), 0.0) - np.where(
                    held, np.abs(self.q) * prev * rate, 0.0
                )
                self.cash += value if self.r.netted else value.sum(axis=0)
                run["cost"] += cost
                run["traded"] += float(np.where(held, np.abs(self.q) * prev, 0.0).sum())
                run["equity"] -= cost
                self.q[held], self.p[held], self.f[held] = 0.0, 0.0, 0.0
                fill_row = True
            self.units[:, ended] = 0.0
        # move of the held positions from the last mark to the open
        run["equity"] += float(np.where((self.q != 0) & traded, self.q * (op - prev), 0.0).sum())
        self.by_side(np.where((self.q != 0) & traded, self.q * (op - prev), 0.0), self.q)
        # limit at the open, before anything is paid back
        hit = self.under(op, traded)
        if hit.any():
            self.gap_beyond += int((hit & (self.worth(op) < 0)).sum())
            self.forced(hit, t, "open", op, before, run)
        # fills: parts due and the new part, one net change a coin
        due = np.flatnonzero((self.exit >= 0) & (self.exit <= t))
        leave = np.zeros((len(due), self.coins))
        if len(due):
            leave = np.where(traded[None, :], self.units[due], 0.0)
        new = None
        if self.pending is not None and self.pending[0] == t:
            new = self.new_part(t, op, traded)
        if leave.any() or new is not None:
            fill_row = True
            self.fill(t, op, due, leave, new, run)
        for s in due:
            if not self.units[s].any():
                self.exit[s] = -1
        if fill_row:
            e = run["equity"]
            if self.free < -1e-12:
                self.below.append((t, -self.free, -self.free / e))
        if self.pending is not None and self.pending[0] <= t:
            self.pending = None
        # limit with the hour's high (shorts) and low (longs)
        extreme = np.where(
            self.q > 0,
            np.nan_to_num(d.low[t].astype(float)),
            np.nan_to_num(d.high[t].astype(float)),
        )
        hit = self.under(extreme, traded)
        if hit.any():
            self.forced(hit, t, "range", op, before, run)
        # from the open to the close
        run["equity"] += float(np.where((self.q != 0) & traded, self.q * (mark - op), 0.0).sum())
        self.by_side(np.where((self.q != 0) & traded, self.q * (mark - op), 0.0), self.q)
        # funding
        fr = d.funding[t].astype(float)
        if fr.any():
            held = (self.q != 0) & (fr != 0)
            if held.any():
                charge = np.where(held, self.q * mark * fr, 0.0)
                worth = self.worth(mark)
                over = held & (charge > worth)
                self.funding_capped += int(over.sum())
                charge = np.where(over, np.maximum(worth, 0.0), charge)
                self.f = self.f - charge
                run["funding"] += float(charge.sum())
                run["equity"] -= float(charge.sum())
                self.by_side(-charge, self.q)

    def new_part(self, t, op, traded):
        """(coins, units) of the pending part as it could be entered now; None if nothing can be."""
        _, top, low, money, h = self.pending
        r = self.r
        n_top, n_low = len(top), len(low)
        want_top = np.full(n_top, money / r.parts_a_side / n_top)
        want_low = np.full(n_low, money / r.parts_a_side / n_low)
        ok_top = (top >= 0) & traded[np.maximum(top, 0)]
        ok_low = (low >= 0) & traded[np.maximum(low, 0)]
        if r.cap is not None:  # net short at the closes of h, without the part that leaves now
            at_h = np.nan_to_num(self.d.mark[h].astype(float))
            alive = (self.exit >= 0) & (self.exit != t)
            base = self.units[alive].sum(axis=0) * at_h
            j = low[ok_low]
            room = np.maximum(r.cap * money + base[j], 0.0)
            sold = np.minimum(want_low[ok_low], room)
            cut = float((want_low[ok_low] - sold).sum())
            want_low[ok_low] = sold
            want_top = np.maximum(want_top - cut / n_top, 0.0)
        cols = np.r_[top[ok_top], low[ok_low]]
        units = np.r_[want_top[ok_top] / op[top[ok_top]], -want_low[ok_low] / op[low[ok_low]]]
        self.intended.append((t, float(want_top[ok_top].sum() + want_low[ok_low].sum())))
        return (cols, units) if len(cols) else None

    def fill(self, t, op, due, leave, new, run):
        r = self.r
        entry = np.zeros(self.coins)
        if new is not None:
            entry[new[0]] = new[1]
        if r.netted:
            left = leave.sum(axis=0)
            cols = np.flatnonzero((left != 0) | (entry != 0))
            price, rate = op[cols], self.rate(t - 1, cols)
            q, p, f = self.q[cols], self.p[cols], self.f[cols]
            # what the parts hold after the change is the position (no rounding drift)
            total = self.units[:, cols].sum(axis=0) - left[cols]

            def after(s):
                delta = total + s * entry[cols] - q
                nq, np_, nf, cash = book(q, p, f, delta, price)
                traded = np.abs(nq - q) * price
                return nq, np_, nf, cash, traded, traded * rate

            def fits(s):
                _, _, _, cash, _, cost = after(s)
                return self.free + cash.sum() - cost.sum() >= 0.0

            share = halve(fits, r.halvings) if new is not None else 0.0
            nq, np_, nf, cash, traded, cost = after(share)
            self.opened += int((((q == 0) & (nq != 0)) | ((q * nq) < 0)).sum())
            self.free += float(cash.sum() - cost.sum())
            self.cash[cols] += cash - cost
            self.q[cols], self.p[cols], self.f[cols] = nq, np_, nf
        else:
            back = cost_out = gone = 0.0
            for k, s in enumerate(due):
                cols = np.flatnonzero(leave[k])
                if not len(cols):
                    continue
                q = self.q[s, cols]
                held = q != 0
                v = np.abs(q) * self.p[s, cols] + q * (op[cols] - self.p[s, cols]) + self.f[s, cols]
                c = np.abs(q) * op[cols] * self.rate(t - 1, cols)
                back += float(v[held].sum())
                self.cash[cols] += np.where(held, v - c, 0.0)
                cost_out += float(c[held].sum())
                gone += float((np.abs(q) * op[cols])[held].sum())
                self.q[s, cols], self.p[s, cols], self.f[s, cols] = 0.0, 0.0, 0.0
            need = paid = stake = 0.0
            if new is not None:
                cols, units = new
                stake = float((np.abs(units) * op[cols]).sum())
                paid = float((np.abs(units) * op[cols] * self.rate(t - 1, cols)).sum())
                need = stake + paid
            share = (
                halve(lambda s: self.free + back - cost_out - s * need >= 0.0, r.halvings)
                if new is not None
                else 0.0
            )
            self.free += back - cost_out - share * need
            if new is not None:
                cols, units = new
                self.cash[cols] -= share * np.abs(units) * op[cols] * (1 + self.rate(t - 1, cols))
            traded, cost = np.array([gone + share * stake]), np.array([cost_out + share * paid])
        run["cost"] += float(cost.sum())
        run["traded"] += float(traded.sum())
        run["equity"] -= float(cost.sum())
        # the parts
        for k, s in enumerate(due):
            self.units[s] -= leave[k]
        if new is not None:
            if share < 1.0:
                self.scaled.append((t, share))
            if share > 0.0:
                slot = int(np.flatnonzero(self.exit < 0)[0])
                self.exit[slot] = t + HOLD
                self.units[slot] = share * entry
                if not r.netted:
                    cols = new[0]
                    self.q[slot, cols] = share * entry[cols]
                    self.p[slot, cols] = op[cols]
                    self.f[slot, cols] = 0.0
                    self.opened += len(cols)

    # ------------------------------------------------------------------ the run
    def run(self, start: int, midnight: np.ndarray, say=None):
        """From decision row ``start`` to the last row. Returns one record a day (ending at a
        midnight row) and, every hour, stakes over equity."""
        rows = len(self.d.open)
        days, hours = [], []
        self.coin_days, self.side_days = [], []
        self.now = np.nan_to_num(self.d.mark[start].astype(float))
        run = {"equity": 1.0, "cost": 0.0, "funding": 0.0, "traded": 0.0}
        last_equity = 1.0
        for t in range(start, rows):
            if t > start:
                self.step(t, run)
            e = self.equity(t)
            self.largest_error = max(self.largest_error, abs(e - run["equity"]))
            stake = float((np.abs(self.q) * self.p).sum())
            hours.append((t, e, stake, self.free))
            if midnight[t] and t > start:
                days.append((t, last_equity, e, run["cost"], run["funding"], run["traded"]))
                self.coin_days.append(self.by_coin())
                self.side_days.append((self.side["long"], self.side["short"]))
                run.update(cost=0.0, funding=0.0, traded=0.0)
                last_equity = e
            if t in self.orders:
                top, low = self.orders[t]
                self.pending = (
                    (t + FILL, top.copy(), low.copy(), e, t) if len(top) and len(low) else None
                )
            if say is not None and t % 5000 == 0:
                say(t)
        return np.array(days), np.array(hours)
