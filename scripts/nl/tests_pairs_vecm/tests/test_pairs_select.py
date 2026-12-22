"""Refresh days and eligibility on made-up arrays."""

import numpy as np
import pandas as pd
from tests_mom_div import nyse_calendar
from tests_pairs_vecm import data, select_pairs


def test_refresh_rows_are_the_first_session_of_a_month():
    days = pd.DatetimeIndex(["2004-01-29", "2004-01-30", "2004-02-02", "2004-02-03",
                             "2004-03-01", "2004-03-02"])
    assert list(select_pairs.refresh_rows(days)) == [2, 4]


def made_up(n_days: int = 300, names: int = 8) -> select_pairs.Stocks:
    days = pd.bdate_range("2004-01-01", periods=n_days)
    size = (n_days, names)
    return select_pairs.Stocks(
        days=days, names=np.array([f"SYN{k}" for k in range(names)]),
        close=np.full(size, 20.0), raw=np.full(size, 20.0), dollar=np.full(size, 3e7),
        member=np.ones(size, dtype=bool),
        sector=np.array(["a", "a", "a", "a", "b", "b", "a", ""][:names]))


def test_eligible_uses_data_through_the_day_before():
    s, f = made_up(), 280
    s.member[f - 1, 0] = False                # not a member on F-1
    s.raw[f - 1, 1] = 5.0                     # not above 5
    s.close[f - 252, 2] = np.nan              # first day of the window
    s.close[f - 253, 3] = np.nan              # one day before the window: does not matter
    s.dollar[f - 60, 4] = np.nan              # 60 values needed
    s.dollar[f - 60 : f, 5] = 2e7             # not above 20M
    s.member[f, 6] = s.raw[f, 6] = 0          # the fill day itself is not looked at
    assert list(select_pairs.eligible(s, f)) == [3, 6]          # 7 has no sector
    assert not len(select_pairs.eligible(s, 251))


def test_pairs_only_within_a_sector_and_x_first_in_the_alphabet():
    s = made_up()
    groups = select_pairs.sector_groups(s, np.array([0, 1, 4, 5, 6]))
    assert {k: list(v) for k, v in groups.items()} == {"a": [0, 1, 6], "b": [4, 5]}
    assert select_pairs.all_pairs(3).tolist() == [[0, 1], [0, 2], [1, 2]]


def test_eligibility_of_the_fund_rule():
    s, f = made_up(), 280
    s.raw[:] = 1.0                                   # no price filter
    s.dollar[:] = 6e6                                # above 5M
    s.close[f - 253, 0] = np.nan                     # 253 closes needed
    s.close[f - 254, 1] = np.nan
    s.dollar[f - 63, 2] = np.nan                     # 63 values needed
    s.dollar[f - 63 : f, 3] = 5e6
    assert list(select_pairs.eligible(s, f, select_pairs.fund_rule())) == [1, 4, 5, 6]


def test_each_name_at_most_twice_and_at_most_so_many_pairs():
    ranked = [{"x": x, "y": y} for x, y in
              ["AB", "AC", "AD", "BC", "BD", "CD", "EF", "GH"]]
    got = [p["x"] + p["y"] for p in select_pairs.capped(ranked, 20, 2)]
    # A is used up after AB and AC (AD is skipped); BC fills B and C; D is then only in BD, CD:
    # both hold a used-up name
    assert got == ["AB", "AC", "BC", "EF", "GH"]
    assert [p["x"] + p["y"] for p in select_pairs.capped(ranked, 2, 2)] == ["AB", "AC"]


def test_cohorts_start_on_the_first_session_and_end_before_the_sixth_refresh_after():
    days = nyse_calendar.planned_sessions("2004-01-01", "2016-12-30")
    cohorts = select_pairs.cohort_rows(days, "2005-01-03")
    firsts = [days[f] if f < len(days) else None for f, _ in cohorts]
    assert str(firsts[0].date()) == "2004-08-02" and str(firsts[5].date()) == "2005-01-03"
    f, last = cohorts[0]
    assert str(days[last].date()) == "2005-01-31"      # refresh six months later: 1 Feb 2005
    assert days[last + 1] == days[cohorts[6][0]]
    # the data ends on the last session of a year: the next planned session is a refresh day,
    # the cohort of July 2016 ends there and the younger ones stay open
    by_start = {str(days[f].date()): last for f, last in cohorts if f < len(days)}
    assert by_start["2016-07-01"] == len(days) - 1
    assert by_start["2016-08-01"] is None and by_start["2016-12-01"] is None
    assert cohorts[-1][0] == len(days)                 # 3 January 2017, not in the data
    assert str(select_pairs.extended_days(days)[cohorts[-1][0]].date()) == "2017-01-03"


def test_a_month_end_is_not_read_from_the_rows_that_follow():
    days = nyse_calendar.planned_sessions("2004-01-01", "2005-06-30")
    whole = select_pairs.cohort_rows(days, "2004-08-02")
    for cut in ("2005-01-31", "2005-01-28", "2005-02-01"):
        short = days[: days.searchsorted(pd.Timestamp(cut)) + 1]
        for (f, last), (g, other) in zip(select_pairs.cohort_rows(short, "2004-08-02"), whole,
                                         strict=False):
            assert f == g
            assert last == other or (last is None and other > len(short) - 1)


def test_same_company_and_the_open_bad_days(monkeypatch):
    names = pd.Series({"SYNA": "ALPHA", "SYNB": "ALPHA", "SYNC": "BETA"})
    assert data.same_company("SYNA", "SYNB", names)
    assert not data.same_company("SYNA", "SYNC", names)
    assert data.same_company("DISCK", "DISCA", names)
    days = pd.bdate_range("2004-01-01", periods=10)
    ranges = pd.DataFrame({"ticker": ["SYNA", "SYNB"], "start": [days[1], days[5]],
                           "end": [days[3], days[5]]})
    monkeypatch.setattr(data.audit, "bad_price_ranges", lambda action: ranges)
    monkeypatch.setattr(data.stockpanel, "load_corrections",
                        lambda: {"SYNB": [{"date": days[5]}]})
    bad = data.open_bad_days(days)
    assert list(bad) == ["SYNA"] and list(bad["SYNA"]) == list(days[1:4])
