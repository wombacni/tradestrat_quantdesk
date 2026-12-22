"""Toy data with hand-computed cases for index_reversal_live, and the probes on made-up data.

    python -m pytest -q scripts/nl/tests_index_reversal_live
"""

from __future__ import annotations

from types import SimpleNamespace

import _paths  # noqa: F401
import analysis
import data
import numpy as np
import pandas as pd
import pytest
import rule
import synthetic
from bench import engine, intraday
from bench.panel import synthetic_panel

GRID = {"entry": [0.10, 0.20], "exit": ["one_day", "ibs_above_half"],
        "vix": ["none", "above_median"]}
FREE = engine.Costs(bps=0.0)


def days(*text: str) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(list(text)).as_unit("ns")


def states(x: list, entry: float, exit: str, ok: list | None = None) -> list:
    index = pd.bdate_range("2020-01-06", periods=len(x))
    frame = pd.DataFrame({"SYN_A": x}, index=index, dtype=float)
    allowed = pd.Series(True if ok is None else ok, index=index)
    return rule.held_states(frame, allowed, entry=entry, exit=exit)["SYN_A"].tolist()


# ------------------------------------------------------------------------------ IBS and state
def test_ibs_by_hand_and_high_equal_low():
    high = pd.DataFrame({"a": [12.0, 10.0, 12.0, 12.0]})
    low = pd.DataFrame({"a": [10.0, 10.0, 10.0, np.nan]})
    last = pd.DataFrame({"a": [10.2, 10.0, 12.0, 11.0]})
    got = rule.ibs(high, low, last)["a"].tolist()
    assert got[:3] == pytest.approx([0.1, 0.5, 1.0])
    assert np.isnan(got[3])


def test_one_day_exit_and_re_entry():
    #       flat  enter  again<entry: stay  exit  re-enter
    x = [0.50, 0.05, 0.05, 0.30, 0.05]
    assert states(x, 0.10, "one_day") == [False, True, True, False, True]


def test_entry_is_strictly_below():
    assert states([0.10, 0.0999], 0.10, "one_day") == [False, True]
    assert states([0.15, 0.20], 0.20, "one_day") == [True, False]


def test_exit_above_half():
    #     enter  hold  0.5 is not above  exit  flat (0.4 >= entry)  enter
    x = [0.05, 0.30, 0.50, 0.51, 0.40, 0.15]
    assert states(x, 0.20, "ibs_above_half") == [True, True, True, False, False, True]


def test_vix_filter_applies_to_entries_from_flat_only():
    x = [0.05, 0.05, 0.05, 0.60, 0.05]
    ok = [False, True, False, False, False]
    # day 2: held, IBS < entry again, filter off: stays (C6.1); day 4: flat, blocked
    assert states(x, 0.10, "one_day", ok) == [False, True, True, False, False]
    assert states([0.05, 0.30, 0.60], 0.10, "ibs_above_half", [True, False, False]) == [
        True, True, False]


def test_a_day_without_a_bar_changes_nothing():
    nan = np.nan
    assert states([0.05, nan, nan, 0.30], 0.10, "one_day") == [True, True, True, False]
    assert states([nan, 0.30, nan], 0.10, "one_day") == [False, False, False]


def test_above_median_is_strict_and_skips_missing_days():
    x = pd.Series([10, 12, 11, np.nan, 13, 12, 9], index=pd.bdate_range("2020-01-06", periods=7))
    got = rule.above_median(x, window=3)
    # medians of the last 3 values: -, -, 11, 12 (12 11 13), 12 (11 13 12), 12 (13 12 9)
    assert got.tolist() == [False, False, False, True, False, False]
    assert len(got) == 6  # the NaN row is no close


def test_as_of_through_t_minus_1_and_through_d():
    d = pd.bdate_range("2020-01-06", periods=4)
    flag = pd.Series([True, False], index=d[[0, 2]])
    assert rule.as_of(flag, d, strictly_before=True).tolist() == [False, True, True, False]
    assert rule.as_of(flag, d, strictly_before=False).tolist() == [True, True, False, False]


