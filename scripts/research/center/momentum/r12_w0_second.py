"""momentum-r12 workshop, step D: can a leg in share indices or oil fill the other hours?

Thirteen looks and the line stand on the round page, section 4 D, written before the run. Learning
part only, from 2011 on, bp, before cost; signals are known five minutes before the trade.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_lab import FRA, NY, TYO, costs, days, look, window

SYD = "Australia/Sydney"
# zone, opening + 5 minutes, close, close - 35, close - 30, opening - 15
HOME = {
    "JPXJPY": (TYO, "09:05", "15:00", "14:25", "14:30", "08:45"),
    "AUXAUD": (SYD, "10:05", "16:00", "15:25", "15:30", "09:55"),
    "ETXEUR": (FRA, "09:05", "17:30", "16:55", "17:00", "08:45"),
    "BCOUSD": (NY, "09:05", "14:30", "13:55", "14:00", "08:45"),
}
D = days([2011, 2013, 2014, 2016, 2018, 2021])
# the working day before each day (Friday for Monday): days back
BACK = np.where(D.day_of_week == 0, 3, 1)


def from_before(name: str, close: str, clock: str, zone: str) -> pd.Series:
    """Move from the close of the working day before to ``clock`` of the day."""
    monday = window([name], (close, zone, -3), (clock, zone), D)[name]
    other = window([name], (close, zone, -1), (clock, zone), D)[name]
    return other.where(BACK == 1, monday)


def show(what: str, x: pd.Series, cost: float) -> None:
    x = x.dropna()
    late = x[x.index.year > 2013]
    t = x.mean() / x.std() * np.sqrt(len(x))
    joins = t >= 2 and x.mean() > cost
    text = (
        f"{x.mean():.2f} (t {t:.1f}, {len(x)} days), after 2013 {late.mean():.2f} "
        f"(t {late.mean() / late.std() * np.sqrt(len(late)):.1f}), cost {cost:.1f}"
    )
    years = " ".join(f"{y}:{v:.1f}" for y, v in x.groupby(x.index.year).mean().items())
    print(f"{what:<48}{text} {'JOINS' if joins else ''}\n      {years}")
    look("second leg", what, what.split()[0], text + (" joins" if joins else ""))


def main() -> None:
    price = costs().round_trip_bp
    shares = ["JPXJPY", "AUXAUD", "ETXEUR"]
    day = {n: window([n], (HOME[n][1], HOME[n][0]), (HOME[n][2], HOME[n][0]), D)[n] for n in HOME}
    for n in shares:
        show(f"{n} sold by day", -day[n], price[n])
    for n in shares:
        zone, o, c, *_ = HOME[n]
        show(f"{n} bought for the night", from_before(n, c, o, zone), price[n] + 1.0)
    for n in shares:
        zone, _, c, _, _, before = HOME[n]
        show(f"{n} day against the night before",
             -np.sign(from_before(n, c, before, zone)) * day[n], price[n])  # fmt: skip
    for n in HOME:
        zone, _, c, seen, start, _ = HOME[n]
        last = window([n], (start, zone), (c, zone), D)[n]
        show(f"{n} last half hour with the day",
             np.sign(from_before(n, c, seen, zone)) * last, price[n])  # fmt: skip


if __name__ == "__main__":
    main()
