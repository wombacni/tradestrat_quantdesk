"""The depot's money: what the positions of the rule earn and cost. Pure arithmetic.

Every day at 01:00 UTC each position is brought to its share of the money, at the price of 01:00
and at the cost of a real trade, also the small part that only prices have moved away from the
share. The research held the shares constant without charging for that. Positions earn from fill to
fill; a day's value is that of 24:00 UTC. The course is worked out anew from the tables every time,
so a day that was missed gives the same figures later.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .tables import DAY, FILL, H, Tables, plain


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


def rate(true: dict, T: Tables, day: pd.Timestamp, coin: str, hour: int
         ) -> tuple[float, float | None]:
    """(provisional, true or None when the monthly file is not there) of one payment."""
    first, at = T.funding.get((day, coin), {}).get(hour, 0.0), day + hour * H
    month = true.get(f"{at:%Y-%m}", {}).get(plain(coin))
    return first, None if month is None else month.get(at, 0.0)


def run(T: Tables, held: pd.DataFrame, start: pd.Timestamp, money: float, true: dict, cfg: dict
        ) -> Course:
    """From ``start`` (a day: decided at its 00:00, bought at its 01:00) to the last table."""
    c, value = Course(), float(money)
    spread = T.spread.ffill(limit=5).fillna(cfg["missing_half_spread_bp"] * 1e-4)
    qty, mark = pd.Series(0.0, index=held.columns), None

    def pay(day, hours):
        nonlocal value
        for s in qty.index[qty != 0]:
            for h in hours:
                known, final = rate(true, T, day, s, h)
                if not known and not final:
                    continue
                usd = -qty[s] * T.prices.at[c.filled, s]
                got = usd * (known if final is None else final)
                value += got
                c.funding += got
                if final is None:
                    c.provisional += got
                else:
                    m = f"{day + h * H:%Y-%m}"
                    c.correction[m] = c.correction.get(m, 0.0) + usd * (final - known)

    for day in T.days[T.days >= start]:
        at = day + FILL * H
        price = T.prices.loc[at]
        if c.filled is not None:                               # the night's hour, old positions
            value += float((qty * (price - mark)).fillna(0).sum())
            pay(day, [1])
        w = held.loc[day]
        want = (w * value).where(price.notna(), 0.0)
        change = want - (qty * price).fillna(0)
        cost = float((change.abs() * (cfg["fee_bp"] * 1e-4 + spread.loc[day])).sum())
        c.costs += cost
        c.n_trades += int((change.abs() > 0.005).sum())
        value -= cost
        qty = (want / price).fillna(0.0)
        c.filled, c.money = at, want
        mark = T.prices.loc[day + DAY]
        value += float((qty * (mark - price)).fillna(0).sum())
        pay(day, range(2, 25))
        c.daily.append([f"{day:%Y-%m-%d}", value])
    c.qty = qty
    return c
