"""earn_react_intraday on made-up bars: fills, identity, the difference, the look-ahead probe and
the registry rows against the engine's rules for the locked panel. No real data."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402
from bench import engine, prereg  # noqa: E402

from tests_earn_react_intraday import data, report, rule  # noqa: E402

DAY0, DAY1 = pd.Timestamp("2019-03-04"), pd.Timestamp("2019-03-05")
MINUTE = np.arange(9 * 60 + 30, 16 * 60)
CLOSE = np.linspace(100.0, 103.0, len(MINUTE))


def test_fill_takes_the_bar_at_the_time_or_the_next_one():
    f = rule.fill(MINUTE, CLOSE, "09:35", 960)
    assert (f["minute"], f["price"], f["delay"]) == (575, CLOSE[5], 0.0)
    gap = (MINUTE < 575) | (MINUTE > 590)
    f = rule.fill(MINUTE[gap], CLOSE[gap], "09:35", 960)
    assert (f["minute"], f["delay"], f["fallback"]) == (591, 16.0, False)
    assert rule.fill(MINUTE[:0], CLOSE[:0], "09:35", 960) is None


def test_no_print_before_the_last_minute_is_the_parents_fill():
    keep = (MINUTE < 600) | (MINUTE == 959)
    f = rule.fill(MINUTE[keep], CLOSE[keep], "12:00", 960)
    assert f["fallback"] and f["price"] == f["close"] == CLOSE[-1]
    d = rule.difference(f["close"], f["price"], np.array([True]), "12:00")
    assert d[0] == 0.0


def test_early_close_moves_only_the_late_time():
    assert rule.entry_minute("15:40", 780) == 12 * 60 + 40
    assert rule.entry_minute("12:00", 780) == 12 * 60
    assert rule.entry_minute("15:40", 960) == 15 * 60 + 40


def test_difference_charges_the_extra_cost_against_the_parent():
    d = rule.difference(101.0, 100.0, False, "09:35")
    assert d == pytest.approx(0.01 - 0.0015)
    assert rule.difference(101.0, 100.0, False, "09:35", double=True) == pytest.approx(0.007)
    assert rule.difference(101.0, 100.0, False, "15:40") == pytest.approx(0.01)
    assert rule.break_even_bp(0.001) == pytest.approx(25.0)


def test_identity():
    assert rule.identity(100.1, 100.0, 101.0, 101.0, False) == ""
    assert rule.identity(25.0, 100.0, 26.0, 104.0, False) == ""          # split-adjusted series
    assert rule.identity(137.0, 100.0, 137.0, 100.0, False) == "day 0 price differs"
    assert rule.identity(100.0, 100.0, 50.0, 100.0, False) == "day 1 price differs"
    assert rule.identity(100.0, 100.0, 50.0, 100.0, True) == ""
    assert rule.identity(100.0, np.nan, 50.0, 100.0, False) == "no raw daily close"


def made_up():
    events = pd.DataFrame(
        {"date": [DAY1, DAY1], "id": ["a:20190304", "b:20190304"], "day0": [DAY0, DAY0],
         "symbol": ["AAA", "S:BBB"], "ticker": ["AAA", "BBB"],
         "session": ["after_close", "pre_market"], "close_min": [960, 960],
         "raw0": [100.0, 40.0], "raw1": [CLOSE[-1], 80.0], "split": [False, False],
         "last0": [100.0, 40.0], "next_session": [True, True]}).set_index("date")
    bars = pd.concat([pd.DataFrame({"date": DAY1, "event": i, "minute": MINUTE, "close": CLOSE})
                      for i in (0, 1)]).set_index("date")
    spy = pd.DataFrame({"date": DAY1, "minute": MINUTE,
                        "close": np.full(len(MINUTE), 300.0)}).set_index("date")
    return events, bars, spy


def test_event_table_drops_a_wrong_series_and_reads_the_rest():
    events, bars, spy = made_up()
    table = report.event_table(events, bars, spy)
    assert list(table["drop"]) == ["", "day 1 price differs"]
    one = table.iloc[0]
    assert one["price 10:00"] == CLOSE[30] and one["close1"] == CLOSE[-1]
    assert one["spy 10:00"] == 0.0
    kept = table[table["drop"] == ""]
    d = report.differences(kept, "10:00")
    assert d[0] == pytest.approx(CLOSE[-1] / CLOSE[30] - 1.0 - 0.0005)


def test_look_ahead_probe_passes_and_reacts():
    events, bars, _ = made_up()
    out = report.probe(events, bars)
    assert out["ok"] and out["reacts"] and out["cuts"] == 8


def test_probe_catches_a_fill_that_looks_ahead(monkeypatch):
    events, bars, _ = made_up()
    real = rule.fill

    def peeking(minute, close, time, close_min):
        f = real(minute, close, time, close_min)
        return f if f is None else {**f, "price": float(close.min())}

    monkeypatch.setattr(rule, "fill", peeking)
    assert not report.probe(events, bars)["ok"]


def test_regular_session_in_new_york_time():
    cal = pd.DataFrame({"close_min": [780]}, index=pd.DatetimeIndex([DAY1], name="date"))
    raw = pd.DataFrame({"ts_event": ["2019-03-05T14:29:00Z", "2019-03-05T14:30:00Z",
                                     "2019-03-05T17:59:00Z", "2019-03-05T18:00:00Z"],
                        "close": [1.0, 2.0, 3.0, 4.0], "symbol": ["AAA"] * 4})
    assert list(data.regular(raw, cal)["close"]) == [2.0, 3.0]


def test_books_add_a_thirtieth_of_the_raw_difference():
    events, bars, spy = made_up()
    kept = report.event_table(events, bars, spy).iloc[:1]
    index = pd.DatetimeIndex([DAY0, DAY1], name="date")
    book = pd.DataFrame(0.0, index=index, columns=["average|excess", "average|excess_2x"])
    taken = pd.DataFrame({"cell": ['{"hold": 5}', '{"hold": 20}'], "event": [0, 1]},
                         index=pd.DatetimeIndex([DAY1, DAY1], name="date"))
    out = report.moved_books(book, taken, kept)
    d = report.grid_average(kept, market=False)[0]
    assert out.loc[DAY1, "moved"] == pytest.approx(d / 30 / 2)
    assert out.loc[DAY0, "moved"] == 0.0


def test_every_row_passes_the_engines_rules_on_the_locked_panel():
    pre = prereg.load(data.ID)
    assert dict(pre.grid) == report.GRID
    books = pd.DataFrame({"parent": [0.0], "moved": [0.0]})
    listed = report.rows_of(None, books, books.index)
    assert len(listed) == 12
    for kind, purpose in (("dev", "dev"), ("locked", "locked")):
        panel = SimpleNamespace(grid=dict(pre.grid), kind=kind)
        assert purpose in engine.PURPOSES[kind]
        for info in report.infos(listed, purpose, "reader"):
            engine.check_cell(panel, info)
