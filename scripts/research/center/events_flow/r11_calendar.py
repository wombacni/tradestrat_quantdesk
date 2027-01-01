"""events_flow-r11: Japanese working days and payment days, 1999 to 2021, without a price.

Holidays are written from the law as it stood beforehand; the working days of the Ministry of
Finance's bond table (``ext/jgb_mof``) are the check, never the source.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

LAST = pd.Timestamp("2021-12-31")
PAY_DAYS = (5, 10, 15, 20, 25, 30)


def _monday(year: int, month: int, nth: int) -> pd.Timestamp:
    first = pd.Timestamp(year, month, 1)
    return first + pd.Timedelta(days=(7 - first.weekday()) % 7 + 7 * (nth - 1))


def _equinox(year: int, spring: bool) -> int:
    base = 20.8431 if spring else 23.2488
    return int(base + 0.242194 * (year - 1980) - (year - 1980) // 4)


def holidays(year: int) -> set[pd.Timestamp]:
    """National holidays of one year (1999 to 2021) with the days moved by the law."""

    def day(month: int, number: int) -> pd.Timestamp:
        return pd.Timestamp(year, month, number)

    out = {day(1, 1), day(2, 11), day(4, 29), day(5, 3), day(5, 5), day(11, 3), day(11, 23)}
    out.add(day(3, _equinox(year, True)))
    out.add(day(9, _equinox(year, False)))
    out.add(_monday(year, 1, 2) if year >= 2000 else day(1, 15))
    if year <= 2018:
        out.add(day(12, 23))
    if year >= 2020:
        out.add(day(2, 23))
    if year >= 2007:
        out.add(day(5, 4))
    if year == 2020:
        out |= {day(7, 23), day(7, 24), day(8, 10)}
    elif year == 2021:
        out |= {day(7, 22), day(7, 23), day(8, 8)}
    else:
        out.add(_monday(year, 7, 3) if year >= 2003 else day(7, 20))
        out.add(_monday(year, 10, 2) if year >= 2000 else day(10, 10))
        if year >= 2016:
            out.add(day(8, 11))
    out.add(_monday(year, 9, 3) if year >= 2003 else day(9, 15))
    if year == 2019:
        out |= {day(5, 1), day(10, 22)}
    base = set(out)
    for holiday in sorted(base):  # a holiday on a Sunday moves to the next day that is none
        if holiday.weekday() == 6:
            moved = holiday + pd.Timedelta(days=1)
            while moved in base and year >= 2007:
                moved += pd.Timedelta(days=1)
            out.add(moved)
    span = pd.date_range(day(1, 1), day(12, 31))
    for one in span[1:-1]:  # a working day between two holidays is a holiday
        before, after = one - pd.Timedelta(days=1), one + pd.Timedelta(days=1)
        if one not in out and before in base and after in base and one.weekday() != 6:
            out.add(one)
    return out


def bank_closed(year: int) -> set[pd.Timestamp]:
    extra = {pd.Timestamp(year, 1, 2), pd.Timestamp(year, 1, 3), pd.Timestamp(year, 12, 31)}
    return holidays(year) | extra


def working_days(first: int = 1999, last: int = 2021) -> pd.DatetimeIndex:
    days = pd.bdate_range(f"{first}-01-01", f"{last}-12-31")
    closed = set().union(*(bank_closed(y) for y in range(first, last + 1)))
    return pd.DatetimeIndex([d for d in days if d not in closed])


def calendar(first: int = 2000, last: int = 2021) -> pd.DataFrame:
    """One row a Japanese working day: payment day, date moved, last of the month."""
    work = working_days(first - 1, last)
    table = pd.DataFrame(index=work)
    table["pay"] = False
    table["moved"] = False
    for month in pd.period_range(f"{first}-01", f"{last}-12", freq="M"):
        for number in PAY_DAYS:
            if number > month.days_in_month:
                continue  # no 30th in February
            due = pd.Timestamp(month.year, month.month, number)
            paid = work[work <= due][-1]
            table.loc[paid, "pay"] = True
            if paid != due:
                table.loc[paid, "moved"] = True
    table["month_end"] = (
        pd.Series(work, index=work).groupby(work.to_period("M")).transform("max") == work
    )
    table = table[table.index.year >= first]
    table["next_to_pay"] = ~table.pay & (
        table.pay.shift(1, fill_value=False) | table.pay.shift(-1, fill_value=False)
    )
    return table


def check_against_store() -> tuple[list, list]:
    path = Path(os.environ["QUANTDESK_STORE"]) / "ext" / "jgb_mof" / "clean" / "curve.parquet"
    dates = pd.read_parquet(path, columns=["date"]).date.drop_duplicates()
    official = pd.DatetimeIndex(dates[(dates >= "2000-01-01") & (dates <= LAST)])
    mine = working_days(2000, 2021)
    return list(mine.difference(official)), list(official.difference(mine))


if __name__ == "__main__":
    print("check against the ministry (only mine, only theirs):", *check_against_store())
    cal = calendar()
    early = cal[cal.index.year <= 2014]
    by = (
        cal.groupby(cal.index.year)[["pay", "moved", "month_end"]]
        .sum()
        .assign(days=cal.groupby(cal.index.year).size())
    )
    print(by.to_string())
    print(
        "weekday of payment days to 2014",
        early[early.pay].index.weekday.value_counts().sort_index().to_dict(),
    )
    print(
        "weekday of other days to 2014",
        early[~early.pay].index.weekday.value_counts().sort_index().to_dict(),
    )
    both = early.pay & early.month_end
    print("month ends to 2014", int(early.month_end.sum()), "of them payment days", int(both.sum()))
