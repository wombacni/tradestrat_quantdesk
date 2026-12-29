"""The follower's account of plan `ma_gmx_follow`: 25,000 dollars, one net position a coin."""

from __future__ import annotations

import heapq
from dataclasses import dataclass

import numpy as np
import pandas as pd
from follow import FEE, usual
from load import Market
from rules import DAY, USUAL, A

CAPITAL, STAKE = float(A["usd"]), float(A["stake_usd"])


@dataclass
class Book:
    """days x coins in dollars, or days. `net` after fee, half-spread and funding."""

    gain: np.ndarray  # price and funding, by coin
    cost: np.ndarray  # fee and half-spread, by coin
    weight: np.ndarray  # mean marked net position of the day, by coin
    at_open: np.ndarray  # marked net position at 00:00, by coin
    gross: np.ndarray  # mean money at work
    orders: np.ndarray
    traded: np.ndarray
    left_out: np.ndarray  # positions without room in the account, by day
    followed: pd.DataFrame  # the positions taken, with stake in dollars
    closed_out: int = -1  # bar at which a loan ended the account

    def net(self, times: float = 1.0) -> np.ndarray:
        """Share of the 25,000 dollars, a day."""
        return (self.gain - times * self.cost).sum(axis=1) / CAPITAL

    def usual(self, mk: Market) -> np.ndarray:
        """What the book's own usual weights earned: change and funding, no costs."""
        return (usual(self.weight.T).T / CAPITAL * mk.move).sum(axis=1)

    def lead(self, mk: Market, times: float = 1.0) -> np.ndarray:
        return self.net(times) - self.usual(mk)


def candidates(s: pd.DataFrame, chosen: dict[int, np.ndarray]) -> pd.DataFrame:
    """Positions opened by a chosen account inside the month it is chosen for, by its block (36),
    in the order in which they come: bar, block, rank by score, market (6)."""
    rank = {(m, a): r for m, who in chosen.items() for r, a in enumerate(who.tolist())}
    place = np.array(
        [rank.get(k, -1) for k in zip(s.month.tolist(), s.account.tolist(), strict=True)], int
    )
    t = s.assign(rank=place)[place >= 0]
    return t.sort_values(["entry", "block", "rank", "market", "side"], ignore_index=True)


def admitted(t: pd.DataFrame, stake: float, room: float) -> tuple[pd.DataFrame, np.ndarray]:
    """Positions that fit: stakes in use, counted at entry, never above `room` (8)."""
    usd = t.share.to_numpy() * stake
    held, used, ok = [], 0.0, np.ones(len(t), bool)
    rows = zip(t.entry.tolist(), (t.exit + t.open).tolist(), usd.tolist(), strict=True)
    for n, (a, b, w) in enumerate(rows):
        while held and held[0][0] <= a:
            used -= heapq.heappop(held)[1]
        if used + w > room + 1e-6:
            ok[n] = False
            continue
        heapq.heappush(held, (b, w))
        used += w
    return t.assign(usd=usd)[ok].reset_index(drop=True), t.entry.to_numpy()[~ok]


