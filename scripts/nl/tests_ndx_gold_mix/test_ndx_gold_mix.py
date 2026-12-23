"""Tests of ndx_gold_mix on made-up data only (no file of the store is read).

    .venv/bin/python -m pytest -q scripts/nl/tests_ndx_gold_mix
"""

from __future__ import annotations

import shutil
import sys
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, prereg, probes, registry  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_ndx_gold_mix import data, report, rule, run_locked, run_replication  # noqa: E402

FREE = engine.Costs(bps=0.0, borrow_bps=0.0, financing_spread=0.0)
GRID = {"rebalance_month": list(range(1, 13))}


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    """A throw-away project root: no test touches the real registry or read log."""
    root = tmp_path / "nlroot"
    folder = root / "docs" / "research" / "next-level" / "prereg"
    folder.mkdir(parents=True)
    shutil.copy(ROOT / "docs" / "research" / "next-level" / "prereg" / "ndx_gold_mix.md", folder)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    return root


@pytest.fixture(scope="module")
def daily():
    return report.made_up_daily()


@pytest.fixture(scope="module")
def month_panel():
    return report.made_up_monthly()


def two(days, a, b, rf=0.0, ppy=252):
    """A panel of two made-up instruments from gross returns per period."""
    prices = pd.DataFrame({"SYN_A": np.cumprod(a), "SYN_B": np.cumprod(b)}, index=days) * 100.0
    return synthetic_panel(prices, pd.Series(rf, index=days), ppy=ppy)


# ----------------------------------------------------------------------------- the calendar
@pytest.mark.parametrize("month", range(1, 13))
def test_daily_reset_is_decided_on_the_last_session_before_the_month(month):
    days = data.nyse_sessions("2004-11-18", "2012-12-31")
    rows = rule.reset_days(days, month)
    rows = rows[rows < days[-1]]
    following = days[days.get_indexer(rows) + 1]
    assert (following.month == month).all() and (rows.month != month).all()
    assert len(rows) in (8, 9)                       # once a year
    assert (following.day <= 4).all()                # the first session of the reset month


def test_month_end_comes_from_the_holiday_rules_not_from_the_end_of_the_data():
    days = data.nyse_sessions("2010-01-04", "2010-06-15")     # ends in the middle of a month
    assert days[-1] not in rule.reset_days(days, 7)
    assert rule.reset_days(days, 6)[-1] == pd.Timestamp("2010-05-28")   # 31 May: Memorial Day


@pytest.mark.parametrize("month", range(1, 13))
def test_monthly_reset_fills_at_the_last_value_before_the_reset_month(month):
    months = pd.date_range("1971-08-31", periods=60, freq="ME")
    rows = rule.reset_days(months, month, ppy=12, lag=1)
    rows = rows[rows < months[-1]]
    fill = months[months.get_indexer(rows) + 1]              # lag 1: one month later
    assert ((fill.month % 12) + 1 == month).all()
    assert len(rows) in (4, 5)


def test_reset_days_refuses_what_it_does_not_know():
    days = data.nyse_sessions("2010-01-04", "2010-12-31")
    with pytest.raises(ValueError):
        rule.reset_days(days, 13)
    with pytest.raises(ValueError):
        rule.reset_days(days, 1, ppy=365)


# ---------------------------------------------------------------------------------- the rule
def test_weights_are_constants_on_calendar_dates(daily):
    panel, uni = daily
    plain = rule.signal(panel, 1, pair=uni.mix)
    levered = rule.signal(panel, 1, rule.LEVERED, uni.mix)
    assert plain.index[0] == panel.prices.index[0]            # the first day both have a price
    assert (plain.to_numpy() == 0.5).all() and np.allclose(levered.to_numpy(), 0.65)
    assert plain.index.equals(levered.index)
    assert list(plain.index[1:].month) == [12] * (len(plain) - 1)
    other = panel.with_prices(panel.prices * np.linspace(1, 7, len(panel.prices))[:, None],
                              panel.extra)
    pd.testing.assert_frame_equal(plain, rule.signal(other, 1, pair=uni.mix))


def test_targets_and_matched_weight_refuse_nonsense():
    assert rule.targets(("A", "B"), 1.3) == {"A": 0.65, "B": 0.65}
    with pytest.raises(ValueError):
        rule.targets(("A", "A"))
    with pytest.raises(ValueError):
        rule.targets(("A", "B"), 2.5)
    days = pd.bdate_range("2020-01-01", periods=50)
    x = pd.Series(np.random.default_rng(0).normal(0, 0.01, 50), index=days)
    assert rule.matched_weight(0.5 * x, x) == 0.5
    assert rule.matched_weight(1.23456789 * x, x) == 1.2346    # rounded, then frozen
    with pytest.raises(ValueError):
        rule.matched_weight(x.iloc[1:], x)


