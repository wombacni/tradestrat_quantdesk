"""Sessions known in advance, and which days precede a fill day.

A weights row dated t is the order for the next session. It is written if that session is number
1, 6, 11 or 16 of its month. Only the calendar is read ahead, never a price.

ETFs: the NYSE calendar from rules (``quantdesk.feeds.calendar``, corrected where its standing
rules apply a holiday before the NYSE kept it, plus the one-off closures). Checked against the
dates of SPY 1993-01-29 to 2026-12-21: identical. It is not valid before 1993 (never checked).

One-off closures are known here in hindsight. This cannot change a row: the number of the next
session is the count of this month's sessions so far plus 1, whatever the next date is, unless the
closure took the rest of the month, which none did.

Futures: the sessions are the dates of the reference calendar (the panel's own dates). After its
last date the NYSE calendar is used.
"""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from quantdesk.feeds import calendar as exchange

from .settings import NyseRules

AHEAD = pd.Timedelta(days=45)  # reaches the next session after any date


def _observed(day: date) -> date:
    """A fixed holiday on a Saturday moves to Friday, on a Sunday to Monday."""
    return day + timedelta(days={5: -1, 6: 1}.get(day.weekday(), 0))


def _third_monday(year: int, month: int) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(0 - first.weekday()) % 7 + 14)


def nyse_holidays(year: int, rules: NyseRules) -> set[date]:
    """Full NYSE closures of ``year``."""
    days = set(exchange.holidays("XNYS", year))
    if year < rules.juneteenth_from:
        days.discard(_observed(date(year, 6, 19)))
    if year < rules.mlk_from:
        days.discard(_third_monday(year, 1))
    return days | {d for d in rules.special_closures if d.year == year}


def nyse_sessions(start: pd.Timestamp, end: pd.Timestamp, rules: NyseRules) -> pd.DatetimeIndex:
    days = pd.bdate_range(start, end)
    closed = set()
    for year in range(start.year, end.year + 1):
        closed |= nyse_holidays(year, rules)
    return days[[d not in closed for d in days.date]]


def calendar_for(days: pd.DatetimeIndex, kind: str, rules: NyseRules) -> pd.DatetimeIndex:
    """All sessions from the month of ``days[0]`` to past ``days[-1]``.

    ``kind`` "etf": NYSE; raises if ``days`` are not exactly the NYSE sessions of their span.
    ``kind`` "futures": ``days`` themselves, then NYSE sessions after the last one.
    """
    after = nyse_sessions(days[-1] + pd.Timedelta(days=1), days[-1] + AHEAD, rules)
    if kind == "futures":
        return days.append(after)
    if kind != "etf":
        raise ValueError(f"kind {kind!r}")
    known = nyse_sessions(days[0].replace(day=1), days[-1], rules)
    inside = known[known >= days[0]]
    if not inside.equals(days):
        extra, absent = days.difference(inside), inside.difference(days)
        raise ValueError(f"the data's dates are not the NYSE sessions: {len(extra)} extra "
                         f"(first {list(extra[:3])}), {len(absent)} missing "
                         f"(first {list(absent[:3])})")
    return known.append(after)


def next_session_numbers(days: pd.DatetimeIndex, calendar: pd.DatetimeIndex) -> np.ndarray:
    """For every day of ``days``: the number, within its month, of the session after it."""
    number = pd.Series(1, index=calendar).groupby(calendar.to_period("M")).cumsum().to_numpy()
    at = calendar.get_indexer(days)
    if (at < 0).any() or (at + 1 >= len(calendar)).any():
        raise ValueError("the calendar must hold every day and one session after the last")
    return number[at + 1]


def fill_row_mask(days: pd.DatetimeIndex, calendar: pd.DatetimeIndex,
                  fill_sessions: tuple[int, ...]) -> np.ndarray:
    """True where the row of that day is an order: the next session is a fill day."""
    return np.isin(next_session_numbers(days, calendar), fill_sessions)
