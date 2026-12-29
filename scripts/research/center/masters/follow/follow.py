"""Plan `ma_gmx_follow`, sections 2 and 3: positions of the accounts, what a follower makes of
them, who is eligible, the score and the choice. Numbers of accounts live in memory only.

Days run from 00:00 to 00:00 by the ends of the bars: what is filled at 00:00 belongs to the day
that ends there. Rules marked (n) are the points of the checker's list of readings.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from load import UNKNOWN, Changes, Market
from rules import CFG, DAY, STEP, USUAL, WAIT, ZERO, Calendar

E, X, P, S = CFG["eligible"], CFG["exit"], CFG["position"], CFG["score"]
FEE = CFG["costs"]["fee_bp"] / 1e4
LONGEST = int(X["longest_days"]) * DAY
CHUNK, PART = 1_000_000, 1000  # rows and accounts at a time
HEAD = ["account", "market", "long"]


def month_of(cal: Calendar, seconds: np.ndarray) -> np.ndarray:
    """Number of the calendar month of a time; the first month of the data is 0."""
    edge = [ZERO + cal.first_day(m) * 86400 for m in range(len(cal.months) + 1)]
    return np.searchsorted(edge, seconds, side="right") - 1


# ------------------------------------------------------------------ who is eligible


def busy(ch: Changes, cal: Calendar) -> np.ndarray:
    """month x account: enough decreases and enough dollars traded in that month (32)."""
    n, months = len(ch.ids), len(cal.months)
    key = month_of(cal, ch.time) * n + ch.account
    closes = np.bincount(key[~ch.up], minlength=n * months)
    usd = np.bincount(key, ch.usd, minlength=n * months)
    ok = (closes >= E["decreases_last_month"]) & (usd >= E["usd_last_month"])
    return ok.reshape(months, n)


def positions(ch: Changes) -> pd.DataFrame:
    """Positions from zero to zero: times of opening, of the first block after which the size is
    below half of its largest so far, and of the close (-1: not yet).

    Running sum, rows of one block together, increases before decreases (9, 10); after a decrease
    zero if below 1 dollar or below 1% of the largest size since the opening; checked after each
    block (12).
    """
    order = np.lexsort((ch.block, ch.long, ch.market, ch.account))
    a, m, s, b = ch.account[order], ch.market[order], ch.long[order], ch.block[order]
    fresh = np.ones(len(order), bool)  # first row of a position's group
    fresh[1:] = (a[1:] != a[:-1]) | (m[1:] != m[:-1]) | (s[1:] != s[:-1])
    start = np.flatnonzero(fresh | np.r_[True, b[1:] != b[:-1]])
    del b
    fresh = fresh[start]
    row = order[start]
    usd = np.where(ch.up, ch.usd, 0.0)[order]
    more = np.add.reduceat(usd, start)
    usd = np.where(ch.up, 0.0, ch.usd)[order]
    less = np.add.reduceat(usd, start)
    del usd, order, a, m, s
    small, share = P["zero_below_usd"], P["zero_below_share_of_largest"]
    half = X["below_share_of_largest"]
    opened, cuts, closed = [], [], []
    size = top = 0.0
    first = cut = -1

    def done(end):
        opened.append(first)
        cuts.append(cut)
        closed.append(end)

    for lo in range(0, len(start), CHUNK):
        part = slice(lo, lo + CHUNK)
        rows = zip(fresh[part].tolist(), more[part].tolist(), less[part].tolist(), strict=True)
        for n, (new, plus, minus) in enumerate(rows, lo):
            if new:
                if size > 0.0:
                    done(-1)
                size = 0.0
            before, size = size, max(size + plus - minus, 0.0)
            top = max(top, size) if before > 0.0 else size
            if minus > 0.0 and (size < small or size < share * top):
                size = 0.0
            if before == 0.0:
                if size > 0.0:
                    first, cut = n, -1
                continue
            if cut < 0 and size < half * top:
                cut = n
            if size == 0.0:
                done(n)
    if size > 0.0:
        done(-1)
    opened, cuts, closed = (np.array(v, np.int64) for v in (opened, cuts, closed))
    at = row[opened]

    def time(v):
        return np.where(v >= 0, ch.time[row[v]], -1)

    return pd.DataFrame(
        {
            "account": ch.account[at],
            "market": ch.market[at],
            "long": ch.long[at],
            "block": ch.block[at],
            "opened": ch.time[at],
            "cut": time(cuts),
            "closed": time(closed),
        }
    )


def eligible(pos: pd.DataFrame, active: np.ndarray, cal: Calendar) -> dict[int, np.ndarray]:
    """For each judged month the accounts that were busy the month before and whose closed
    positions of the six calendar months before had a middle life of 12 hours or more (33)."""
    t = pos[pos.closed >= 0]
    ends = month_of(cal, t.closed.to_numpy())
    account = t.account.to_numpy()
    hours = (t.closed - t.opened).to_numpy() / 3600
    out = {}
    for m in cal.judged:
        ok = (ends >= m - E["months"]) & (ends < m) & active[m - 1][account]
        g = pd.Series(hours[ok]).groupby(account[ok]).agg(["size", "median"])
        g = g[(g["size"] >= E["closed_positions"]) & (g["median"] >= E["least_middle_hours"])]
        out[m] = g.index.to_numpy(np.int64)
    return out


# ------------------------------------------------------------------ what a follower does


def first_bar(seconds: np.ndarray, wait: int) -> np.ndarray:
    """First bar that ends at least `wait` seconds after the block (11)."""
    return -((ZERO - seconds - wait) // STEP)


def trades(pos: pd.DataFrame, coin_of: np.ndarray, mk: Market, wait: int = WAIT) -> pd.DataFrame:
    """The follower's trade for each position, before places. `open`: still held at the last bar.

    Out at the first of: half size, 30 days, a short at 1.9 times its price, the contract's last
    traded bar (17). An exit bar without a price waits for the next bar that has one.
    """
    last = mk.cal.last_bar
    t = pos[pos.market.to_numpy() < UNKNOWN]
    c = coin_of[t.market.to_numpy()]
    a = first_bar(t.opened.to_numpy(), wait)
    cut = t.cut.to_numpy()
    b = np.where(cut >= 0, first_bar(cut, wait), a + LONGEST)
    b = np.minimum(b, a + LONGEST)
    ok = (a <= last) & (b > a)
    ok[ok] &= mk.bar[a[ok], c[ok]] & (mk.ends[c[ok]] > a[ok])
    t, a, b, c = t[ok], a[ok], b[ok], c[ok]
    b = np.minimum(b, mk.ends[c])
    price = mk.close[a, c]
    short = ~t.long.to_numpy()
    level = X["short_closed_at_times_entry"]
    for i in np.flatnonzero(short):
        path = mk.close[a[i] + 1 : min(b[i], last) + 1, c[i]]
        if len(path) and path.max() >= level * price[i]:
            b[i] = a[i] + 1 + int(np.argmax(path >= level * price[i]))
    for i in np.flatnonzero(b <= last):
        if not mk.bar[b[i], c[i]]:
            later = np.flatnonzero(mk.bar[b[i] :, c[i]])
            b[i] = b[i] + later[0] if len(later) else last + 1
    out = pd.DataFrame(
        {
            "account": t.account.to_numpy(),
            "market": t.market.to_numpy(),
            "side": np.where(short, -1, 1),
            "block": t.block.to_numpy(),
            "month": month_of(mk.cal, t.opened.to_numpy()),
            "coin": c,
            "entry": a,
            "exit": np.minimum(b, last),
            "open": b > last,
            "price": price,
        }
    )
    return out.sort_values(["account", "entry", "block", "market", "side"], ignore_index=True)


class Places:
    """Usual number of positions open when one is opened: median over the follower's entries of the
    183 days before a month, places not limited, the new one counted (4)."""

    def __init__(self, t: pd.DataFrame, cal: Calendar):
        self.cal, self.of, self.had = cal, {}, {}
        for account, g in t.groupby("account", sort=False):
            a, b = g.entry.to_numpy(), np.sort(g.exit.to_numpy() + g.open.to_numpy())
            now = np.searchsorted(a, a, side="right") - np.searchsorted(b, a, side="right")
            self.of[account] = a, now

    def __call__(self, account: int, m: int) -> int:
        if (account, m) not in self.had:
            end = self.cal.first_day(m) * DAY
            a, now = self.of.get(account, (np.empty(0), np.empty(0)))
            window = CFG["places"]["look_back_days"] * DAY
            lo, hi = np.searchsorted(a, [end - window, end], side="right")
            n = int(np.ceil(np.median(now[lo:hi]))) if hi > lo else 1
            self.had[account, m] = max(1, n)
        return self.had[account, m]


def seated(t: pd.DataFrame, places: Places) -> pd.DataFrame:
    """The one list of followed positions of each account, made forward in time: places of the
    month of entry, open positions keep their place and stake (3, 5). `share` of the account's
    stake; left out: no row, never entered later (7)."""
    share = np.zeros(len(t))
    who, held = None, []
    cols = (t.account, t.entry, t.exit + t.open, t.month)
    for n, (account, a, b, m) in enumerate(zip(*(c.tolist() for c in cols), strict=True)):
        if account != who:
            who, held = account, []
        held = [(e, w) for e, w in held if e > a]
        free = places(account, m)
        if len(held) < free and sum(w for _, w in held) + 1 / free <= 1 + 1e-9:
            held.append((b, 1 / free))
            share[n] = 1 / free
    return t.assign(share=share)[share > 0].reset_index(drop=True)


# ------------------------------------------------------------------ the daily lead of a follower


@dataclass
class Leads:
    """accounts x days, stake of one dollar: lead after costs, before fee and spread, days that
    count (a position, usual weights or an order)."""

    accounts: np.ndarray
    net: np.ndarray
    gross: np.ndarray
    counts: np.ndarray
    at: dict = field(default_factory=dict)

    def __post_init__(self):
        self.at = {a: i for i, a in enumerate(self.accounts.tolist())}

    def rows(self, accounts) -> np.ndarray:
        return np.array([self.at[a] for a in accounts], int)


def spans(entry: np.ndarray, exit: np.ndarray):
    """Pieces of each trade by day: number of the trade, day, first and last bar."""
    d0, n = entry // DAY, np.maximum((exit - 1) // DAY - entry // DAY + 1, 0)
    n = np.where(exit > entry, n, 0)
    i = np.repeat(np.arange(len(entry)), n)
    d = d0[i] + np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n)
    return i, d, np.maximum(entry[i], d * DAY), np.minimum(exit[i], (d + 1) * DAY)


def leads(s: pd.DataFrame, accounts: np.ndarray, mk: Market) -> Leads:
    """Section 3, point 3: the follower of each account alone, less its own usual weights."""
    accounts, shape = np.sort(np.asarray(accounts)), (len(accounts), mk.cal.days)
    out = Leads(accounts, np.empty(shape), np.empty(shape), np.empty(shape, bool))
    for lo in range(0, len(accounts), PART):  # in parts, for the memory
        part = slice(lo, lo + PART)
        out.net[part], out.gross[part], out.counts[part] = _leads(s, accounts[part], mk)
    return out


def _leads(s: pd.DataFrame, accounts: np.ndarray, mk: Market):
    days, coins = mk.cal.days, len(mk.names)
    size = len(accounts) * days
    s = s[s.account.isin(accounts)]
    who = np.searchsorted(accounts, s.account.to_numpy())
    c, a, b = s.coin.to_numpy(), s.entry.to_numpy(), s.exit.to_numpy()
    units = s.side.to_numpy() * s.share.to_numpy() / s.price.to_numpy()  # coins, fixed at entry

    i, d, lo, hi = spans(a, b)
    k, q = c[i], units[i]
    result = q * (mk.close[hi, k] - mk.close[lo, k] - (mk.paid[hi, k] - mk.paid[lo, k]))
    gross = np.bincount(who[i] * days + d, result, minlength=size)
    weight = q * (mk.level[hi, k] - mk.level[lo, k]) / DAY  # the day's mean marked value
    pair, inverse = np.unique(who[i] * coins + k, return_inverse=True)
    present = np.bincount(who[i] * days + d, minlength=size).reshape(-1, days)

    # orders: the change of the net position of one bar
    out = ~s.open.to_numpy()
    order = pd.DataFrame(
        {
            "key": np.r_[who, who[out]] * coins + np.r_[c, c[out]],
            "bar": np.r_[a, b[out]],
            "move": np.r_[units, -units[out]],
        }
    )
    order = order.groupby(["key", "bar"], sort=False).move.sum().reset_index()
    key, bar = order.key.to_numpy(), order.bar.to_numpy()
    paid = np.abs(order.move.to_numpy()) * mk.close[bar, key % coins] * (FEE + mk.rate[key % coins])
    on = (key // coins) * days + (bar - 1) // DAY
    costs = np.bincount(on, paid, minlength=size).reshape(-1, days)
    ordered = np.bincount(on, minlength=size).reshape(-1, days) > 0

    gross = gross.reshape(-1, days)
    block = 400
    for j in range(0, len(pair), block):
        mine = (inverse >= j) & (inverse < j + block)
        held = np.zeros((min(block, len(pair) - j), days))
        np.add.at(held, (inverse[mine] - j, d[mine]), weight[mine])
        p = pair[j : j + block]
        np.subtract.at(gross, p // coins, usual(held) * mk.move[:, p % coins].T)
    recent = np.cumsum(np.c_[np.zeros(len(accounts), int), present], axis=1)
    low = np.maximum(np.arange(days) - USUAL, 0)
    past = recent[:, np.arange(days)] - recent[:, low]
    return gross - costs, gross, (present > 0) | ordered | (past > 0)


def usual(held: np.ndarray) -> np.ndarray:
    """Mean of the 28 whole days before each day (last axis), always divided by 28 (23, 24)."""
    days = held.shape[-1]
    run = np.zeros((*held.shape[:-1], days + 1))
    np.cumsum(held, axis=-1, out=run[..., 1:])
    low = np.maximum(np.arange(days) - USUAL, 0)
    return (run[..., np.arange(days)] - run[..., low]) / USUAL


# ------------------------------------------------------------------ score and choice


def score(x: np.ndarray, counts: np.ndarray, m: int, cal: Calendar) -> np.ndarray:
    """Shrunk t-value of the daily leads over 2, 4 and 6 months before month m, their mean.
    x, counts: eligible accounts x days. s2 is pooled over the days that count (29)."""
    end, parts = cal.first_day(m), []
    for back in S["look_back_months"]:
        lo = cal.first_day(max(m - back, 0))
        v, on = x[:, lo:end], counts[:, lo:end]
        v = np.where(on, v, 0.0)
        squares = (v**2).sum(axis=1)
        s2 = squares.sum() / max(on.sum(), 1)
        under = np.sqrt(squares + S["shrink_days"] * s2)
        parts.append(np.divide(v.sum(axis=1), under, out=np.zeros(len(v)), where=under > 0))
    return np.mean(parts, axis=0)


def ranked(accounts: np.ndarray, value: np.ndarray) -> np.ndarray:
    """Accounts from the highest score down; equal scores by the account's number (34)."""
    return accounts[np.lexsort((accounts, -value))]