# ------------------------------------------------------------------------------ order rows
def test_rows_only_on_order_days_with_the_full_book():
    d = pd.bdate_range("2020-01-06", periods=5)
    held = pd.DataFrame({"SYN_A": [False, True, True, True, False],
                         "SYN_B": [False, False, True, True, True]}, index=d)
    got = rule.order_rows(held)
    assert got.index.equals(d[[1, 2, 4]])  # day 3: nothing changes, the weights drift
    assert got.to_numpy().tolist() == [[0.5, 0.0], [0.5, 0.5], [0.0, 0.5]]


def test_average_book_is_the_mean_of_the_cells_targets():
    d = pd.bdate_range("2020-01-06", periods=3)
    one = pd.DataFrame({"SYN_A": [True, True, False], "SYN_B": [False] * 3}, index=d)
    two = pd.DataFrame({"SYN_A": [False, True, True], "SYN_B": [False] * 3}, index=d)
    got = rule.average_book([one, two])
    assert got.index.equals(d)
    assert got["SYN_A"].tolist() == [0.25, 0.5, 0.25]


# ------------------------------------------------------------------------------ calendars
def test_us_early_closes_equal_the_verified_list():
    got = data.us_early_closes("2016-01-01", "2026-12-11")
    assert len(got) == 22 and got.equals(data.US_EARLY_VERIFIED.as_unit(got.unit))
    closes = data.us_closes(days("2016-11-23", "2016-11-25"))
    assert [str(t.time()) for t in closes] == ["16:00:00", "13:00:00"]
    assert [str(t.time()) for t in intraday.cutoffs(closes)] == ["15:40:00", "12:40:00"]


def test_dax_short_days_equal_the_verified_list():
    got = data.dax_short_days("2013-01-01", "2025-12-31")
    assert len(got) == 13 and list(got) == list(data.DAX_SHORT_VERIFIED)
    closes = data.dax_closes(days("2014-12-29", "2014-12-30"))
    assert [str(t.time()) for t in intraday.cutoffs(closes)] == ["17:10:00", "13:40:00"]


def test_a_calendar_that_differs_from_the_list_stops(monkeypatch):
    monkeypatch.setattr(data, "US_EARLY_VERIFIED", data.US_EARLY_VERIFIED[1:])
    with pytest.raises(AssertionError):
        data.us_early_closes("2016-01-01", "2026-12-11")


# ------------------------------------------------------------------------------ toy panels
def bars_of(symbol: str, rows: list) -> pd.DataFrame:
    """rows: (time, high, low, last) of 1-minute bars stamped at their start."""
    index = pd.MultiIndex.from_tuples([(symbol, pd.Timestamp(t)) for t, *_ in rows],
                                      names=["symbol", "time"])
    return pd.DataFrame([{"open": c, "high": h, "low": low, "close": c}
                         for _, h, low, c in rows], index=index, dtype=float)


def test_1540_uses_only_complete_bars_and_the_early_close_cutoff():
    d = days("2016-11-23", "2016-11-25", "2016-11-28")
    rows_a = [
        ("2016-11-23 09:30", 101, 99, 100),
        ("2016-11-23 15:39", 99.5, 99.0, 99.1),   # IBS (99.1-99)/(101-99) = 0.05: enter
        ("2016-11-23 15:40", 120, 90, 119),       # not yet complete: would give 0.97
        ("2016-11-25 09:30", 101, 99, 100),
        ("2016-11-25 12:39", 99.5, 99.0, 99.2),   # 0.10 < 0.2: stay
        ("2016-11-25 12:40", 120, 90, 119),       # after the early cutoff
        ("2016-11-28 09:30", 101, 99, 100),
        ("2016-11-28 15:39", 101, 99, 100.2),     # 0.60: leave
    ]
    rows_b = [(t, 101, 99, 100.8) for t, *_ in rows_a if t.endswith("09:30")]  # IBS 0.9
    bars = pd.concat([bars_of("SYN_A", rows_a), bars_of("SYN_B", rows_b)])
    prices = pd.DataFrame({"SYN_A": [100.0, 100, 100], "SYN_B": [100.0, 100, 100]}, index=d)
    panel = synthetic_panel(prices, extra={"bars": bars, "closes": data.us_closes(d),
                                           "vix": pd.Series([15.0, 15, 15], index=d)})
    got = rule.signal_1540(panel, entry=0.20, exit="one_day", vix="none")
    assert got.index.equals(d[[0, 2]])
    assert got.to_numpy().tolist() == [[0.5, 0.0], [0.0, 0.0]]