def test_the_fill_is_the_first_session_of_the_reset_month_and_weights_drift(daily):
    panel, uni = daily
    got = engine.run_weights(panel, rule.signal(panel, 1, pair=uni.mix), FREE, cash="tbill",
                             info=None)
    held = got.held[list(uni.mix)]
    days = held.index
    first = days[(days.month == 1) & (days.year == 2008)]
    assert np.allclose(held.loc[first[1]], 0.5)               # start of the second session
    assert not np.allclose(held.loc[first[0]], 0.5)           # still drifted on the first
    assert not np.allclose(held.loc[days[days.year == 2008][-1]], 0.5)
    assert held.iloc[0].sum() == 0 and held.iloc[1].sum() == 0   # row on day 1, fill on day 2
    assert np.allclose(held.iloc[2], 0.5)
    fills = got.daily.index[got.daily["turnover"] > 0]
    assert list(fills[1:].month) == [1] * (len(fills) - 1) and len(fills) == 11


def test_monthly_first_fill_is_the_second_month_end_and_january_starts_at_target(month_panel):
    panel, uni = month_panel
    got = engine.run_weights(panel, rule.signal(panel, 1, pair=uni.mix), FREE, cash="tbill",
                             info=None)
    held = got.held[list(uni.mix)]
    assert held.iloc[:2].to_numpy().sum() == 0                # August and September 1971: cash
    assert held.index[2] == pd.Timestamp("1971-10-31") and np.allclose(held.iloc[2], 0.5)
    january = held[held.index.month == 1]
    assert np.allclose(january.to_numpy(), 0.5)               # filled at the December value
    assert not np.allclose(held[held.index.month == 12].iloc[1:].to_numpy(), 0.5)


def test_the_levered_version_borrows_30_percent_and_pays_the_spread():
    days = data.nyse_sessions("2010-01-04", "2010-12-31")
    flat = np.ones(len(days))
    panel = two(days, flat, flat, rf=0.0001)
    costs = engine.Costs(bps=0.0, financing_spread=0.025)
    got = engine.run_weights(panel, rule.signal(panel, 1, rule.LEVERED, ("SYN_A", "SYN_B")),
                             costs, cash="tbill", info=None)
    day = got.daily.iloc[5]
    assert day["exposure"] == pytest.approx(1.3, abs=1e-3)
    assert day["financing"] == pytest.approx(0.3 * (0.0001 + 0.025 / 252), rel=1e-2)
    assert day["net"] == pytest.approx(-day["financing"], rel=1e-9)   # flat prices: only the loan
    plain = engine.run_weights(panel, rule.signal(panel, 1, pair=("SYN_A", "SYN_B")), costs,
                               cash="tbill", info=None)
    assert plain.daily["financing"].abs().max() == 0


def test_exposure_of_the_levered_version_rises_when_prices_fall():
    days = data.nyse_sessions("2010-01-04", "2010-12-31")
    fall = np.full(len(days), 0.997)
    panel = two(days, fall, fall)
    got = engine.run_weights(panel, rule.signal(panel, 1, rule.LEVERED, ("SYN_A", "SYN_B")),
                             FREE, cash="tbill", info=None)
    assert got.daily["exposure"].iloc[-1] > 1.6               # no band: the loan is not cut


# ------------------------------------------------------------------------------ look-ahead
def test_no_look_ahead_in_any_book(daily, month_panel):
    for (panel, uni), ppy_cuts in ((daily, 6), (month_panel, 4)):
        rows = report.probe_all(panel, uni, {"rebalance_month": [1, 7]}, cuts=ppy_cuts)
        assert rows and all(r["ok"] and r["passed"] and not r["errors"] for r in rows)
        assert all(r["calendar_only"] for r in rows)          # no price can move a weight
        summary = report.probe_summary(rows)
        assert summary["all_ok"] and not summary["react_to_prices"]


