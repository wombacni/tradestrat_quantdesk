"""Tests of pre_announce on made-up data only."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, prereg  # noqa: E402

from tests_pre_announce import report, rule, run_locked, run_replication  # noqa: E402


def days(*text):
    return np.array([np.datetime64(t, "ns") for t in text])


FOUR = ("2017-07-25", "2017-10-24", "2018-01-30", "2018-04-24")


def test_expected_date_and_the_quiet_month():
    d, m = pd.Timestamp("2018-06-28"), pd.Period("2018-07", "M")
    assert rule.classify(days(*FOUR), d, m) == (True, True)         # 2017-07-25 + 364 in July
    assert rule.classify(days(*FOUR), d, m + 1) == (True, False)    # nothing lands in August
    # a release in the 30 days to D (day 0 2018-06-20) removes the company
    late = days("2017-07-25", "2017-10-24", "2018-01-30", "2018-06-20")
    assert rule.classify(late, d, m) == (True, False)
    # a release after D is not read
    assert rule.classify(days(*FOUR, "2018-07-24"), d, m) == (True, True)


def test_regular_needs_exactly_four_releases_in_365_days():
    d, m = pd.Timestamp("2018-06-28"), pd.Period("2018-07", "M")
    assert rule.classify(days(*FOUR[1:]), d, m) == (False, False)
    assert rule.classify(days("2017-07-05", *FOUR), d, m) == (False, False)
    assert rule.classify(days("2017-06-28", *FOUR), d, m) == (True, True)   # exactly 365 days old


def test_the_window_of_the_four_year_cell():
    for month, width in (("2012-07", 12), ("2013-06", 12), ("2013-07", 24), ("2014-07", 36),
                         ("2015-07", 48), ("2026-01", 48)):
        assert rule.window_months(4, pd.Period(month, "M")) == width
    assert rule.window_months(1, pd.Period("2026-01", "M")) == 12


def test_concentration_and_its_three_month_lag():
    months = pd.period_range("2015-01", "2018-12", freq="M")
    total = np.full(len(months), 100.0)
    count = np.full(len(months), 20.0)
    reports = {p for p in months if p.month in (2, 5, 8, 11)}
    total[[i for i, p in enumerate(months) if p in reports]] = 200.0
    m = pd.Period("2018-07", "M")
    got = rule.concentration(total, count, months, reports, m, 12)
    assert got == pytest.approx(4 * 200 / (4 * 200 + 8 * 100))
    # the window ends with month m-4 (2018-03): later volume does not enter
    changed = total.copy()
    changed[months.get_loc(pd.Period("2018-04", "M")):] = 1e9
    assert rule.concentration(changed, count, months, reports, m, 12) == pytest.approx(got)
    changed = total.copy()
    changed[months.get_loc(pd.Period("2018-03", "M"))] = 1e9
    assert rule.concentration(changed, count, months, reports, m, 12) < got
    # a short month, a missing release month or too little history give no C
    short = count.copy()
    short[months.get_loc(pd.Period("2017-09", "M"))] = 14
    assert np.isnan(rule.concentration(total, short, months, reports, m, 12))
    fewer = reports - {pd.Period("2017-05", "M")}
    assert np.isnan(rule.concentration(total, count, months, fewer, m, 12))
    assert np.isnan(rule.concentration(total, count, months, reports, m, 48))


def month_table():
    rows = []
    for k, (col, c, expected) in enumerate([
            ("BBB", 0.9, True), ("S:AAA", 0.9, True), ("CCC", 0.8, False), ("DDD", 0.2, False),
            ("EEE", 0.1, True), ("FFF", 0.3, False), ("GGG", 0.4, False), ("HHH", 0.3, False),
            ("III", 0.2, False), ("JJJ", 0.1, False), ("KKK", 0.95, False), ("LLL", np.nan, True)]):
        rows.append({"col": col, "cik": str(k), "regular": True, "expected": expected, "c1": c,
                     "c4": c, "d": 10})
    return pd.DataFrame(rows)


def test_book_control_and_all_expected():
    got = rule.picks(month_table(), 1)
    # the 80th percentile of the eleven C is 0.9: KKK, BBB, AAA; ties by ticker, not by column
    assert got["book"] == ["S:AAA", "BBB"]
    assert got["control"] == ["KKK"]
    assert got["expected"] == ["BBB", "S:AAA", "EEE", "LLL"]


def test_weights_are_dated_d_and_filled_at_the_close_of_l():
    panel = report.made_up_panel()
    sched = rule.schedule(panel)
    index = panel.prices.index
    frame = rule.weights(sched, index, 1)
    assert len(frame)
    decided = frame.index[:-1]
    for day in decided:
        pos = index.get_loc(day)
        assert index[pos + 1].month != index[pos + 2].month  # L is the last session of m-1
    row = frame.loc[decided[0]]
    assert set(row[row > 0]) == {rule.EACH}
    assert (frame.loc[index[-2]] == 0).all()                  # sold at the last close
    got = engine.run_weights(panel, frame, engine.Costs(bps=15), cash="tbill", info=None,
                             lag=1, missing="hold", register=False,
                             delisting={"SYN059": -0.55})
    held = got.held
    first = decided[decided >= panel.eval_start][0]
    filled = index.get_loc(first) + 1
    names = frame.loc[first][frame.loc[first] > 0].index
    after = held.loc[index[filled + 1]]
    assert (after[names] > 0).all()                           # held from the close of L
    # the control holds as many names as the book, and all_expected its exposure
    control = rule.weights(sched, index, 1, "control")
    everyone = rule.weights(sched, index, 1, "expected")
    # never more than the book; fewer only where the top fifth has too few non-announcers
    assert ((control > 0).sum(axis=1).loc[decided] <= (frame > 0).sum(axis=1).loc[decided]).all()
    assert everyone.sum(axis=1).loc[decided].to_numpy() == pytest.approx(
        frame.sum(axis=1).loc[decided].to_numpy())


def test_whole_shares_never_exceed_the_target():
    panel = report.made_up_panel()
    frame = rule.weights(rule.schedule(panel), panel.prices.index, 1)
    nav = pd.Series(1.0, index=panel.prices.index[panel.prices.index >= panel.eval_start])
    out = rule.whole_share_weights(frame, panel.extra["raw"], nav, 100000.0)
    assert (out.to_numpy() <= frame.to_numpy() + 1e-12).all() and out.to_numpy().sum() > 0


def test_the_pooled_reading():
    months = pd.DataFrame({
        "month": [pd.Period("2018-01", "M")] * 3 + [pd.Period("2018-02", "M")] * 3,
        "regular": True, "expected": [True, False, False] * 2,
        "ret": [0.05, 0.01, 0.03, 0.00, 0.02, 0.02]})
    got = rule.versus_non(months)
    assert got["pooled_mean"] == pytest.approx((0.03 - 0.02) / 2) and got["months"] == 2


def test_the_probe_passes_and_reacts():
    got = report.probe(report.made_up_panel(), cuts=4)
    assert got["ok"], got["message"]


def test_the_whole_path_on_made_up_data():
    pre = prereg.load(report.CANDIDATE)
    out = run_locked.smoke_test(pre)
    assert not out["errors"]
    assert out["readings"]["all_regular"]["pooled_mean"] > 0
    assert out["hindsight"]["share_of_expected_with_a_release_in_m"] > 0.8
    verdict = run_locked.judge(out, out)
    assert verdict["1_would_be_falsified"] is False
    large = run_locked.smoke_test(pre, "large", pre.replication[0].costs)
    assert run_replication.judge(large)["4_falsified"] is False