def twins(pos: pd.DataFrame, chosen: np.ndarray, m: int, cal: Calendar) -> int:
    """How many of the chosen look like the same person as one above them: at least half and at
    least 5 of their openings of the six months before lie within 60 seconds of openings of one
    account above, same market and side (35). Counted only, no rule."""
    r = CFG["same_person_counted_only"]
    lo = ZERO + cal.first_day(max(m - E["months"], 0)) * 86400
    hi = ZERO + cal.first_day(m) * 86400
    o = pos[pos.account.isin(chosen) & (pos.opened >= lo) & (pos.opened < hi)]
    place = {a: i for i, a in enumerate(chosen.tolist())}
    total = o.account.map(place).value_counts()
    near: dict[tuple[int, int], set] = {}
    for _, g in o.sort_values("opened").groupby(["market", "long"]):
        t, a, n = g.opened.to_numpy(), g.account.map(place).to_numpy(), g.index.to_numpy()
        hi_ = np.searchsorted(t, t + r["seconds"], side="right")
        for i in np.flatnonzero(hi_ > np.arange(len(t)) + 1):
            for j in range(i + 1, hi_[i]):
                if a[i] != a[j]:
                    low = i if a[i] > a[j] else j
                    near.setdefault((a[low], min(a[i], a[j])), set()).add(n[low])
    gone: set[int] = set()
    for mine, above in sorted(near):
        found = len(near[mine, above])
        if above not in gone and found >= max(
            r["least_openings"], r["share_of_openings"] * total[mine]
        ):
            gone.add(mine)
    return len(gone)