def test_the_probe_finds_a_leak_in_a_rule_that_looks_ahead(daily):
    panel, uni = daily

    def leaking(panel, rebalance_month):
        frame = rule.signal(panel, rebalance_month, pair=uni.mix)
        ahead = panel.prices[list(uni.mix)].pct_change(5).shift(-5).reindex(frame.index)
        return frame.where(ahead.fillna(0.0) > 0, 0.0)

    got = probes.lookahead(leaking, panel, {"rebalance_month": 1}, cuts=6, seed=0)
    assert not got.passed and got.first_difference is not None


# --------------------------------------------------------------- the reset and its falsifier
def yearly(panel, month=1):
    january = engine.run_weights(panel, rule.signal(panel, month, pair=("SYN_A", "SYN_B")), FREE,
                                 cash="zero", info=None)
    never = engine.run_weights(panel, rule.never_reset(panel, ("SYN_A", "SYN_B")), FREE,
                               cash="zero", info=None)
    parts = [engine.run_weights(panel, rule.hold(panel, n), FREE, cash="zero", info=None)
             for n in ("SYN_A", "SYN_B")]
    return [r.daily["gross"].iloc[2:] for r in (january, never, *parts)]


@pytest.mark.parametrize("seed", range(5))
def test_a_reset_mix_never_compounds_below_the_average_of_its_parts(seed):
    months = pd.date_range("1971-08-31", periods=2 + 12 * 20, freq="ME")   # whole reset years
    rng = np.random.default_rng(seed)
    a, b = (1.0 + rng.normal(0.004, 0.07, (2, len(months))))
    january, _, part_a, part_b = yearly(two(months, a, b, ppy=12), month=11)
    gain = report.cagr(january, 12) - np.mean([report.cagr(part_a, 12), report.cagr(part_b, 12)])
    assert gain >= -1e-12                                     # an identity: it cannot be a test


