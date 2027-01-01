"""Tests of events_flow-r11 on invented prices laid on the real calendar. No market data is read."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import r11_bars
from r11_calendar import calendar, holidays
from r11_look import beside, extra, judge

CAL = calendar(2000, 2014)


def invented(
    pay: float,
    other: float,
    friday: float = 0.0,
    swing: float = 25.0,
    seed: int = 1,
    turn: float = 1.0,
) -> pd.Series:
    """Prices at the four moments of the plan: the move from 3:00 to 9:55 is put in by hand."""
    rng = np.random.default_rng(seed)
    days = CAL.index
    into = (
        np.where(CAL.pay, pay, other)
        + friday * (days.day_of_week == 4)
        + rng.normal(0, swing, len(days))
    )
    parts = []
    for clock, size in (("02:59", 0 * into), ("07:29", into / 2), ("09:54", into), ("11:59", into)):
        size = size + rng.normal(0, 0.01, len(days))
        parts.append(
            pd.Series(100 * np.exp(turn * size / 1e4), index=days + pd.Timedelta(clock + ":00"))
        )
    return pd.concat(parts).sort_index()


def test_finds_what_was_put_in():
    got = extra(
        pd.Series(
            np.where(CAL.pay, 4.0, 1.0) + np.random.default_rng(3).normal(0, 0.01, len(CAL)),
            index=CAL.index,
        ),
        CAL.pay,
    )
    assert got["extra"] == pytest.approx(3.0, abs=0.01)
    assert got["payment mean"] == pytest.approx(4.0, abs=0.01)
    assert got["left out"] == 0


def test_fridays_do_not_pass_for_payment_days():
    values = [
        extra(r, CAL.pay)["extra"]
        for r in (
            pd.Series(
                5.0 * (CAL.index.day_of_week == 4)
                + np.random.default_rng(k).normal(0, 20, len(CAL)),
                index=CAL.index,
            )
            for k in range(40)
        )
    ]
    assert abs(np.mean(values)) < 0.5


def test_the_lines_say_yes_and_no():
    flat = {"EURUSD": invented(0, 0, seed=5, turn=-1), "GBPUSD": invented(0, 0, seed=6, turn=-1)}
    strong = judge({"USDJPY": invented(8, 0), **flat}, CAL)
    assert strong["holds"]
    assert not judge({"USDJPY": invented(0, 0, seed=7), **flat}, CAL)["holds"]
    falls = judge({"USDJPY": invented(0, -8), **flat}, CAL)
    assert falls["lines"]["1"] and not falls["lines"]["3"]
    same = {"EURUSD": invented(12, 0, seed=8, turn=-1), "GBPUSD": invented(12, 0, seed=9, turn=-1)}
    assert not judge({"USDJPY": invented(8, 0), **same}, CAL)["lines"]["6"]
    assert beside({"USDJPY": invented(8, 0)}, CAL)["C"]["payment mean"] == pytest.approx(
        0, abs=0.01
    )


def test_calendar():
    assert CAL.pay[pd.Timestamp("2011-03-18")] and CAL.moved[pd.Timestamp("2011-03-18")]
    assert not CAL.pay.get(pd.Timestamp("2011-03-21"), False)
    assert pd.Timestamp("2009-09-22") in holidays(2009)  # the day between two holidays
    assert pd.Timestamp("2012-12-31") not in CAL.index and pd.Timestamp("2013-01-04") in CAL.index
    assert CAL.pay[pd.Timestamp("2014-02-20")] and not CAL.pay[pd.Timestamp("2014-02-28")]


def test_price_is_never_from_later_and_never_old():
    s = pd.Series([1.0, 2.0], index=pd.to_datetime(["2010-07-15 09:55", "2010-07-15 09:56"]))
    ask = pd.DatetimeIndex(
        ["2010-07-15 09:55", "2010-07-15 10:01", "2010-07-15 10:02", "2010-07-15 09:54"]
    )
    got = r11_bars.price_at(s, ask)
    assert got[0] == 1.0 and got[1] == 2.0 and np.isnan(got[2]) and np.isnan(got[3])


def test_closed_years_are_refused():
    with pytest.raises(ValueError):
        r11_bars.read_year("USDJPY", 2022)


def test_ticks_give_the_spread_at_the_right_minute():
    import r11_ticks

    data = b"20140710 135930000,100.000,100.010,0\n20140710 205430000,101.000,101.030,0\n"
    got = r11_ticks.spreads(r11_ticks.parse(data), CAL["2014-07-11":"2014-07-11"])
    assert got["3:00"].iloc[0] == pytest.approx(1.0, abs=0.001)
    assert got["9:55"].iloc[0] == pytest.approx(2.97, abs=0.01)
    assert len(r11_ticks.months()) == 12
