"""Sessions known in advance, and which days precede a fill day.

A weights row dated d is the order for the next session. It is written if that session is number
1, 6, 11 or 16 of its month. Only a calendar is read ahead, never a price.

ETFs: the planned NYSE calendar (holiday rules of ``quantdesk.feeds.calendar``, corrected where its
standing rules apply a holiday before the NYSE kept it, plus the announced days of mourning). A
closure that was not announced (2001-09-11..14, 2012-10-29..30) stays a planned session: an order
for it fills at the next open session's close (CLARIFICATIONS C5.9, C8.3; none of them holds a
fill day after 2001).

Futures: the sessions are the dates of the reference calendar (the panel's own dates, CLARIFICATIONS
C7.10); after its last date the planned NYSE calendar is used.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quantdesk.feeds import calendar as exchange

ROOT = Path(__file__).resolve().parents[3]
RULES = yaml.safe_load((ROOT / "config" / "research" / "xs_premia.yaml").read_text())["calendar"]
AHEAD = pd.Timedelta(days=45)  # reaches the next session after any date


def _observed(day: date) -> date:
    """A fixed holiday on a Saturday moves to Friday, on a Sunday to Monday."""
    return day + timedelta(days={5: -1, 6: 1}.get(day.weekday(), 0))


def _third_monday(year: int, month: int) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(0 - first.weekday()) % 7 + 14)


def nyse_holidays(year: int) -> set[date]:
    """Planned full closures of ``year``."""
    days = set(exchange.holidays("XNYS", year))
    if year < RULES["juneteenth_from"]:
        days.discard(_observed(date(year, 6, 19)))
    if year < RULES["mlk_from"]:
        days.discard(_third_monday(year, 1))
    return days | {d for d in RULES["announced_closures"] if d.year == year}


def planned_sessions(start, end) -> pd.DatetimeIndex:
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    days = pd.bdate_range(start, end)
    closed = set()
    for year in range(start.year, end.year + 1):
        closed |= nyse_holidays(year)
    return days[[d not in closed for d in days.date]]


def unplanned_closures() -> pd.DatetimeIndex:
    return pd.DatetimeIndex(RULES["unplanned_closures"])


def etf_calendar(days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Planned sessions from the month of ``days[0]`` to past ``days[-1]``; raises if a date of the
    data is not one of them."""
    out = planned_sessions(days[0].replace(day=1), days[-1] + AHEAD)
    extra = days.difference(out)
    if len(extra):
        raise ValueError(f"{len(extra)} date(s) of the data are not NYSE sessions, first "
                         f"{extra[0].date()}")
    return out


def futures_calendar(days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """``days`` themselves, then planned NYSE sessions after the last one."""
    after = planned_sessions(days[-1] + pd.Timedelta(days=1), days[-1] + AHEAD)
    return days.append(after)


def next_session_numbers(days: pd.DatetimeIndex, calendar: pd.DatetimeIndex) -> np.ndarray:
    """For each day of ``days``: the number, within its month, of the first session of
    ``calendar`` after it."""
    month = calendar.year * 12 + calendar.month
    number = pd.Series(1, index=calendar).groupby(month).cumsum().to_numpy()
    after = calendar.searchsorted(days, side="right")
    if len(days) and after.max() >= len(calendar):
        raise ValueError("the calendar ends before the last day's next session")
    return number[after]


def fill_rows(days: pd.DatetimeIndex, calendar: pd.DatetimeIndex, fill_sessions) -> np.ndarray:
    """Mask of the row dates: the next session after the day is a fill day."""
    return np.isin(next_session_numbers(days, calendar), list(fill_sessions))
