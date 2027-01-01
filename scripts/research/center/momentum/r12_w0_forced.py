"""momentum-r12 workshop, step C: on which days is more at stake before the 14:15 reference rate?
Twenty-eight looks, reasons and line stand on the round page, section 4 C, written before the run.
Euro and franc SOLD against the dollar, bp, before cost; learning part only. Every condition is
known before the position is opened.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

sys.path.insert(0, str(Path(__file__).parent))
from r12_lab import FRA, NY, against_dollar, days, look, window
from r12_w0_break import lead

PAIR = ["EURUSD", "USDCHF"]
LATE = [2014, 2016, 2018, 2021]
COST = 0.9


def sold(names: list[str], a: tuple, b: tuple) -> pd.Series:
    return -against_dollar(window(names, a, b, days())).mean(axis=1, skipna=False)


def stats(x: pd.Series) -> str:
    x = x.dropna()
    if len(x) < 10:
        return f"- ({len(x)})"
    return f"{x.mean():6.2f} (t {x.mean() / x.std() * np.sqrt(len(x)):4.1f}, {len(x):4d})"


def gap(a: pd.Series, b: pd.Series) -> str:
    a, b = a.dropna(), b.dropna()
    d = a.mean() - b.mean()
    return f"{d:.2f} (t {d / np.sqrt(a.var() / len(a) + b.var() / len(b)):.1f})"


def show(what: str, x: pd.Series, yes: pd.Series, no: pd.Series, forms: int) -> None:
    """``yes`` is the side expected to be stronger."""
    late = x.index.year.isin(LATE)
    a, b = x.where(yes), x.where(no)
    years = x.notna().sum() / 250
    print(f"\n{what}")
    print(f"   expected side  all {stats(a)} | after 2013 {stats(a[late])}")
    print(f"   other side     all {stats(b)} | after 2013 {stats(b[late])}")
    print(f"   difference     all {gap(a, b)} | after 2013 {gap(a[late], b[late])}")
    print(f"   a year after cost: expected side only {(a - COST).sum() / years / 100:.2f}%, "
          f"every day {(x - COST).sum() / years / 100:.2f}%")  # fmt: skip
    look("forced days", what, "EUR CHF against the dollar", f"difference all {gap(a, b)}, "
         f"after 2013 {gap(a[late], b[late])}", forms)  # fmt: skip


def main() -> None:
    d = days()
    wide = sold(PAIR, ("08:00", FRA), ("14:15", FRA))
    tight = sold(PAIR, ("11:00", FRA), ("14:15", FRA))
    for n in ("AUDUSD", "USDCAD"):
        x = sold([n], ("11:00", FRA), ("14:15", FRA))
        text = f"all {stats(x)} | after 2013 {stats(x[x.index.year.isin(LATE)])}"
        print(f"{n} 11:00 to 14:15: {text}")
        look("forced days", f"{n} 11:00 to 14:15", n, text)

    month = pd.Series(d.to_period("M"), index=d)
    last = month != month.shift(-1)
    quarter = last & d.month.isin([3, 6, 9, 12])
    both = {"8:00": wide, "11:00": tight}
    for k, x in both.items():
        show(f"last business day of the month, from {k}", x, last, ~last, 1)
        show(f"last business day of the quarter, from {k}", x, quarter, ~quarter, 1)
    by = pd.DataFrame({k: stats(tight[d.day_of_week == k]) for k in range(5)}, index=["11:00"])
    print("\nMonday to Friday, from 11:00\n" + by.to_string())
    look("forced days", "weekday, from 11:00", "EUR CHF", str(by.iloc[0].tolist()), 5)

    swing = wide.abs().rolling(20, min_periods=15).mean().shift(1)
    # thirds by the marks seen so far only
    low = swing.expanding(60).quantile(1 / 3).shift(1)
    high = swing.expanding(60).quantile(2 / 3).shift(1)
    for k, x in both.items():
        show(f"usual swing high against low, from {k}", x, swing > high, swing < low, 2)
    night = -sold(PAIR, ("19:00", NY, -1), ("08:00", FRA))
    show("rose over night against fell, from 8:00", wide, night > 0, night < 0, 2)
    early = sold(PAIR, ("08:00", FRA), ("11:00", FRA))
    show("fell 8:00 to 11:00 against rose, from 11:00", tight, early > 0, early < 0, 2)
    shares = window(["ETXEUR"], ("17:30", FRA, -2), ("17:30", FRA, -1))["ETXEUR"]
    show("Euro Stoxx up the day before against down", tight, shares > 0, shares < 0, 2)
    tech = window(["NSXUSD"], ("16:00", NY, -2), ("16:00", NY, -1))["NSXUSD"]
    show("Nasdaq down the day before against up", tight, tech < 0, tech > 0, 2)
    above = -lead(d)[PAIR].mean(axis=1)
    show("America's rate above Europe's against below", tight, above > 0, above < 0, 2)
    off = pd.Series(
        d.isin(USFederalHolidayCalendar().holidays("2000-01-01", "2021-12-31")), index=d
    )
    show("no holiday in America against holiday", tight, ~off, off, 1)
    turn = -sold(PAIR, ("14:15", FRA), ("16:45", FRA))
    big = tight > tight.expanding(60).quantile(2 / 3).shift(1)
    show("turn after the rate, after a large fall against other days", turn, big, ~big, 2)


if __name__ == "__main__":
    main()