def vix_panel():
    """300 quiet sessions, then four days with a low IBS every day; VIX spikes on the second."""
    d = pd.bdate_range("2015-01-05", periods=304).as_unit("ns")
    last = d[-4:]
    vix = pd.Series(10.0, index=d)
    vix[last[1]] = 20.0
    close = pd.DataFrame({"SYN_A": 100.0}, index=d)
    close.loc[last] = [[100.0], [101.0], [102.0], [103.0]]
    high, low = close + 1.0, close - 1.0
    high.loc[last] = close.loc[last] + 1.9
    low.loc[last] = close.loc[last] - 0.1  # IBS 0.05
    rows = [(f"{day.date()} {hm}", h, lo, c)
            for day in last for hm, h, lo, c in (("09:30", 101, 99, 100),
                                                 ("09:31", 100, 100, 100),
                                                 ("15:39", 99.5, 99, 99.1))]
    extra = {"bars": bars_of("SYN_A", rows), "closes": data.us_closes(last), "vix": vix,
             "high": high, "low": low, "close": close}
    return synthetic_panel(close, extra=extra, eval_start=last[0]), last


def test_vix_of_the_day_before_at_1540_and_of_the_decision_day_at_lag_1():
    panel, last = vix_panel()
    same = rule.signal_1540(panel, entry=0.10, exit="ibs_above_half", vix="above_median")
    assert list(same.index) == [last[2]]  # VIX(t-1) is the spike of day 2
    nxt = rule.states_lag1(panel, entry=0.10, exit="ibs_above_half", vix="above_median")
    assert nxt.loc[last, "SYN_A"].tolist() == [False, True, True, True]  # decided on day 2


def test_fill_and_first_return_of_both_forms():
    panel, last = vix_panel()
    close = panel.prices["SYN_A"]
    same = engine.run_weights(panel, rule.signal_1540(panel, 0.10, "ibs_above_half", "none"),
                              FREE, cash="zero", lag=0, execution="intraday_1540", info=None)
    # row of day 1, filled at its close, earns from day 2
    assert same.daily.loc[last[0], "net"] == 0.0
    assert same.daily.loc[last[1], "net"] == pytest.approx(close[last[1]] / close[last[0]] - 1)
    weights = rule.signal_lag1(panel, 0.10, "ibs_above_half", "none")
    assert list(weights.index) == [last[0]]
    nxt = engine.run_weights(panel, weights, FREE, cash="zero", lag=1, info=None)
    # row of day 1 (its daily bar), filled at the close of day 2, earns from day 3
    assert nxt.daily.loc[last[:2], "net"].tolist() == [0.0, 0.0]
    assert nxt.daily.loc[last[2], "net"] == pytest.approx(close[last[2]] / close[last[1]] - 1)


# ------------------------------------------------------------------------------ DAX
def dax_toy(d: pd.DatetimeIndex, rows: list, official: pd.Series | None = None):
    closes = data.dax_closes(d)
    bars = bars_of("SYN_DAX", rows)
    price = rule.session_bars(bars, closes)["last"].to_numpy()
    if official is None:
        official = pd.Series(100.0, index=d)
    return synthetic_panel(pd.DataFrame({"SYN_DAX": price}, index=d),
                           extra={"bars": bars, "closes": closes, "official": official})


def ibs_rows(day: str, value: float, at: str = "17:09") -> list:
    """A session with range 99 to 101 and the given IBS at the bar ``at``."""
    last = 99 + 2 * value
    # two adjacent bars, so that the bench can see that these are 1-minute bars
    return [(f"{day} 09:00", 101, 99, 100), (f"{day} 09:01", 100, 100, 100),
            (f"{day} {at}", last, last, last)]


