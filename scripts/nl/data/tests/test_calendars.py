"""Offline tests of the calendar parsers and rules; store tests skip when data is absent."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_calendars as b  # noqa: E402
import loaders_calendars as lc  # noqa: E402
from common import dataset_dir  # noqa: E402

NO_CLOSINGS = pd.DataFrame(columns=["date", "kind", "close", "reason", "scheduled", "source"])


def closings(*rows):
    x = pd.DataFrame(rows, columns=["date", "kind", "close", "reason", "scheduled"])
    x["date"], x["source"] = pd.to_datetime(x.date), "test"
    return x


def test_classify_closing_kinds():
    assert b.classify_closing("Hurricane Gloria closed the market.")["kind"] == "closed"
    assert b.classify_closing("2:00 pm closing due to work load.") == {"kind": "early",
                                                                      "close": "14:00"}
    assert b.classify_closing("Closed at 1:00 pm. Day after Thanksgiving.")["close"] == "13:00"
    assert b.classify_closing("Electrical fire delayed opening for an hour.")["kind"] == "late_open"
    assert b.classify_closing("One minute of silent prayer, from 11:00.")["kind"] == "halt"
    assert b.classify_closing("Closed Saturdays.") == {"kind": "closed", "weekdays": [5]}


def test_parse_nyse_list_ranges_saturdays_and_typo_correction():
    text = ("NEW YORK STOCK EXCHANGE SPECIAL CLOSINGS\n"
            "June 1-June 15, 1946 (Sat-Sat) Closed Saturdays.\n"
            "Dec. 12, 1950 (Sat) Saturday before\nChristmas Eve.\n"
            "Nov. 27, 1992 (Fri) Closed at 2:00 pm. Day after Thanksgiving.\n")
    c = b.parse_nyse_closings(text)
    assert c.date.tolist() == [pd.Timestamp(d) for d in
                               ("1946-06-01", "1946-06-08", "1946-06-15", "1950-12-23",
                                "1992-11-27")]
    assert c.iloc[-1].kind == "early" and c.iloc[-1].close == "14:00" and c.scheduled.all()


def test_holiday_rules_weekend_observance_and_history():
    h = b.nyse_holidays
    assert pd.Timestamp("2022-06-20") in h(2022)  # Juneteenth on a Sunday, observed Monday
    assert pd.Timestamp("2021-06-18") not in h(2021)
    assert pd.Timestamp("2021-12-31") not in h(2022) and pd.Timestamp("2021-12-31") not in h(2021)
    assert pd.Timestamp("1953-07-03") not in h(1953)  # Saturday holiday before the 1959 policy
    assert pd.Timestamp("1959-07-03") in h(1959)
    assert pd.Timestamp("1970-05-29") not in h(1970)  # month end: the exchange stayed open
    assert pd.Timestamp("1964-05-29") in h(1964)
    assert pd.Timestamp("1939-11-23") in h(1939) and pd.Timestamp("2024-03-29") in h(2024)


def test_nyse_tables_positions_early_closes_and_unscheduled():
    c = closings(("2024-03-15", "early", "14:00", "Snow", False),
                 ("2024-03-18", "closed", None, "Storm", False))
    s, cl = b.nyse_tables(c, 2024, 2024)
    assert len(s) == 251  # 252 sessions of 2024 less the invented closing
    march = s.loc["2024-03"]
    assert march.index[-1] == pd.Timestamp("2024-03-28") and march.month_end.iloc[-1]
    assert march.sessions_to_month_end.iloc[-1] == 0 and march.session_of_month.iloc[0] == 1
    assert bool(march.quarter_end.iloc[-1]) and s.loc["2024-07-03"].close_time == "13:00"
    assert s.loc["2024-03-15"].close_time == "14:00"
    assert cl.set_index("date").loc["2024-03-18"].known_since == pd.Timestamp("2024-03-18")

    s["early_close"], s["early_scheduled"] = s.early_close.astype(bool), s.early_scheduled
    closes = lc.scheduled_closes(s)
    assert closes.loc["2024-07-03"] == pd.Timestamp("2024-07-03 13:00")
    assert closes.loc["2024-03-15"] == pd.Timestamp("2024-03-15 16:00")  # not known in advance


def test_turn_of_month_offsets():
    s, _ = b.nyse_tables(NO_CLOSINGS, 2024, 2024)
    t = lc.turn_of_month(s, before=2, after=1)
    march = t[t.month == "2024-03"]
    assert march.index.strftime("%m-%d").tolist() == ["03-26", "03-27", "03-28", "04-01"]
    assert march["offset"].tolist() == [-2, -1, 0, 1]


def test_option_and_vix_expiry_rules():
    s, _ = b.nyse_tables(NO_CLOSINGS, 2014, 2026)
    x = b.monthly_option_expiries(s.index, "2014-01", "2025-12").set_index("month")
    assert x.loc["2014-01"].date == pd.Timestamp("2014-01-17")
    assert x.loc["2014-01"].expiration_date == pd.Timestamp("2014-01-18")  # Saturday
    assert x.loc["2015-02"].expiration_date == pd.Timestamp("2015-02-20")
    assert x.loc["2025-04"].date == pd.Timestamp("2025-04-17")  # Good Friday
    assert bool(x.loc["2025-03"].triple_witching) and not x.loc["2025-04"].triple_witching
    assert b.vix_expiry_rule(pd.Period("2025-05"), s.index) == pd.Timestamp("2025-05-21")


def test_fomc_headings_and_statement_regimes():
    assert b.parse_heading("January 31-February 1 Meeting - 2023")["end"] == pd.Timestamp(
        "2023-02-01")
    assert b.parse_heading("March 2 (unscheduled) Meeting - 2020")["kind"] == "unscheduled"
    assert b.regime_time(pd.Timestamp("1999-05-18"), False) == "14:15"
    assert b.regime_time(pd.Timestamp("2012-01-25"), True) == "12:30"
    assert b.regime_time(pd.Timestamp("2013-01-30"), False) == "14:15"
    assert b.regime_time(pd.Timestamp("2013-03-20"), True) == "14:00"


def test_schedule_release_formats():
    old = ("<html><body><p>Release Date: September 29, 1998</p><p>the schedule for its meetings "
           "in 1999:</p><pre>\nFebruary 2-3      August 24\nMarch 30          October 5\n"
           "</pre></body></html>")
    published, days = b.parse_schedule_release(old)
    assert published == pd.Timestamp("1998-09-29")
    assert pd.Timestamp("1999-02-03") in days and pd.Timestamp("1999-08-24") in days
    new = ("<html><body><p>August 09, 2024</p><p>For 2025:</p><p>Tuesday, January 28, and "
           "Wednesday, January 29</p><p>For 2026:</p><p>Tuesday, January 27, and Wednesday, "
           "January 28</p></body></html>")
    assert b.parse_schedule_release(new)[1] == [pd.Timestamp("2025-01-29"),
                                                pd.Timestamp("2026-01-28")]


def test_first_release_skips_periods_of_the_earliest_vintage():
    v = pd.DataFrame({
        "obs_date": pd.to_datetime(["2000-01-01", "2000-01-01", "2000-02-01", "2000-02-01"]),
        "vintage": pd.to_datetime(["2000-02-04", "2000-03-03", "2000-03-03", "2000-04-07"]),
        "value": [100.0, 101.0, 103.0, 104.0]})
    out = b.first_releases(v)
    assert out.obs_date.tolist() == [pd.Timestamp("2000-02-01")]
    assert out.value.iloc[0] == 103.0 and out.prev_value.iloc[0] == 101.0  # same print


def test_parse_omb_rows_split_over_pages():
    text = ("The Employment Situation (Data are for previous month)\n6 3 9 6\n"
            "Consumer Price Index\n(Data are for previous month)\n1 2 3 4 5 6 7 8 9 10 11 12\n"
            "The Employment Situation (Data are for previous month)\n4 8 6 3\n"
            "The Employment Situation (Data are for previous month)\n7 5 2 7\n")
    out = b.parse_omb(text)
    assert out["EMPLOYMENT"] == [6, 3, 9, 6, 4, 8, 6, 3, 7, 5, 2, 7]
    assert out["CPI"] == list(range(1, 13)) and "PPI" not in out


def test_dst_tax_days_elections_and_shutdown_table():
    d = b.dst_transitions(2026, 2026)
    assert d.date.tolist() == [pd.Timestamp("2026-03-08"), pd.Timestamp("2026-11-01")]
    t = b.tax_days(2016, 2021).set_index("year").date
    assert t[2016] == pd.Timestamp("2016-04-18") and t[2018] == pd.Timestamp("2018-04-17")
    assert t[2020] == pd.Timestamp("2020-07-15") and t[2021] == pd.Timestamp("2021-05-17")
    e = b.elections(2024, 2026)
    assert e.date.tolist() == [pd.Timestamp("2024-11-05"), pd.Timestamp("2026-11-03")]
    html = ("<table><tr><td>2014 Full</td><td>September 30, 2013</td><td>16</td>"
            "<td>October 17, 2013</td><td>Yes</td><td>x</td></tr></table>")
    g = b.parse_funding_gaps(html)
    assert g.start.iloc[0] == pd.Timestamp("2013-10-01") and bool(g.shutdown_procedures.iloc[0])


def test_select_events_is_point_in_time():
    rows = [
        b.event_row("FOMC_SCHEDULED", "a", b.ts("2020-03-18", "14:00"), scheduled=True,
                    known_since="2019-05-17", known_basis="x", time_basis="x", source="x",
                    cancelled_on="2020-03-15"),
        b.event_row("GDP_ADVANCE", "b", b.ts("2020-04-29", "08:30"), scheduled=True,
                    known_since="2019-10-31", known_basis="x", time_basis="x", source="x")]
    e = pd.DataFrame(rows, columns=b.EVENT_COLUMNS)
    assert lc.select_events(e).event.tolist() == ["GDP_ADVANCE"]
    assert lc.select_events(e, "FOMC", known_by="2020-03-01").shape[0] == 1  # not yet cancelled
    assert lc.select_events(e, "FOMC", known_by="2020-03-16").empty
    assert lc.select_events(e, "GDP", known_by="2019-10-30").empty
    assert str(e.release_ts.iloc[0].utcoffset()) == "-1 day, 20:00:00"  # daylight time


def test_omb_row_by_position_upright_and_sideways():
    def page(turned):
        rows = []

        def add(text, along, down):  # along = month direction, down = row direction
            x, y = (down, along) if turned else (along, 600 - down)
            rows.append({"page": 0, "x": x, "y": y, "w": 10.0, "h": 10.0, "text": text})

        for i, name in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()):
            add(name, 100 + 40 * i, 50)
        add("Outlays", 20, 100)
        add("31", 100, 100)
        add("3", 180, 100)  # March, first of two dates in one cell
        add("28*", 180, 112)
        add("10", 220, 112)  # part of "10 a.m.", not a date
        add("a.m.", 232, 112)
        add("Domestic", 20, 140)
        add("30", 100, 140)
        return pd.DataFrame(rows)

    for turned in (False, True):
        assert b.omb_row(page(turned), "Outlays", "Domestic") == [(1, 31), (3, 3), (3, 28)]


def test_vix_settlement_moves_for_holidays():
    s, _ = b.nyse_tables(NO_CLOSINGS, 2025, 2027)
    assert b.vix_expiry_rule(pd.Period("2025-03"), s.index) == pd.Timestamp("2025-03-18")
    assert b.vix_expiry_rule(pd.Period("2026-05"), s.index) == pd.Timestamp("2026-05-19")


STORE = dataset_dir("calendars") / "clean" / "events.parquet"


@pytest.mark.skipif(not STORE.exists(), reason="calendar store not built")
def test_store_events_and_calendar():
    e = lc.load_events("FOMC_SCHEDULED", "1981-01-01", "2019-12-31")
    assert (e.groupby(e.index.year).size() == 8).all()
    everything = lc.load_events(include_cancelled=True)
    assert not everything.duplicated(["event", "period", "release_ts"]).any()
    assert (everything.known_since <= everything.index).all()
    assert len(lc.load_nyse_calendar("2024-01-01", "2024-12-31")) == 252
    assert lc.load_first_release("PAYEMS").available.dt.tz is not None