def test_the_never_reset_mix_can_win_so_that_falsifier_can_fail():
    months = pd.date_range("1971-08-31", periods=2 + 12 * 20, freq="ME")
    up, flat = np.full(len(months), 1.02), np.full(len(months), 1.0)
    january, never, *_ = yearly(two(months, up, flat, ppy=12), month=11)
    assert report.cagr(january, 12) < report.cagr(never, 12)  # trends: selling the winner costs
    swing = np.where(np.arange(len(months)) // 12 % 2 == 0, 1.03, 1 / 1.03)
    january, never, *_ = yearly(two(months, swing, 1.0 / swing, ppy=12), month=11)
    assert report.cagr(january, 12) > report.cagr(never, 12)  # reversals: the reset pays


def test_rebalancing_block_matches_its_parts(daily):
    panel, uni = daily
    books = report.run_books(panel, uni, grid={"rebalance_month": [1, 6]},
                             costs=engine.Costs(bps=2), cash="tbill", lag=1, team="t",
                             purpose="dev", other_purpose="robustness")
    out = report.statistics(books, uni, ppy=252, factors=panel.extra["factors"])
    block = out["rebalancing_never_reset"]
    assert block["gain_january_against_never_reset"] == pytest.approx(
        block["cagr_reset_each_january"] - block["cagr_never_reset"])
    assert block["diversification_return"] == pytest.approx(
        block["booth_fama_approximation"], abs=0.01)
    assert sum(block["never_reset_last_weights"].values()) == pytest.approx(1.0)


# ------------------------------------------------------------------------- the whole path
def test_statistics_of_a_fund_window(daily):
    panel, uni = daily
    pre = prereg.load(report.CANDIDATE)
    books = report.run_books(panel, uni, grid=pre.grid, costs=engine.Costs(bps=2), cash=pre.cash,
                             lag=pre.lag, team="t", purpose="dev", other_purpose="robustness")
    out = report.statistics(books, uni, ppy=panel.ppy, factors=panel.extra["factors"], pre=pre)
    assert out["errors"] == []
    assert out["window"][0] == panel.prices.index[2]          # from the first day it is held
    assert len(out["cells_1x"]) == len(out["cells_13"]) == 12
    assert out["k"]["source"] == "this panel, in sample"
    for label in ("1x", "13"):                                # comparison 2 matches the volatility
        assert out[f"matched_{label}"]["volatility"] == pytest.approx(
            out[f"headline_{label}"]["volatility"], rel=0.02)
        for rival in ("benchmark", "second", "sixty_forty", "thirds", "matched"):
            assert "sharpe_difference" in out[f"{label}_against_{rival}"]
    assert out["headline_13"]["volatility"] == pytest.approx(
        1.3 * out["headline_1x"]["volatility"], rel=0.05)
    assert out["cell_spread_13"]["highest_exposure"] > 1.3 > out["cell_spread_1x"][
        "highest_exposure"] - 0.3
    assert out["cells_13"][0]["financing_a_year"] > 0.005
    assert out["cells_1x"][0]["financing_a_year"] == pytest.approx(0.0, abs=1e-12)
    falsifiers = out["falsifiers"]
    assert falsifiers["sharpe_1x_not_above_index"] == (
        not out["1x_against_benchmark"]["sharpe_difference"] > 0)
    assert falsifiers["loss_13_larger_than_index"] == (
        out["headline_13"]["largest_loss"] < out["benchmark"]["largest_loss"])
    stress = out["index_largest_drawdown"]
    assert stress["return"]["benchmark"] == pytest.approx(out["benchmark"]["largest_loss"])
    windows = out["correlation_of_the_parts"]["windows"]
    assert list(windows) == ["2004-2009", "2010-2014"]
    assert sum(w["months"] for w in windows.values()) == out["correlation_of_the_parts"]["months"]
    assert out["tier_inputs"] and "error" not in out["confirmatory_p"]
    assert registry.count_trials() == 0                       # made-up data is never registered
    report.write_json(Path(nl_root_path()) / "x.json", out)   # everything is JSON


def nl_root_path() -> str:
    import os
    return os.environ["QUANTDESK_NL_ROOT"]


def test_a_frozen_k_is_used_as_given():
    panel, uni = report.made_up_daily(last="2009-12-31", eval_start="2007-01-03")
    books = report.run_books(panel, uni, grid={"rebalance_month": [1]}, costs=engine.Costs(bps=2),
                             cash="tbill", lag=1, team="t", purpose="locked",
                             other_purpose="locked", k={"1x": 0.4, "13": 1.1}, period_book=True)
    assert books["k"] == {"1x": 0.4, "13": 1.1, "source": "given (frozen)"}
    held = books["matched_13"].held[uni.benchmark]
    assert held.loc["2007-01-03"] == pytest.approx(1.1)        # reset at the turn of the year
    period = books["never_reset_period"].held[list(uni.mix)]
    assert period.iloc[0].sum() == 0 and np.allclose(period.iloc[1], 0.5)


def test_locked_and_replication_paths_run_on_made_up_data(tmp_path):
    pre = prereg.load(report.CANDIDATE)
    run_locked.smoke_test(pre)
    for one in pre.replication:
        assert one.ppy == 12 and one.lag == 1 and dict(one.grid) == GRID
        run_replication.smoke_test(one)
    panel, uni = report.made_up_monthly()
    out = run_replication.run_set(panel, pre.replication[0], uni, team="t")
    assert out["errors"] == [] and set(out["verdict"]) >= {
        "falsified_sharpe_not_above_index", "falsified_as_a_rebalancing_claim"}
    assert out["window"][0] == pd.Timestamp("1971-10-31")     # first month a position is held
    assert len(out["sub_periods"]) == 4 and set(out["from_1975"]) == {"1x", "13"}
    assert list(out["correlation_of_the_parts"]["windows"])[0] == "1971-1976"
    verdict = run_locked.judge({"falsifiers": {"sharpe_difference_1x_to_index": 0.1,
                                               "largest_loss_13": -0.3,
                                               "largest_loss_index": -0.5},
                                "headline_1x": {"sharpe": 0.6}},
                               {"falsifiers": {"sharpe_difference_1x_to_index": -0.1,
                                               "largest_loss_13": -0.4,
                                               "largest_loss_index": -0.35},
                                "headline_1x": {"sharpe": 0.4}})
    assert verdict["falsified_sharpe_not_above_index_in_both"]
    assert verdict["falsified_13_loses_more_than_index_in_either"]
    assert verdict["criterion_5_same_sign_and_half"]
    with pytest.raises(SystemExit):
        run_locked.frozen_k({"k": {"1x": 0.5}})
    assert prereg.locked_reads() == [] and registry.count_trials() == 0


def test_a_missing_reference_path_is_left_for_the_reader(daily, tmp_path):
    panel, uni = daily
    got = engine.run_weights(panel, rule.signal(panel, 1, pair=uni.mix), engine.Costs(bps=2),
                             cash="tbill", info=None)
    mix = report.held_days(got.daily)
    out = report.reference_block("dev", mix, 252, store=tmp_path, register=False)
    assert set(out) == {"tech_energy_barbell", "rb_core"}
    assert all("error" in row and "reader" in row["note"] for row in out.values())
    folder = tmp_path / "nl_results" / "tech_energy_barbell"       # a stored path that is there
    report.save_paths(folder, "dev", "cells", engine.collect([{"rebalance_month": 1}], [got]))
    long = got.daily.reset_index(names="date").assign(book="rule", cell="average")
    (tmp_path / "nl_results" / "rb_core").mkdir(parents=True)
    long.to_parquet(tmp_path / "nl_results" / "rb_core" / "dev_daily.parquet")
    out = report.reference_block("dev", mix, 252, store=tmp_path, register=False)
    for row in out.values():
        assert row["correlation"] == pytest.approx(1.0)
        assert row["sharpe_difference_mix_minus_reference"] == pytest.approx(0.0, abs=1e-12)


# ------------------------------------------------------------------- the monthly series
def test_month_ends_and_month_returns():
    days = pd.bdate_range("1998-11-02", "1999-02-26")
    level = pd.Series(np.arange(1.0, len(days) + 1), index=days)
    ends = data.month_ends(level)
    assert list(ends.index) == list(pd.date_range("1998-11-30", periods=4, freq="ME"))
    assert ends.iloc[0] == level.loc["1998-11-30"] and ends.iloc[1] == level.loc["1998-12-31"]
    returns = data.month_returns(level.pct_change())
    assert returns.loc["1999-01-31"] == pytest.approx(
        level.loc["1999-01-29"] / level.loc["1998-12-31"] - 1)


def test_nasdaq_returns_switch_series_in_november_1985():
    days = pd.bdate_range("1985-07-01", "1986-03-31")
    composite = pd.Series(100.0 * 1.001 ** np.arange(len(days)), index=days)
    hundred = pd.Series(50.0 * 1.003 ** np.arange(len(days)), index=days).loc["1985-10-01":]
    got = data.nasdaq_returns(composite, hundred)
    assert got.index.is_unique and got.index.is_monotonic_increasing
    own = data.month_ends(composite).pct_change()
    other = data.month_ends(hundred).pct_change()
    assert got.loc["1985-10-31"] == own.loc["1985-10-31"]      # October: still the Composite
    assert got.loc["1985-11-30"] == other.loc["1985-11-30"]    # first full month of the 100
    assert got.loc["1986-03-31"] == other.loc["1986-03-31"]


def test_gold_is_the_fixing_to_1998_and_the_future_plus_bills_after():
    days = pd.bdate_range("1998-09-01", "1999-04-30")
    fixing = pd.Series(300.0 + np.arange(len(days)), index=days).loc[:"1998-12-30"]
    future = pd.Series(0.001, index=days)
    rf = pd.Series(0.004, index=pd.date_range("1998-08-31", periods=10, freq="ME"))
    got = data.gold_returns(fixing, future, rf)
    assert got.loc["1998-12-31"] == pytest.approx(
        fixing.loc["1998-12-30"] / fixing.loc["1998-11-30"] - 1)   # the last fixing of each month
    january = future.loc["1999-01"]
    assert got.loc["1999-01-31"] == pytest.approx(1.001 ** len(january) - 1 + 0.004)
    assert got.index.is_unique and got.loc[:"1998-12-31"].index[-1] == pd.Timestamp("1998-12-31")


def test_chained_levels_refuse_a_missing_month_and_stop_at_the_end_asked_for():
    months = pd.date_range(data.LONG_START, periods=30, freq="ME")
    returns = pd.DataFrame({data.INDEX: 0.01, data.GOLD: 0.02}, index=months[1:])
    cash = pd.Series(0.004, index=months)
    got = data.monthly_set(returns[data.INDEX], returns[data.GOLD], cash, months[11])
    assert got["prices"].index[0] == data.LONG_START and len(got["prices"]) == 12
    assert got["prices"].iloc[0].tolist() == [100.0, 100.0]
    assert got["prices"][data.GOLD].iloc[-1] == pytest.approx(100 * 1.02 ** 11)
    assert got["rf"].index.equals(got["prices"].index)
    with pytest.raises(ValueError, match="without a return"):
        data.monthly_set(returns[data.INDEX].drop(months[5]), returns[data.GOLD], cash, months[11])
    with pytest.raises(ValueError, match="T-bill"):
        data.monthly_set(returns[data.INDEX], returns[data.GOLD], cash.iloc[3:], months[11])
    whole = pd.date_range(data.LONG_START, data.LONG_END, freq="ME")
    flat = pd.Series(0.0, index=pd.date_range(data.LONG_START, "2010-12-31", freq="ME"))
    late = data.monthly_set(flat, flat, flat, "2030-01-01")     # nothing after the set's end
    assert late["prices"].index.equals(whole) and len(whole) == 399


def test_long_coverage_lists_what_is_missing():
    fixing = pd.bdate_range("1971-08-02", "1998-12-30")
    fixing = fixing[~((fixing.year == 1980) & (fixing.month == 3))]            # a month without
    fixing = fixing[~((fixing.year == 1973) & (fixing.month == 3) & (fixing.day < 22))]
    future = pd.bdate_range("1998-12-01", "2004-10-29")
    index = {data.LONG["composite"]: pd.bdate_range("1971-08-02", "1985-10-31"),
             data.LONG["hundred"]: pd.bdate_range("1985-11-01", "2004-10-29")}   # October missing
    months = pd.date_range("1971-08-31", "2004-09-30", freq="ME")              # last RF missing
    got = data.long_coverage(fixing, future, index, months)
    assert got["months"] == 399 and got["months_without_fixing"] == ["1980-03"]
    assert got["months_with_few_fixings"] == {"1973-03": 7}
    assert got["months_without_futures_days"] == []
    assert got["months_without_index_close"] == {"^IXIC": [], "^NDX": ["1985-10"]}
    assert got["months_without_rf"] == ["2004-10"]
    assert len(data.coverage_problems(got)) == 3


def test_gold_against_average_lists_a_fixing_far_from_its_month():
    months = pd.date_range("1971-08-31", periods=24, freq="ME")
    average = pd.Series(100.0, index=months)
    fixing = average * 1.02
    fixing.iloc[7] = 160.0
    got = data.gold_against_average(fixing, average)
    assert got["months"] == 24 and list(got["months_outside_tolerance"]) == [str(months[7].date())]
    assert got["median_abs_gap"] == pytest.approx(0.02)


# ------------------------------------------------------------------------- the data check
def fund(days, dividend_every=0):
    close = pd.Series(100.0 * 1.0003 ** np.arange(len(days)), index=days)
    dividend = pd.Series(0.0, index=days)
    if dividend_every:
        dividend.iloc[dividend_every::dividend_every] = 0.5
    ratio = (close / (close.shift(1) - dividend)).fillna(1.0)
    adj = close.iloc[0] * ratio.cumprod()
    return adj, close, dividend, pd.Series(0.0, index=days)


def test_data_check_accepts_gold_without_dividends_and_refuses_gaps():
    days = data.nyse_sessions("2004-11-18", "2008-12-31")
    paying = data.check_fund(*fund(days, 63), days)
    silent = data.check_fund(*fund(days), days)
    assert paying["dividends"] > 0 and paying["dividend_share_a_year"] > 0
    assert silent["dividends"] == 0 and silent["max_abs_gap_to_dividend_identity"] < 1e-9
    checked = {"month_end_disagreements": [], "nan": 0, "closure_days_with_a_price": [],
               "funds": {"QQQ": paying, "GLD": silent}}
    assert data.problems(checked) == []
    assert data.problems({**checked, "funds": {"QQQ": silent, "GLD": paying}}) == [
        "QQQ: the adjusted close does not carry the dividends",
        "GLD: a dividend where none is expected"]
    holed = [s.drop(days[100]) for s in fund(days, 63)]
    assert data.check_fund(*holed, days)["missing_sessions"] == [str(days[100].date())]
    assert data.month_end_disagreements(days) == []
    assert data.month_end_disagreements(days.drop(pd.Timestamp("2005-03-31"))) != []


def test_config_and_pre_registration_say_the_same():
    pre = prereg.load(report.CANDIDATE)
    assert dict(pre.grid) == GRID and pre.lag == 1 and pre.cash == "tbill"
    assert set(pre.costs["bps"]) == set(data.FUNDS)
    assert rule.EXPOSURES == (1.0, 1.3) and rule.MIX == ("QQQ", "GLD")
    assert {r.name for r in pre.replication} == set(data.LONG_FETCH)
    for one in pre.replication:
        assert (pd.Timestamp(one.start), pd.Timestamp(one.end)) == (data.LONG_START,
                                                                    data.LONG_END)
        assert engine.Costs(**one.costs).bps == 2
    assert partial(rule.signal, exposure=rule.LEVERED).keywords["exposure"] == 1.3