def test_dax_short_session_ignores_the_bars_after_14_00():
    d = days("2014-12-29", "2014-12-30", "2015-01-02")
    rows = (ibs_rows("2014-12-29", 0.5)
            + ibs_rows("2014-12-30", 0.05, at="13:39")
            + [("2014-12-30 13:40", 130, 70, 129), ("2014-12-30 13:59", 100, 100, 100),
               ("2014-12-30 14:00", 140, 60, 139), ("2014-12-30 17:09", 150, 50, 149),
               ("2014-12-30 17:29", 150, 50, 149)]
            + ibs_rows("2015-01-02", 0.6))
    panel = dax_toy(d, rows)
    assert panel.prices["SYN_DAX"].iloc[1] == 100.0  # the bar ending 14:00
    full = rule.session_bars(panel.extra["bars"], panel.extra["closes"])
    assert full.loc[("SYN_DAX", d[1])].tolist() == [130.0, 70.0, 100.0]
    got = rule.signal_dax_1540(panel, 0.10, "one_day", "none")
    assert got.index.equals(d[1:]) and got["SYN_DAX"].tolist() == [1.0, 0.0]


def test_session_bars_needs_a_close_for_every_day():
    d = days("2014-07-29", "2014-07-30")
    bars = bars_of("SYN_DAX", ibs_rows("2014-07-29", 0.5) + ibs_rows("2014-07-30", 0.5))
    with pytest.raises(ValueError, match="without a scheduled close"):
        rule.session_bars(bars, data.dax_closes(d[:1]))
    unknown = data.dax_closes(d)
    unknown.iloc[1] = pd.NaT  # as the look-ahead probe does with the future
    got = rule.session_bars(bars, unknown)
    assert got.index.get_level_values("date").tolist() == [d[0]]


def test_dax_broken_day_has_no_order():
    d = days("2014-07-29", "2014-07-30", "2014-07-31", "2014-08-04")
    rows = (ibs_rows("2014-07-29", 0.5) + ibs_rows("2014-07-30", 0.05)
            + ibs_rows("2014-07-31", 0.9, at="16:23") + ibs_rows("2014-08-04", 0.6))
    got = rule.signal_dax_1540(dax_toy(d, rows), 0.10, "one_day", "none")
    assert got.index.equals(d[[1, 3]])  # held over 07-31, left on 08-04


def test_dax_lag_1_skips_the_broken_day_and_the_order_that_would_fill_on_it():
    d = days("2014-07-29", "2014-07-30", "2014-07-31", "2014-08-04")
    rows = (ibs_rows("2014-07-29", 0.05) + ibs_rows("2014-07-30", 0.9)
            + ibs_rows("2014-07-31", 0.9, at="16:23") + ibs_rows("2014-08-04", 0.6))
    got = rule.signal_dax_lag1(dax_toy(d, rows), 0.10, "one_day", "none")
    assert got.index.equals(d[[0, 3]]) and got["SYN_DAX"].tolist() == [1.0, 0.0]


def test_dax_volatility_filter_uses_official_closes_through_t_minus_1():
    d = pd.bdate_range("2015-01-05", periods=303).as_unit("ns")
    official = pd.Series(100.0, index=d)
    jump = d[-3]
    official[official.index >= jump] = 105.0  # one return of 5%: the 20-day deviation is > 0
    flag = rule.dax_vol_flag(official)
    assert not flag[:jump].iloc[:-1].any() and flag[jump]
    last = d[-4:]
    rows = [row for day in last for row in ibs_rows(str(day.date()), 0.05)]
    panel = dax_toy(last, rows, official)
    same = rule.signal_dax_1540(panel, 0.10, "ibs_above_half", "above_median")
    assert list(same.index) == [last[2]]  # the session after the jump
    nxt = rule.signal_dax_lag1(panel, 0.10, "ibs_above_half", "above_median")
    assert list(nxt.index) == [jump]


