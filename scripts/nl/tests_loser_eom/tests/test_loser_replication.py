"""The two replication series: window, sign (positive supports), counting countries."""

import importlib.util
import sys
from pathlib import Path

import loser_rule as rule
import numpy as np
import pandas as pd
import pytest
from loser_toy import sessions, toy_panel

_spec = importlib.util.spec_from_file_location(
    "loser_eom_replication", Path(__file__).resolve().parents[1] / "replication.py")
rep = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = rep
_spec.loader.exec_module(rep)

FEB = sessions("2005-02-01", "2005-02-28")          # 19 sessions
WINDOW = list(rule.month_window(pd.Period("2005-02", "M"), "w9_4").earning)


def test_the_window_of_a_file_month_is_the_rules_window():
    x = pd.Series(0.001, index=FEB)
    x.loc[WINDOW] = 0.004
    daily, months = rep.month_contrast(x, (9, 4))
    assert list(daily[daily != 0].index) == WINDOW
    assert daily.loc[WINDOW].tolist() == pytest.approx([0.003] * 6)
    row = months.loc[pd.Period("2005-02", "M")]
    assert (row["inside"], row["outside"]) == pytest.approx((0.004, 0.001))
    assert row["difference"] == pytest.approx(0.003)


def test_a_month_without_ten_dates_is_left_out():
    daily, months = rep.month_contrast(pd.Series(0.001, index=FEB[:9]), (9, 4))
    assert not len(daily) and not len(months)


def table(country, days, ret, n_stocks):
    return pd.DataFrame({"location": country, "ret": ret, "n_stocks": n_stocks}, index=days)


def test_emerging_sign_and_counting():
    days = sessions("2005-01-03", "2005-02-28")
    feb = days >= pd.Timestamp("2005-02-01")
    high = pd.Series(0.0, index=days)
    high.loc[WINDOW] = 0.01           # winners minus losers higher in the window: supports
    zero = pd.Series(0.0, index=days)
    big = np.where(feb, 50, 100)      # 100 on 31 January: counts in February
    small = np.where(feb, 500, 99)    # 99 on 31 January: does not count in February
    conf = dict(rep.CONF["emerging_and_canada"], countries=["aaa", "bbb", "ccc"],
                start="2005-01-03", end="2005-02-28")
    rows = pd.concat([table("aaa", days, high.to_numpy(), big),
                      table("bbb", days, zero.to_numpy(), big),
                      table("ccc", days, high.to_numpy() * 100, small)])
    daily, monthly = rep.emerging_series(rows, conf)
    # January has no month before it in the files; in February aaa and bbb count, ccc does not
    assert list(monthly.index) == [pd.Period("2005-02", "M")]
    assert monthly["markets"].tolist() == [2]
    assert list(daily.index) == list(FEB)
    assert daily.loc[WINDOW].tolist() == pytest.approx([0.005] * 6)  # (0.01 + 0) / 2
    assert (daily.drop(WINDOW) == 0).all()
    assert monthly["difference"].iloc[0] == pytest.approx(0.005)


def test_a_country_without_a_row_on_a_date_counts_as_zero_in_the_denominator():
    days = sessions("2005-01-03", "2005-02-28")
    ret = pd.Series(0.0, index=days)
    ret.loc[WINDOW] = 0.01
    gap = days.drop(WINDOW[0])  # bbb is closed on the first window day
    conf = dict(rep.CONF["emerging_and_canada"], countries=["aaa", "bbb"],
                start="2005-01-03", end="2005-02-28")
    rows = pd.concat([table("aaa", days, ret.to_numpy(), 200),
                      table("bbb", gap, ret.loc[gap].to_numpy(), 200)])
    daily, monthly = rep.emerging_series(rows, conf)
    assert monthly["markets"].tolist() == [2]
    assert daily.loc[WINDOW[0]] == pytest.approx((ret.loc[WINDOW[0]] - 0.0) / 2, abs=5e-4)


def test_us_sign_is_market_minus_losers():
    days = sessions("1970-01-02", "1970-03-31")
    month = pd.Series(days.to_period("M"), index=days)
    losers = pd.Series(0.001, index=days)
    for m in month.unique():
        inside = month[month == m].index
        losers.loc[inside[-10:-3]] = -0.009  # the losers fall behind before the month end
    market = pd.Series(0.001, index=days)
    daily, monthly = rep.us_series(losers, market)
    out = rep.statistics(daily, monthly)
    assert (daily[daily != 0] > 0).all() and daily.sum() > 0
    assert out["daily"]["mean"] > 0 and out["monthly"]["mean"] > 0 and out["passes_t_1_5"]
    assert list(monthly["markets"]) == [1, 1, 1]
    flipped = rep.statistics(*rep.us_series(market, losers))
    assert flipped["daily"]["mean"] < 0 and not flipped["passes_t_1_5"]


def test_the_replication_panel_runs_through_the_bench(monkeypatch):
    days = sessions("1963-07-01", "1964-12-31")
    rng = np.random.default_rng(0)
    losers = pd.Series(rng.normal(0, 0.01, len(days)), index=days)
    market = pd.Series(rng.normal(0, 0.008, len(days)), index=days)
    monkeypatch.setattr(rep, "load_french_sides", lambda end=None: (losers, market))
    data = rep.fetch("us_before_1980")(None, pd.Timestamp("1979-12-31"))
    assert (data["rf"] == 0).all()
    data["prices"].columns = ["SYN_SERIES"]
    panel = toy_panel(data, eval_start=days[0])
    sys.path.append(str(Path(__file__).resolve().parents[1]))
    import run_locked

    out = run_locked.run_replication(panel, None, "us_before_1980", "reader")
    expected, _ = rep.us_series(losers, market)
    assert out["result"].daily["excess"].to_numpy() == pytest.approx(
        expected.reindex(out["result"].daily.index).to_numpy(), abs=1e-12)
    assert out["statistics"]["days"] == len(expected)
    assert len(out["monthly"]) == len(rep.us_series(losers, market)[1])


def test_the_market_count_replaces_the_factor_count_by_country_and_date():
    days = FEB[:3]
    factor = table("aaa", days, np.zeros(3), 70)
    market = pd.concat([pd.DataFrame({"location": "bbb", "n_stocks": 999}, index=days),
                        pd.DataFrame({"location": "aaa", "n_stocks": [101, 102]},
                                     index=days[:2])])
    out = rep.with_market_count(factor, market)
    assert out["n_stocks"].iloc[:2].tolist() == [101, 102] and np.isnan(out["n_stocks"].iloc[2])
    assert out["ret"].equals(factor["ret"])
