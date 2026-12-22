"""The planned NYSE calendar: which days a trader knew in advance would be sessions.

A signal must give the same past rows whether or not the data goes on, so "is today the last
session of the month?" cannot be answered from the rows that follow. This module answers it from
the exchange's holiday rules plus the one-off closures that were announced beforehand. Closures
that nobody could foresee (11 to 14 September 2001, Hurricane Sandy 29 and 30 October 2012) are
left in the calendar on purpose.

Sessions in the past are still counted from the price rows (see ``mom_signal.fill_schedule``).
"""

from __future__ import annotations

from datetime import date, timedelta
from functools import cache

import pandas as pd

#: one-off closures known before the day: (closed day, announced)
ANNOUNCED_CLOSURES = {
    date(2004, 6, 11): date(2004, 6, 7),    # mourning for President Reagan
    date(2007, 1, 2): date(2006, 12, 28),   # mourning for President Ford
    date(2018, 12, 5): date(2018, 12, 1),   # mourning for President G. H. W. Bush
    date(2025, 1, 9): date(2024, 12, 30),   # mourning for President Carter
}


def _easter(year: int) -> date:
    """Gregorian Easter Sunday (anonymous Gregorian algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    j = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * j) // 451
    month, day = divmod(h + j - 7 * m + 114, 31)
    return date(year, month, day + 1)


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def _last_weekday_of(year: int, month: int, weekday: int) -> date:
    end = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
    return end - timedelta(days=(end.weekday() - weekday) % 7)


def _observed(day: date) -> date:
    """Saturday holidays move to Friday, Sunday holidays to Monday."""
    if day.weekday() == 5:
        return day - timedelta(days=1)
    if day.weekday() == 6:
        return day + timedelta(days=1)
    return day


@cache
def holidays(year: int) -> frozenset[date]:
    """Full-day NYSE holidays of ``year`` as planned (1998 on)."""
    out = {_nth_weekday(year, 1, 0, 3),            # Martin Luther King
           _nth_weekday(year, 2, 0, 3),            # Washington's birthday
           _easter(year) - timedelta(days=2),      # Good Friday
           _last_weekday_of(year, 5, 0),           # Memorial Day
           _observed(date(year, 7, 4)),
           _nth_weekday(year, 9, 0, 1),            # Labor Day
           _nth_weekday(year, 11, 3, 4),           # Thanksgiving
           _observed(date(year, 12, 25))}
    if year >= 2022:
        out.add(_observed(date(year, 6, 19)))
    new_year = date(year, 1, 1)
    if new_year.weekday() != 5:  # a Saturday 1 January is not observed on 31 December
        out.add(_observed(new_year))
    return frozenset(out)


def is_planned_session(day) -> bool:
    d = pd.Timestamp(day).date()
    return d.weekday() < 5 and d not in holidays(d.year) and d not in ANNOUNCED_CLOSURES


def next_session(day) -> pd.Timestamp:
    """The first planned session after ``day``."""
    d = pd.Timestamp(day).date() + timedelta(days=1)
    while not is_planned_session(d):
        d += timedelta(days=1)
    return pd.Timestamp(d)


def planned_sessions(start, end) -> pd.DatetimeIndex:
    """All planned sessions from ``start`` to ``end`` (both included)."""
    days = pd.date_range(pd.Timestamp(start), pd.Timestamp(end), freq="D")
    return pd.DatetimeIndex([d for d in days if is_planned_session(d)])


def rest_of_month(day) -> pd.DatetimeIndex:
    """Planned sessions after ``day`` in the same calendar month."""
    d = pd.Timestamp(day)
    return planned_sessions(d + pd.Timedelta(days=1), d + pd.offsets.MonthEnd(0))


def last_session_of_month(day) -> pd.Timestamp:
    """tau(m): the last planned session of the month of ``day``."""
    d = pd.Timestamp(day)
    start = d.replace(day=1)
    return planned_sessions(start, start + pd.offsets.MonthEnd(0))[-1]