# ------------------------------------------------------------------------------ rates and cuts
def test_read_until_and_german_call_money_of_the_previous_month(tmp_path, monkeypatch):
    months = days("2020-01-01", "2020-02-01", "2020-05-01")
    frame = pd.DataFrame({"series": data.CALL_MONEY, "value": [1.2, 3.6, 99.0],
                          "available": months}, index=months.rename("date"))
    path = tmp_path / "fx_rates" / "clean" / "fred.parquet"
    path.parent.mkdir(parents=True)
    frame.to_parquet(path)
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path))
    assert data.read_until(path, "2020-02-15").index.max() == pd.Timestamp("2020-02-01")
    sessions = days("2020-01-31", "2020-02-03", "2020-03-02", "2020-04-01")
    with pytest.raises(ValueError):  # no December 2019 value
        data.call_money("2020-04-01", sessions)
    got = data.call_money("2020-04-01", sessions[1:])
    # February: January's 1.2% (first day counts 1); March: 3.6% over 28 days; April: the
    # March value is missing, the latest earlier one (3.6%) over 30 days; May is after the end
    assert got.tolist() == pytest.approx([0.012 / 360, 0.036 * 28 / 360, 0.036 * 30 / 360])
    assert data.NOTES["dax_rate"]["sessions_with_an_older_rate"] == 1


def test_exposure_matched_statistic_by_hand():
    d = pd.bdate_range("2020-01-06", periods=250)
    index = pd.Series(np.random.default_rng(1).normal(0, 0.01, 250), index=d)
    noise = pd.Series(np.tile([1e-4, 1e-4, -1e-4, -1e-4, 0.0], 50), index=d)  # mean 0
    excess = 0.5 * index + 0.001 + noise
    exposure = pd.Series(np.tile([0.0, 1.0], 125), index=d)  # mean 0.5
    got = analysis.exposure_matched(excess, index, exposure)
    assert got["mean_exposure"] == 0.5
    assert got["mean_ann"] == pytest.approx(0.252)  # 0.001 a day, the index part cancels


# ------------------------------------------------------------------------------ benchmarks
def test_blend_on_the_day_a_fund_starts_on_the_first_evaluation_day():
    d = days("2003-04-29", "2003-04-30", "2003-05-01", "2003-05-02")
    prices = pd.DataFrame({"A": [100.0, 101, 102, 103], "B": [50.0, 50, 51, 51],
                           "C": [np.nan, np.nan, 10.0, 11.0]}, index=d)  # C starts on 05-01
    rf = pd.Series(0.001, index=d[2:])  # evaluation from 05-01
    totals = analysis.benchmark_returns(prices)
    got = analysis.excess_of({"equal_weight": totals["blend"]}, rf)["equal_weight"]
    assert got.iloc[0] == pytest.approx((102 / 101 - 1 + 51 / 50 - 1) / 2 - 0.001)
    assert got.iloc[1] == pytest.approx((103 / 102 - 1 + 0.0 + 0.1) / 3 - 0.001)
    assert analysis.blend_partial_days(prices, rf.index) == {"n_days": 1, "days": ["2003-05-01"]}
    with pytest.raises(ValueError, match="benchmark C has no return"):  # single: strict
        analysis.excess_of({"C": totals["C"]}, rf)


def test_the_one_wrong_vix_close_is_corrected_after_the_date_filter(tmp_path, monkeypatch):
    index = days("2021-12-31", "2026-02-05", "2026-02-06", "2026-02-09")
    values = np.array([17.22, 21.77, 20.37, 17.36], dtype="float32")
    frame = pd.DataFrame({"close": values}, index=index.rename("date"))
    path = tmp_path / "daily" / "_iVIX.parquet"
    path.parent.mkdir(parents=True)
    frame.to_parquet(path)
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    got = data.vix_on(index, "2026-12-18")
    assert got.iloc[2] == 17.76
    assert got.iloc[[0, 1, 3]].tolist() == pytest.approx([17.22, 21.77, 17.36])
    early = data.vix_on(index, "2021-12-31")  # the development end: nothing of 2026 appears
    assert early.index.equals(index[:1]) and early.tolist() == pytest.approx([17.22])


