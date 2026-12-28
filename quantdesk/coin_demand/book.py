"""The depot's money: what the positions of the rule earn and cost. Pure arithmetic.

Every day at 01:00 UTC each position is brought to its share of the money, at the price of 01:00
and at the cost of a real trade, also the small part that only prices have moved away from the
share. The research held the shares constant without charging for that. Positions earn from fill to
fill; a day's value is that of 24:00 UTC. The course is worked out anew from the tables every time,
so a day that was missed gives the same figures later.

Money, entries and trades are kept by the ledger of the desk account, so that the same words mean
the same: the entry is the average price paid since a position was opened or turned, and profit is
the price against it, before costs and funding.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from ..desk_account.ledger import Book
from .tables import DAY, FILL, H, Tables, plain

LISTED = 1.0                                           # dollars: smaller trades are only counted


@dataclass
class Course:
    daily: list = field(default_factory=list)          # [date, value at 24:00]
    costs: float = 0.0
    funding: float = 0.0                               # received (+) or paid (-)
    provisional: float = 0.0                           # the part of it that is not final yet
    n_trades: int = 0
    correction: dict = field(default_factory=dict)     # month -> true less provisional, dollars
    qty: pd.Series | None = None
    money: pd.Series | None = None                     # dollars of each position at the last fill
    filled: pd.Timestamp | None = None
    cash: float = 0.0
    entry: dict = field(default_factory=dict)          # coin -> price, date, time
    realised: float = 0.0                              # price gains of what was sold or bought back
    trades: list = field(default_factory=list)         # decided by the rule, a dollar or more
    small: dict = field(default_factory=dict)          # date -> [number, dollars, cost] of the rest


def why(new: float, old: float) -> str | None:
    """What the rule did, or None when only prices had moved the position off its share."""
    if abs(new - old) < 1e-12:
        return None
    if not old:
        return "New position"
    if not new:
        return "Position closed"
    if new * old < 0:
        return "Turned long" if new > 0 else "Turned short"
    size = "Larger" if abs(new) > abs(old) else "Smaller"
    return f"{size} {'long' if new > 0 else 'short'} share"


def rate(true: dict, T: Tables, day: pd.Timestamp, coin: str, hour: int
         ) -> tuple[float, float | None]:
    """(provisional, true or None when the monthly file is not there) of one payment."""
    first, at = T.funding.get((day, coin), {}).get(hour, 0.0), day + hour * H
    month = true.get(f"{at:%Y-%m}", {}).get(plain(coin))
    return first, None if month is None else month.get(at, 0.0)


def first(T: Tables, held: pd.DataFrame, start: pd.Timestamp, money: float, cfg: dict) -> Course:
    """The day of the start before its own table is there. The rule has decided at 00:00, so what it
    buys is known, only the price of 01:00 is not: the one of 00:00 stands in for it. Provisional,
    nothing of it is kept: with the first table ``run`` works the day out anew."""
    c, book = Course(), Book("america", float(money))
    price, w = T.prices.loc[start], held.loc[start]
    spread = T.spread.ffill(limit=5).fillna(cfg["missing_half_spread_bp"] * 1e-4).loc[start]
    c.money = (w * money).where(price.notna(), 0.0)
    c.filled = start + FILL * H
    want = {s: usd / price[s] for s, usd in c.money[c.money != 0].items()}
    for r in book.rebalance({"depot": want}, price, f"{c.filled:%Y-%m-%dT%H:%M:%SZ}",
                            lambda s: cfg["fee_bp"] * 1e-4 + spread[s], ""):
        c.n_trades += int(r["value"] > 0.005)
        r["why"] = why(w[r["symbol"]], 0.0)
        if r["value"] >= LISTED:
            c.trades.append(r)
        elif r["value"] > 0.005:
            n = c.small.setdefault(f"{start:%Y-%m-%d}", [0, 0.0, 0.0])
            n[:] = n[0] + 1, n[1] + r["value"], n[2] + r["cost"]
    c.qty = pd.Series(book.net(), dtype=float).reindex(held.columns).fillna(0.0)
    c.cash, c.entry, c.costs = book.cash, book.entry, book.costs
    return c


def run(T: Tables, held: pd.DataFrame, start: pd.Timestamp, money: float, true: dict, cfg: dict
        ) -> Course:
    """From ``start`` (a day: decided at its 00:00, bought at its 01:00) to the last table."""
    c, book = Course(), Book("america", float(money))
    spread = T.spread.ffill(limit=5).fillna(cfg["missing_half_spread_bp"] * 1e-4)
    shares = held.iloc[0] * 0

    def pay(day, hours):
        fill = T.prices.loc[c.filled]
        for s in sorted(book.net()):
            for h in hours:
                known, final = rate(true, T, day, s, h)
                if not known and not final:
                    continue
                before = book.funding
                book.pay_funding(s, known if final is None else final, fill[s])
                if final is None:
                    c.provisional += book.funding - before
                else:
                    m = f"{day + h * H:%Y-%m}"
                    more = -book.net()[s] * fill[s] * (final - known)
                    c.correction[m] = c.correction.get(m, 0.0) + more

    for day in T.days[T.days >= start]:
        at = day + FILL * H
        price = T.prices.loc[at]
        if c.filled is not None:                               # the night's hour, old positions
            pay(day, [1])
        now, w = book.value(price), held.loc[day]
        c.money = (w * now).where(price.notna(), 0.0)
        have, entry = book.net(), {s: e["price"] for s, e in book.entry.items()}
        want = {s: usd / price[s] for s, usd in c.money[c.money != 0].items()}
        rows = book.rebalance({"depot": want}, price, f"{at:%Y-%m-%dT%H:%M:%SZ}",
                              lambda s, d=day: cfg["fee_bp"] * 1e-4 + spread.at[d, s], "")
        for r in rows:
            s = r["symbol"]
            old, new = have.get(s, 0.0), want.get(s, 0.0)
            gone = old if old * new <= 0 else old - new if abs(new) < abs(old) else 0.0
            c.realised += gone * (price[s] - entry[s]) if gone else 0.0
            c.n_trades += int(r["value"] > 0.005)
            r["why"] = why(w[s], shares[s])
            if r["why"] and r["value"] >= LISTED:
                c.trades.append(r)
            elif r["value"] > 0.005:
                n = c.small.setdefault(f"{day:%Y-%m-%d}", [0, 0.0, 0.0])
                n[:] = n[0] + 1, n[1] + r["value"], n[2] + r["cost"]
        c.filled, shares = at, w
        pay(day, range(2, 25))
        c.daily.append([f"{day:%Y-%m-%d}", book.value(T.prices.loc[day + DAY])])
    c.qty = pd.Series(book.net(), dtype=float).reindex(held.columns).fillna(0.0)
    c.cash, c.entry, c.costs, c.funding = book.cash, book.entry, book.costs, book.funding
    return c