def run(
    t: pd.DataFrame,
    mk: Market,
    *,
    stake: float = STAKE,
    room: float = CAPITAL,
    close_at_end: bool = False,
    floor: float | None = None,
    floor_from: int = 0,
) -> Book:
    """The book over all days of the data.

    Coins of a position are fixed at entry. At every bar at which a target changes the difference
    between target and holding is valued at that close; below 100 dollars it waits, except when
    the target is zero (18, 19). `floor`: with a loan everything is closed, for good, at the first
    close at which the account is worth no more than this share of the positions held (50). The
    account is worth 25,000 dollars at the start of day `floor_from`.
    """
    days, coins, last = mk.cal.days, len(mk.names), mk.cal.last_bar
    t, out = admitted(t, stake, room)
    units = (t.side * t.usd / t.price).to_numpy()
    ends = ~t.open.to_numpy() | close_at_end
    a, b, c = t.entry.to_numpy(), t.exit.to_numpy(), t.coin.to_numpy()
    bar, coin = np.r_[a, b[ends]], np.r_[c, c[ends]]
    move = np.r_[units, -units[ends]]
    more = np.r_[np.ones(len(a), int), -np.ones(int(ends.sum()), int)]
    order = np.argsort(bar, kind="stable")
    bar, coin, move, more = bar[order], coin[order], move[order], more[order]
    at, first = np.unique(bar, return_index=True)
    first = np.r_[first, len(bar)]

    book = Book(
        *(np.zeros((days, coins)) for _ in range(4)),
        *(np.zeros(days) for _ in range(3)),
        np.bincount((np.maximum(out, 1) - 1) // DAY, minlength=days),
        t,
    )
    rate = FEE + mk.rate
    target, held, count = np.zeros(coins), np.zeros(coins), np.zeros(coins, int)
    states = np.zeros((len(at) + 1, coins))
    paid = np.zeros((len(at), coins))
    least = float(A["least_order_usd"])
    for n, k in enumerate(at.tolist()):
        now = slice(first[n], first[n + 1])
        np.add.at(target, coin[now], move[now])
        np.add.at(count, coin[now], more[now])
        target[count == 0] = 0.0
        price = np.nan_to_num(mk.close[k])
        gap = target - held
        usd = np.abs(gap) * price
        flat = np.abs(target) * price < 1e-6
        go = (usd >= least) | (flat & (usd > 1e-6))
        held = np.where(go, target, held)
        held[flat & (usd <= 1e-6)] = 0.0
        paid[n] = np.where(go, usd * rate, 0.0)
        d = max(k - 1, 0) // DAY
        book.orders[d] += go.sum()
        book.traded[d] += usd[go].sum()
        states[n + 1] = held
    np.add.at(book.cost, np.maximum(at - 1, 0) // DAY, paid)

    state = np.searchsorted(at, np.arange(last + 1), side="right")  # held after the bar's orders
    equity = CAPITAL
    for d in range(days):
        lo, hi = d * DAY, (d + 1) * DAY
        h = states[state[lo:hi]]
        if not h.any() and not book.cost[d].any():
            continue
        p = np.nan_to_num(mk.close[lo : hi + 1])
        gain = h * (np.diff(p, axis=0) - np.diff(mk.paid[lo : hi + 1], axis=0))
        value = h * p[:-1]
        if floor is not None and d >= floor_from:
            costs = np.zeros(DAY)
            mine = (at > lo) & (at <= hi)
            costs[at[mine] - lo - 1] = paid[mine].sum(axis=1)
            worth = equity + np.cumsum(gain.sum(axis=1) - costs)
            after = np.abs(states[state[lo + 1 : hi + 1]] * p[1:]).sum(axis=1)
            low = np.flatnonzero((worth <= floor * after) & (after > 0))
            if len(low):
                return _forced(book, mk, d, lo + 1 + int(low[0]), h, states, state, at, paid)
            equity = float(worth[-1])
        book.gain[d] = gain.sum(axis=0)
        book.weight[d] = value.sum(axis=0) / DAY
        book.gross[d] = np.abs(value).sum() / DAY
        book.at_open[d] = value[0]
    return book


def _forced(book, mk, d, k, h, states, state, at, paid) -> Book:
    """Everything sold at the close of bar k of day d, nothing after it."""
    lo = d * DAY
    n = k - lo
    p = np.nan_to_num(mk.close[lo : k + 1])
    gain = h[:n] * (np.diff(p, axis=0) - np.diff(mk.paid[lo : k + 1], axis=0))
    value = h[:n] * p[:-1]
    left = np.abs(states[state[k]]) * p[-1]
    book.gain[d], book.gain[d + 1 :] = gain.sum(axis=0), 0.0
    book.weight[d], book.at_open[d] = value.sum(axis=0) / DAY, value[0]
    book.gross[d] = np.abs(value).sum() / DAY
    mine = (at > lo) & (at <= k)
    book.cost[d] = paid[mine].sum(axis=0) + left * (FEE + mk.rate)
    rate = FEE + mk.rate
    book.traded[d] = (paid[mine] / rate).sum() + left.sum()
    book.orders[d] = (paid[mine] > 0).sum() + (left > 0).sum()
    book.cost[d + 1 :] = 0.0
    book.orders[d + 1 :] = book.traded[d + 1 :] = 0.0
    book.closed_out = k
    return book


def by_position(b: Book, mk: Market, first_day: int, days: int, close_at_end: bool) -> pd.Series:
    """Dollars of each followed position inside the days asked for, each with its own costs."""
    t = b.followed
    a, e, c = t.entry.to_numpy(), t.exit.to_numpy(), t.coin.to_numpy()
    lo, hi = first_day * DAY, (first_day + days) * DAY
    q = (t.side * t.usd / t.price).to_numpy()
    s, f = np.clip(a, lo, hi), np.clip(e, lo, hi)
    gain = q * (mk.close[f, c] - mk.close[s, c] - (mk.paid[f, c] - mk.paid[s, c]))
    gain = np.where(f > s, np.nan_to_num(gain), 0.0)
    rate = FEE + mk.rate[c]
    enters = (a > lo) & (a <= hi)
    leaves = (e > lo) & (e <= hi) & (~t.open.to_numpy() | close_at_end)
    cost = np.abs(q) * rate * (mk.close[a, c] * enters + mk.close[e, c] * leaves)
    return pd.Series(gain - cost, index=t.index)


def trend(b: Book, mk: Market) -> np.ndarray:
    """A simple trend book: each coin the book holds at 00:00, by the sign of its past 28 days, the
    same money at work in it that day; change and funding, no costs."""
    edge = mk.close[np.arange(mk.cal.days) * DAY]
    past = np.full_like(edge, np.nan)
    past[USUAL:] = edge[:-USUAL]
    for c in range(edge.shape[1]):  # a younger coin: since its first price
        known = np.flatnonzero(np.isfinite(edge[:, c]))
        if len(known):
            hole = ~np.isfinite(past[:, c]) & np.isfinite(edge[:, c])
            past[hole, c] = edge[known[0], c]
    sign = np.sign(np.nan_to_num(edge / past - 1))
    return (np.abs(b.at_open) / CAPITAL * sign * mk.move).sum(axis=1)
