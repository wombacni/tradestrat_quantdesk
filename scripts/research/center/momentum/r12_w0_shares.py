"""momentum-r12 workshop, step E: do share indices abroad fall by day, and is Brent's last half hour
its own? Eleven looks and the line stand on the round page, section 4 E, written before the run.
Learning part only, 2011 on, bp, before cost.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_lab import NY, against_dollar, look, window
from r12_w0_second import HOME, D, from_before

SHARES = ["JPXJPY", "AUXAUD", "ETXEUR"]


def moved(clock: str, minutes: int) -> str:
    return str(pd.Timedelta(clock + ":00") + pd.Timedelta(minutes=minutes))[7:12]


def day(
    name: str, start: int = 0, end: int = 0, a: str | None = None, b: str | None = None
) -> pd.Series:
    zone, o, c, *_ = HOME[name]
    return -window([name], (moved(a or o, start), zone), (moved(b or c, end), zone), D)[name]


def show(number: str, what: str, x: pd.Series) -> None:
    x = x.dropna()
    late = x[x.index.year > 2013]
    t, u = (y.mean() / y.std() * np.sqrt(len(y)) for y in (x, late))
    text = f"{x.mean():.2f} (t {t:.1f}, {len(x)} days), after 2013 {late.mean():.2f} (t {u:.1f})"
    print(f"{number:>3} {what:<46}{text}, swing {x.std():.0f}")
    look("fall by day", what, "JPX AUX ETX" if "Brent" not in what else "BCO", text)


def main() -> None:
    each = pd.DataFrame({n: day(n) for n in SHARES})
    pool = each.mean(axis=1)
    show("1", "three together, sold by day", pool)
    night = pd.DataFrame({n: from_before(n, HOME[n][2], HOME[n][1], HOME[n][0]) for n in SHARES})
    show("2", "three together, bought for the night", night.mean(axis=1))
    low, high = pool.quantile([0.01, 0.99])
    show("3", "sold by day, best and worst hundredth out", pool.where(pool.between(low, high)))
    grid = [
        pd.DataFrame({n: day(n, s, e) for n in SHARES}).mean(axis=1)
        for s in (0, 15, 30, 45, 60)
        for e in (-60, -45, -30, -15, 0)
    ]
    show(
        "4",
        "average of 25 neighbouring windows",
        pd.concat(grid, axis=1).mean(axis=1, skipna=False),
    )
    half = {"JPXJPY": "12:00", "AUXAUD": "13:00", "ETXEUR": "13:15"}
    show(
        "5",
        "first half of the day",
        pd.DataFrame({n: day(n, b=half[n]) for n in SHARES}).mean(axis=1),
    )
    show(
        "6",
        "second half of the day",
        pd.DataFrame({n: day(n, a=half[n]) for n in SHARES}).mean(axis=1),
    )
    money = {}
    for index, pair in (("JPXJPY", "USDJPY"), ("AUXAUD", "AUDUSD"), ("ETXEUR", "EURUSD")):
        zone, o, c, *_ = HOME[index]
        money[pair] = -against_dollar(window([pair], (o, zone), (c, zone), D))[pair]
    show("7", "their currencies sold in the same hours", pd.DataFrame(money).mean(axis=1))
    place = pd.Series(D.day, index=D)
    left = D.days_in_month - D.day
    show("8", "without the turn of the month", pool.where((place > 3).to_numpy() & (left > 3)))
    for number, start in (("-", "14:00"), ("9", "13:00"), ("10", "13:30"), ("11", "14:30")):
        so_far = from_before("BCOUSD", "14:30", moved(start, -5), NY)
        run = window(["BCOUSD"], (start, NY), (moved(start, 30), NY), D)["BCOUSD"]
        what = f"Brent with the day, half hour from {start}"
        if number == "-":
            print(f"    {what}: known, {(np.sign(so_far) * run).mean():.2f}")
        else:
            show(number, what, np.sign(so_far) * run)


if __name__ == "__main__":
    main()
