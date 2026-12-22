"""NYSE sessions, session numbers and which days carry an order row."""

from datetime import date

import numpy as np
import pandas as pd
import pytest
from made_up import REAL, nyse_days
from tests_xa_trend import sessions

FILL = REAL.rule.fill_sessions


def test_holiday_rules_follow_the_nyse_history():
    rules = REAL.nyse
    assert date(2022, 6, 20) in sessions.nyse_holidays(2022, rules)
    assert date(2021, 6, 18) not in sessions.nyse_holidays(2021, rules)
    assert date(1998, 1, 19) in sessions.nyse_holidays(1998, rules)
    assert date(1997, 1, 20) not in sessions.nyse_holidays(1997, rules)
    for special in (date(2001, 9, 11), date(2012, 10, 29), date(2025, 1, 9)):
        assert special in sessions.nyse_holidays(special.year, rules)


def test_session_numbers_of_january_2019():
    days = nyse_days("2018-12-03", "2019-01-31")
    calendar = sessions.calendar_for(days, "etf", REAL.nyse)
    numbers = pd.Series(sessions.next_session_numbers(days, calendar), index=days)
    assert numbers["2018-12-31"] == 1          # next session: 2 January
    assert numbers["2019-01-02"] == 2          # next session: 3 January
    assert numbers["2019-01-18"] == 14         # 21 January is a holiday, next is the 22nd
    assert numbers["2019-01-30"] == 21
    assert numbers["2019-01-31"] == 1          # next session: 1 February, known in advance
    rows = days[sessions.fill_row_mask(days, calendar, FILL)]
    january = rows[rows >= "2018-12-31"]
    # fills on sessions 1, 6, 11, 16 = 2, 9, 16, 24 January and 1 February
    assert list(january.strftime("%m-%d")) == ["12-31", "01-08", "01-15", "01-23", "01-31"]


def test_the_row_is_written_when_the_day_before_the_fill_is_the_last_one():
    days = nyse_days("2018-12-03", "2019-01-08")
    calendar = sessions.calendar_for(days, "etf", REAL.nyse)
    assert sessions.fill_row_mask(days, calendar, FILL)[-1]


def test_dates_that_are_not_the_nyse_sessions_are_refused():
    days = nyse_days("2019-01-02", "2019-02-28")
    with pytest.raises(ValueError, match="1 missing"):
        sessions.calendar_for(days.delete(5), "etf", REAL.nyse)
    with pytest.raises(ValueError, match="1 extra"):
        sessions.calendar_for(days.union(pd.DatetimeIndex(["2019-01-21"])), "etf", REAL.nyse)


def test_futures_sessions_are_the_reference_days_then_nyse_days():
    reference = pd.bdate_range("2019-01-02", "2019-01-21")  # holds 21 January, a NYSE holiday
    calendar = sessions.calendar_for(reference, "futures", REAL.nyse)
    assert calendar[: len(reference)].equals(reference)
    assert calendar[len(reference)] == pd.Timestamp("2019-01-22")
    numbers = sessions.next_session_numbers(reference, calendar)
    assert np.array_equal(numbers[-3:], [13, 14, 15])
