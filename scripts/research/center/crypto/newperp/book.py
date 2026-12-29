# ruff: noqa: E501
"""Plan `cr_new_perp_short`: what one case brings, hour by hour, and the account.

Everything of a case is a share of the stake of one leg. The short is sold and the ten are bought at the close of the hour of the fill (row r0); a funding payment stamped
at the end of row r is charged if r0 < r <= row of the exit, rate x close of that hour / entry price.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from cases import CFG, FIVE_DAYS, HOLD, Case, Market

C, A, FC = CFG["costs"], CFG["account"], CFG["forced_closing"]
BP = 1e-4
FEE, FLOOR, UNKNOWN, TEN_BP = C["fee_bp_side"] * BP, C["spread_floor_bp"] * BP, C["spread_unknown_bp"] * BP, C["spread_of_the_ten_bp"] * BP
IMPACT, LEAST_BOOK = C["impact_share"], C["least_book_usd"]
STRESSED = {"fee": C["stressed"]["fee_bp_side"] / C["fee_bp_side"], "spread": C["stressed"]["spread_multiple"]}
TINY = 1e-12


@dataclass
class Leg:
    """One short, or one coin held long, from its fill to its end. `bar`: 5-minute bar at whose close it ends; `row`: last row whose funding counts."""
    i: int
    why: str                                                                                   # time, pause, end, forced, crash
    px: float                                                                                  # price of the exit over the entry price (a forced closing: nan)
    bar: int
    row: int
    funding: float                                                                             # received (+) or paid (-)
    price: float                                                                               # gain of the price
    fee: float = 0.0
    spread: float = 0.0
    impact: float = 0.0
    opened: tuple[float, float, float] = (0.0, 0.0, 0.0)                                       # of these the part paid at the fill


@dataclass
class Result:
    case: Case
    short: Leg
    long: list[Leg]
    r0: int
    lost_file: bool = False
    notes: list[str] = field(default_factory=list)

    def price_short(self) -> float:
        return self.short.price

    def price_long(self) -> float:
        return float(np.mean([x.price for x in self.long]))

    def funding(self) -> float:
        return self.short.funding + float(np.mean([x.funding for x in self.long]))

    def before(self) -> float:
        """Before costs: price and funding of both legs."""
        return self.price_short() + self.price_long() + self.funding()

    def costs(self, fee: float = 1.0, spread: float = 1.0, impact: float = 1.0) -> float:
        def one(x: Leg) -> float:
            return fee * x.fee + spread * x.spread + impact * x.impact
        return one(self.short) + float(np.mean([one(x) for x in self.long]))

    def net(self, **kw) -> float:
        return self.before() - self.costs(**kw)

    def short_alone(self) -> float:
        s = self.short
        return s.price + s.funding - s.fee - s.spread - s.impact


# ------------------------------------------------------------------ pieces

def half_spread(M: Market, i: int, r: int) -> float:
    """Mean of the twelve 5-minute bars that end with hour row r, signed values, then the floor; 10 bp if none can be measured."""
    g = M.five(i, 12 * r, 12 * r + 12)[2]
    return max(float(np.nanmean(g)), FLOOR) if np.isfinite(g).any() else UNKNOWN


def impact(M: Market, i: int, r: int, side: int, order: float) -> float:
    """side -1: we sell into the buyers' orders; +1: we buy from the sellers' orders."""
    b = M.book(i, r, side)
    return IMPACT * order / (2 * (b if np.isfinite(b) and b > 0 else LEAST_BOOK))


def payments(M: Market, i: int, a: int, b: int, entry: float) -> np.ndarray:
    """Rate x close of the hour / entry price for the rows a to b (b included)."""
    if b < a:
        return np.zeros(0)
    f = np.nan_to_num(M.funding[a : b + 1, i].astype(float))
    out = np.zeros(b - a + 1)
    at = np.flatnonzero(f)
    if len(at):
        out[at] = f[at] * M.last(i, a + at) / entry
    return out


def silent(M: Market, i: int, a: int, b: int, hole: np.ndarray) -> tuple[str, int] | None:
    """The first hour of the rows a to b (b included) in which contract i does not trade and that is no hole: ('pause', first row with a trade after it), or
    ('end', last row with a trade) if there is none up to five days after row b. `hole` begins at row a."""
    t = M.traded[a : b + 1, i]
    bad = np.flatnonzero(~t & ~hole[: b + 1 - a])
    if not len(bad):
        return None
    p = a + int(bad[0])
    q = M.next_row(i, p)
    if q is not None and q <= b + FIVE_DAYS:
        return "pause", q
    x = M.rows(i)
    return "end", int(x[np.searchsorted(x, p) - 1])


def barrier(M: Market, i: int, r0: int, last: int, entry: float, pay: np.ndarray, margin: float, maintenance: float, notes: list[str]) -> int | None:
    """First 5-minute bar, of the hours r0 + 1 to `last`, whose high reaches entry x (1 + margin + funding until its start) / (1 + maintenance)."""
    if last <= r0:
        return None
    n = last - r0
    until = np.r_[0.0, np.cumsum(pay)][:n]                                                     # paid or received up to the start of each hour
    level = entry * (1 + margin + until) / (1 + maintenance) * (1 - TINY)
    high = M.five(i, 12 * (r0 + 1), 12 * (last + 1))[1].reshape(n, 12)
    with np.errstate(invalid="ignore"):
        hit = high >= level[:, None]
    at = int(np.argmax(hit)) if hit.any() else None
    if M.high is not None:                                                                     # an hour whose 5-minute bars are not complete: its own high counts, at its last bar
        hour = M.high[r0 + 1 : last + 1, i]
        seen = np.where(np.isfinite(high), high, -np.inf).max(axis=1)
        with np.errstate(invalid="ignore"):
            hidden = np.flatnonzero((hour >= level) & (seen < level) & (hour > seen * (1 + 1e-6)))
        if len(hidden) and (at is None or 12 * int(hidden[0]) + 11 < at):
            at = 12 * int(hidden[0]) + 11
            notes.append("forced closing seen in the hourly high only")
    return None if at is None else 12 * (r0 + 1) + at


def outcome(M: Market, c: Case, *, hold: int = HOLD, later: int = 0, margin: float = FC["margin_paid_in_full"], maintenance: float = FC["maintenance"], against: np.ndarray | None = None,
            crash: np.ndarray | None = None, order: float = A["stake_usd"]) -> Result | None:
    """`later`: hours by which fill and exit move; `against`: contracts held long instead of the ten; `crash`: rows in which the mean coin falls by 15% or more."""
    if M.real and not M.allowed:
        raise PermissionError("these are real prices: outcomes only through report.Run, which asks the gate")
    i, r0, notes = c.i, 24 * c.k + later, []
    x = r0 + hold
    if x >= M.T:
        return None
    if not M.traded[r0, i] and not M.hole(c.ten, r0, r0 + 1)[0]:
        return None
    longs = c.ten if against is None else against
    entry = float(M.last(i, r0))
    hole = M.hole(c.ten, r0 + 1, min(x + FIVE_DAYS, M.T - 1) + 1)
    # --- how the short ends, forced closing aside
    s = silent(M, i, r0 + 1, x, hole)
    why, row = ("time", x) if s is None else s
    row = max(row, r0)
    if why == "end" and x + FIVE_DAYS >= M.T:
        notes.append("end read from fewer than five days after the exit")
    pay = payments(M, i, r0 + 1, max(row, r0), entry)
    looked = row - 1 if why == "pause" else row                                                # the hour in which a pause ends counts by its close alone
    bar = barrier(M, i, r0, looked, entry, pay, margin, maintenance, notes)
    px = float(M.last(i, row)) / entry
    end = 12 * row + 11
    if bar is not None:
        why, end = "forced", bar
    elif why == "pause" and px >= (1 + margin + pay.sum()) / (1 + maintenance) * (1 - TINY):
        why = "forced after a pause"
    # --- the hour of the crash: the short is closed at the price before it, the long leg at the price after it
    sell_row: int | None = None
    if crash is not None and len(crash):
        h = crash[(crash > r0) & (12 * crash <= end)]
        if len(h):
            why, row = "crash", int(h[0]) - 1
            px, end, sell_row = float(M.last(i, row)) / entry, 12 * row + 11, int(h[0])
    # --- the short
    hs, im = half_spread(M, i, r0), impact(M, i, r0, -1, order)
    if why.startswith("forced"):
        S = Leg(i, why, np.nan, end, end // 12, 0.0, -margin, FEE, hs, im, (FEE, hs, im))
    else:
        m = 2.0 if why == "end" else 1.0
        S = Leg(i, why, px, end, row, float(pay[: row - r0].sum()), 1 - px, FEE * (1 + px), hs + px * m * half_spread(M, i, row), im + px * impact(M, i, row, 1, order), (FEE, hs, im))
    # --- the ten
    if why == "forced":
        L = [sold_at_bar(M, int(j), r0, end + 1, hole) for j in longs]
    else:
        L = [sold_at_row(M, int(j), r0, S.row if sell_row is None else sell_row, hole) for j in longs]
    if (h := int(hole[: x - r0].sum())):
        notes.append(f"{h} hours a hole for everybody")
    notes += [f"short: {S.why}"] * (S.why not in ("time", "forced", "crash")) + [f"{M.symbols[y.i]}: {y.why}" for y in L if y.why != "time"]
    return Result(c, S, L, r0, file_missing(M, i, r0, x), notes)


def long_leg(M: Market, i: int, r0: int, why: str, price: float, bar: int) -> Leg:
    entry = float(M.last(i, r0))
    row, px = (bar + 1) // 12 - 1, price / entry
    return Leg(i, why, px, bar, row, -float(payments(M, i, r0 + 1, row, entry).sum()), px - 1, FEE * (1 + px), TEN_BP * (1 + px * (2 if why == "end" else 1)), 0.0, (FEE, TEN_BP, 0.0))


def sold_at_row(M: Market, i: int, r0: int, x: int, hole: np.ndarray) -> Leg:
    """One of the ten, sold at the close of row x unless it stops trading by itself before."""
    s = silent(M, i, r0 + 1, x, hole)
    why, row = ("time", x) if s is None else (s[0], max(s[1], r0))
    return long_leg(M, i, r0, why, float(M.last(i, row)), 12 * row + 11)


def sold_at_bar(M: Market, i: int, r0: int, j: int, hole: np.ndarray) -> Leg:
    """One of the ten after a forced closing: the close of 5-minute bar j, or of the next one with a trade."""
    h = j // 12
    s = silent(M, i, r0 + 1, h - 1, hole)
    if s is not None:
        return long_leg(M, i, r0, s[0], float(M.last(i, max(s[1], r0))), 12 * max(s[1], r0) + 11)
    c = M.five(i, j, j + 12 * 24)[0]
    at = np.flatnonzero(np.isfinite(c))
    q = M.next_row(i, h + 1)                                                                   # the hourly table says where the next trade is, if none is left in this hour
    if len(at) and (q is None or (j + at[0]) // 12 <= q):
        return long_leg(M, i, r0, "time", float(c[at[0]]), j + int(at[0]))
    if q is not None and q <= h + FIVE_DAYS:
        return long_leg(M, i, r0, "time", float(M.close[q, i]), 12 * q + 11)
    x = M.rows(i)
    row = max(int(x[np.searchsorted(x, h, "right") - 1]), r0)
    return long_leg(M, i, r0, "end", float(M.last(i, row)), 12 * row + 11)


def file_missing(M: Market, i: int, r0: int, x: int) -> bool:
    """No funding file of a month of the week, or no payment on record in it."""
    if M.no_file is not None and M.no_file(i, r0 + 1, x):
        return True
    return M.stamp is not None and not M.stamp[r0 + 1 : x + 1, i].any()


def jumps(M: Market, R: Result) -> list[str]:
    """For the list only: moves beyond threefold between two hours with a trade while a leg was held (a new unit of the price looks like this). Booked as they stand."""
    out = []
    for x in (R.short, *R.long):
        r = M.rows(x.i)
        c = M.close[r[(r >= R.r0) & (r <= x.row)], x.i]
        if len(c) > 1 and np.abs(np.diff(np.log(c))).max() > np.log(3):
            out.append(f"{M.symbols[x.i]}: a move beyond threefold between two hours")
    return out


# ------------------------------------------------------------------ hour by hour

def closed_in(bar: int) -> int:
    """The hour row in which a 5-minute bar lies."""
    return bar // 12


def path(M: Market, R: Result, fee: float = 1.0, spread: float = 1.0, impact_: float = 1.0) -> np.ndarray:
    """Gain or loss of the case at the close of rows r0, r0 + 1, ... until all of it is closed, costs taken when they arise. The last value is its net result."""
    legs = [(R.short, -1.0, 1.0)] + [(x, 1.0, 1.0 / len(R.long)) for x in R.long]
    n = max(closed_in(x.bar) for x, _, _ in legs) - R.r0 + 1
    out = np.zeros(max(n, 1))
    for x, sign, w in legs:
        end = closed_in(x.bar) - R.r0                                                 # row, counted from r0, at whose close it is closed
        entry = float(M.last(x.i, R.r0))
        v = np.zeros(len(out))
        if end > 0:
            at = np.arange(R.r0 + 1, R.r0 + end)
            p = M.last(x.i, at) / entry - 1
            f = np.cumsum(payments(M, x.i, R.r0 + 1, R.r0 + end - 1, entry))
            v[1:end] = sign * (p - f)
        paid = fee * x.opened[0] + spread * x.opened[1] + impact_ * x.opened[2]
        total = fee * x.fee + spread * x.spread + impact_ * x.impact
        v[: max(end, 0)] -= paid
        v[max(end, 0) :] = x.price + x.funding - total
        out += w * v
    return out


# ------------------------------------------------------------------ the account

@dataclass
class Account:
    taken: list[int]                                                                           # numbers of the cases
    skipped: list[int]
    gain: np.ndarray                                                                           # dollars gained or lost since the start, marked at every row
    tied: np.ndarray                                                                           # own money in open cases
    gross: np.ndarray                                                                          # both legs at their size at the fill, over 25,000 dollars
    booked_low: float                                                                          # lowest sum of booked gains and losses, dollars, at most 0
    trades: float                                                                              # dollars bought and sold

    def equity(self) -> np.ndarray:
        return A["usd"] + self.gain


def account(M: Market, results: dict[int, Result | None], usd: dict[int, float], stake: float = A["stake_usd"], own: float = A["stake_usd"], costs: dict | None = None) -> Account:
    """`results`: number of the case -> its result; `usd`: dollars of its first full day. `stake`: size of a leg; `own`: own money in it. Exits of an hour come before its entries."""
    costs = dict(costs or {})
    if "impact" in costs:
        costs["impact_"] = costs.pop("impact")
    order = sorted((n for n, r in results.items() if r is not None), key=lambda n: (results[n].r0, -usd[n], M.symbols[results[n].case.i]))
    open_until: list[int] = []
    taken, skipped, booked = [], [], []
    step, tied, trades = np.zeros(M.T), np.zeros(M.T), 0.0
    for n in order:
        r = results[n]
        now = 12 * r.r0 + 11
        open_until = [j for j in open_until if j > now]
        if len(open_until) >= A["most_at_once"]:
            skipped.append(n)
            continue
        open_until.append(r.short.bar)
        taken.append(n)
        p = stake * path(M, r, **costs)
        end = min(r.r0 + len(p), M.T)
        step[r.r0 : end] += np.diff(np.r_[0.0, p])[: end - r.r0]
        tied[r.r0 : closed_in(r.short.bar)] += 2 * own                                          # at the close of the hour of the exit it is free again
        booked.append((r.r0 + len(p), p[-1]))
        out = r.short.px if np.isfinite(r.short.px) else 0.0
        trades += stake * (2 + out + float(np.mean([x.px for x in r.long])))
    b = np.cumsum([v for _, v in sorted(booked)]) if booked else np.zeros(1)
    return Account(taken, skipped, np.cumsum(step), tied, tied * stake / own / A["usd"], float(min(b.min(), 0.0)), trades)


def largest_loss(equity: np.ndarray) -> np.ndarray:
    """Distance from the highest point so far (the start included), as a share of that point."""
    top = np.maximum(np.maximum.accumulate(equity), A["usd"])
    return equity / top - 1


def crash_rows(M: Market) -> np.ndarray:
    """Hours in which the mean of all contracts that traded in this hour and the one before falls by 15% or more, close over close."""
    out = []
    for a in range(1, M.T, 4000):
        b = min(a + 4000, M.T)
        with np.errstate(invalid="ignore"):
            r = M.close[a:b] / M.close[a - 1 : b - 1] - 1
        n = np.isfinite(r).sum(axis=1)
        m = np.where(n > 0, np.nansum(r, axis=1) / np.maximum(n, 1), 0.0)
        out.append(a + np.flatnonzero(m <= -CFG["stress_hour_fall"] + TINY))
    return np.concatenate(out) if out else np.zeros(0, int)


def to_days(M: Market, x: np.ndarray, how: str) -> pd.Series:
    """Hourly values to calendar days: 'end' the value at 24:00, 'mean' the mean of the day."""
    y = x[: 24 * M.K].reshape(M.K, 24)
    return pd.Series(y[:, -1] if how == "end" else y.mean(axis=1), pd.date_range(M.t0, periods=M.K, freq="D"))
