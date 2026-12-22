"""Entry and exit dates, the rows' dates and the days a position earns, worked out by hand."""

import pytest
from bench import engine

from tests_muni_cef_january import rule
from tests_muni_cef_january.tests import toy

FUNDS = ["SYNA", "SYNB", toy.HEDGE]


def _dates(days, entry, year):
    sessions = rule.sessions_of(days)
    w = next(w for w in rule.windows(sessions, entry) if w.year == year)
    return str(sessions[w.f_in].date()), str(sessions[w.f_out].date())


@pytest.mark.parametrize("year, s_last, s_fifth, f_out", [
    # 31 December 2005 and 2011 and 2016 and 2022 are Saturdays, 2006 and 2017 Sundays
    (2006, "2005-12-30", "2005-12-23", "2006-01-31"),
    (2007, "2006-12-29", "2006-12-22", "2007-01-31"),
    (2012, "2011-12-30", "2011-12-23", "2012-01-31"),
    (2017, "2016-12-30", "2016-12-23", "2017-01-31"),
    (2018, "2017-12-29", "2017-12-22", "2018-01-31"),
    (2023, "2022-12-30", "2022-12-23", "2023-01-31"),
    # ordinary years: 31 December is a session; 24 December is tau-4
    (2008, "2007-12-31", "2007-12-24", "2008-01-31"),
    (2019, "2018-12-31", "2018-12-24", "2019-01-31"),
    # January ends on a weekend
    (2010, "2009-12-31", "2009-12-24", "2010-01-29"),
])
def test_fill_days(year, s_last, s_fifth, f_out):
    days = toy.sessions("2004-01-02", "2024-03-28")
    assert _dates(days, "last_session", year) == (s_last, f_out)
    assert _dates(days, "fifth_last", year) == (s_fifth, f_out)


def test_fifth_last_counts_the_sessions_of_the_data_not_the_planned_ones():
    """A one-off closure inside the data (made up here: 27 December 2018) moves tau-4 back."""
    days = toy.sessions("2017-01-03", "2019-03-29").drop(toy.day("2018-12-27"))
    assert _dates(days, "fifth_last", 2019)[0] == "2018-12-21"


def test_dates_beyond_the_end_of_the_data_come_from_the_planned_calendar():
    days = toy.sessions("2024-01-02", "2026-12-11")
    assert _dates(days, "last_session", 2027) == ("2026-12-31", "2027-01-29")
    assert _dates(days, "fifth_last", 2027) == ("2026-12-24", "2027-01-29")


def test_rows_are_dated_the_session_before_each_fill():
    days = toy.sessions("2006-01-03", "2009-06-30")
    p = toy.panel(toy.flat(days, FUNDS))
    last = rule.signal(p, "all", "last_session", 1.0)
    fifth = rule.signal(p, "all", "fifth_last", 1.0)
    # entry rows at F_in - 1, exit rows (all zero) at F_out - 1
    assert [str(d.date()) for d in last.index] == [
        "2007-12-28", "2008-01-30", "2008-12-30", "2009-01-29"]
    assert [str(d.date()) for d in fifth.index] == [
        "2007-12-21", "2008-01-30", "2008-12-23", "2009-01-29"]
    assert (last.loc["2008-01-30"] == 0).all()
    entry = last.loc["2007-12-28"]
    assert entry["SYNA"] == entry["SYNB"] == 0.5 and entry[toy.HEDGE] == -1.0


@pytest.mark.parametrize("entry, first, last", [
    ("last_session", "2008-01-02", "2008-01-31"),   # fill at 2007-12-31, earns from the next day
    ("fifth_last", "2007-12-26", "2008-01-31"),     # fill at 2007-12-24 (25th is a holiday)
])
def test_days_earned_are_exactly_after_f_in_through_f_out(entry, first, last):
    days = toy.sessions("2006-01-03", "2008-06-30")
    p = toy.panel(toy.flat(days, FUNDS))
    result = engine.run_weights(p, rule.signal(p, "all", entry, 1.0), engine.Costs(15.0),
                                cash="tbill", info=None)
    held = result.held.abs().sum(axis=1)
    held = held[held > 0].index
    assert held.equals(days[(days >= first) & (days <= last)])