def test_fred_vix_is_read_by_observation_date_up_to_end(tmp_path, monkeypatch):
    index = days("2021-12-29", "2021-12-30", "2021-12-31", "2022-01-03")
    frame = pd.concat([pd.DataFrame(
        {"series": name, "value": v, "available": index + pd.offsets.BDay(1)},
        index=index.rename("date"))
        for name, v in (("DGS10", [1.0, 1, 1, 1]), (data.FRED_VIX, [17.0, 17.3, np.nan, 16.6]))])
    path = tmp_path / "fx_rates" / "clean" / "fred.parquet"
    path.parent.mkdir(parents=True)
    frame.to_parquet(path)
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path))
    got = data.fred_vix_on(index, "2021-12-31")
    assert got.index.equals(index[:2]) and got.tolist() == [17.0, 17.3]


def test_the_variant_uses_the_fred_series_and_nothing_else_differs():
    panel, last = vix_panel()
    quiet = pd.Series(10.0, index=panel.prices.index)
    quiet[last[2]] = 20.0  # FRED has its spike one day later than the store series
    other = SimpleNamespace(prices=panel.prices, extra={**panel.extra, "vix_fred": quiet})
    cell = {"entry": 0.10, "exit": "ibs_above_half", "vix": "above_median"}
    assert list(rule.signal_1540(other, **cell).index) == [last[2]]
    assert list(rule.signal_1540_fredvix(other, **cell).index) == [last[3]]
    assert list(rule.signal_lag1_fredvix(other, **cell).index) == [last[2]]


def test_a_flat_cell_need_not_react_but_no_cell_may_change_the_past():
    fine = {"ok": True, "passed": True, "reacts": True, "flat_in_window": False}
    flat = {"ok": False, "passed": True, "reacts": False, "flat_in_window": True}
    deaf = {**flat, "flat_in_window": False}
    leaky = {**flat, "passed": False}
    assert analysis.all_ok({"a": fine, "b": flat})
    assert not analysis.all_ok({"a": fine, "b": deaf})
    assert not analysis.all_ok({"a": fine, "b": leaky})
    assert not analysis.all_ok({"b": flat})  # a probe that reacted nowhere proves nothing


# ------------------------------------------------------------------------------ probes
def test_intraday_probe_1540_all_cells():
    got = analysis.probe_intraday(rule.signal_1540, synthetic.us_panel(), GRID, cuts=12)
    assert len(got) == 8 and analysis.all_ok(got)


def test_lookahead_lag_1_all_cells():
    got = analysis.probe_lag1(rule.signal_lag1, synthetic.us_panel(), GRID, cuts=8)
    assert len(got) == 8 and analysis.all_ok(got)


def test_dax_probes_with_short_sessions_whose_bars_run_on():
    panel = synthetic.dax_panel()
    bars = panel.extra["bars"].index.get_level_values("time")
    assert (bars[bars.normalize() == pd.Timestamp("2013-12-30")].hour >= 14).any()
    same = analysis.probe_intraday(rule.signal_dax_1540, panel, GRID, cuts=12)
    assert analysis.all_ok(same)
    assert all({"2013-12-30", "2014-12-30"} <= set(cell["cuts"]) for cell in same.values())
    assert analysis.all_ok(analysis.probe_lag1(rule.signal_dax_lag1, panel, GRID, cuts=8))


def probe_one(signal, panel):
    return intraday.probe(signal, panel, {"entry": 0.20, "exit": "ibs_above_half", "vix": "none"},
                          closes=panel.extra["closes"], stamp="start", cuts=24)


def test_probe_catches_a_17_10_cutoff_on_a_short_session():
    def leaky(panel, **params):
        closes = panel.extra["closes"]
        wrong = closes.dt.normalize() + pd.Timedelta("17h30min")
        return rule.signal_dax_1540(
            SimpleNamespace(prices=panel.prices, extra={**panel.extra, "closes": wrong}),
            **params)

    result = probe_one(leaky, synthetic.dax_panel())
    assert not result.passed
    assert {d["cut"] for d in result.differences} <= {"2013-12-30", "2014-12-30"}


def test_probe_catches_the_daily_close_in_the_1540_form():
    def leaky(panel, entry, exit, vix):  # the full daily bar of t, filled at the close of t
        return rule.signal_lag1(panel, entry, exit, vix)

    assert not probe_one(leaky, synthetic.us_panel()).passed
