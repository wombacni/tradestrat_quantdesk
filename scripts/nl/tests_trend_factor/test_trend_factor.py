"""trend_factor on made-up prices: signals, fits, timing, look-ahead, abroad, OSAP."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
os.environ.setdefault("QUANTDESK_NL_ROOT", tempfile.mkdtemp())   # no real registry

from tests_mom_div import nyse_calendar  # noqa: E402

from tests_trend_factor import report, rule, run_replication  # noqa: E402


@pytest.fixture(scope="module")
def model():
    panel = report.made_up_trend()
    books, got = rule.us_books(panel, report.MADE_UP_BENCH)
    return panel, books, got


def test_signals_are_the_normalised_averages_and_need_1000_sessions():
    rng = np.random.default_rng(1)
    level = 100 * np.cumprod(1 + rng.normal(0, 0.01, (1100, 3)), axis=0)
    level[:200, 1] = np.nan                       # starts late
    level[1090:1093, 2] = np.nan                  # 3 missing closes
    rows = np.array([998, 999, 1095])
    a = rule.signals(level, rows)
    assert np.isnan(a[0]).all()                   # 999 sessions are not enough
    assert a[1, 0, 0] == pytest.approx(level[997:1000, 0].mean() / level[999, 0])
    assert a[1, 0, -1] == pytest.approx(level[:1000, 0].mean() / level[999, 0])
    assert np.isnan(a[2, 1]).all()                # series starts after t-999
    assert np.isnan(a[2, 2, 2])                   # window of 10 with 3 holes: below 95%
    assert a[2, 2, -1] == pytest.approx(np.nanmean(level[96:1096, 2]) / level[1095, 2])
    changed = level.copy()
    changed[1000:] *= 7.0
    assert np.array_equal(rule.signals(changed, rows[:2]), a[:2], equal_nan=True)


def test_decision_is_the_second_to_last_session_and_the_fill_the_last():
    planned = nyse_calendar.planned_sessions("2010-01-04", "2012-12-31")
    held = planned.drop(pd.to_datetime(["2012-10-29", "2012-10-30"]))     # the market was shut
    rows = rule.second_to_last_rows(held)
    assert len(rows) == 36
    for i in rows:
        month = held[i].month
        assert held[i + 1].month == month                      # one session is left: the fill
        assert i + 2 == len(held) or held[i + 2].month != month
    assert pd.Timestamp("2012-10-26") in held[rows]


def test_regression_and_the_mean_of_12_use_only_earlier_months(model):
    _, _, got = model
    fitted, coef = got["regressions"], got["coef"]
    row = sorted(coef)[20]
    used = [f for f in fitted if f["row"] <= row][-12:]
    assert used[-1]["row"] == row == coef[row]["latest_end_row"]
    assert np.allclose(coef[row]["smoothed_ols"], np.mean([f["beta"][1:] for f in used], axis=0))
    assert all(f["from_row"] < f["row"] for f in fitted)
    first = sorted(coef)[0]
    assert first == fitted[11]["row"]             # not before the 12th regression
    cut = rule.coefficients([f for f in fitted if f["row"] <= row], [row])
    assert np.array_equal(cut[row]["ridge"], coef[row]["ridge"])


def test_ridge_on_an_expanding_window(model):
    _, _, got = model
    fitted, coef = got["regressions"], got["coef"]
    row = sorted(coef)[30]
    used = [f for f in fitted if f["row"] <= row]
    m = len(used)
    s = np.mean([f["s"] for f in used], axis=0)
    g = np.mean([f["g"] for f in used], axis=0)
    assert coef[row]["months"] == m > 12
    assert np.allclose(coef[row]["ridge"], np.linalg.solve(s + 60 / m * np.eye(11), g))


def test_regression_recovers_a_planted_coefficient():
    rng = np.random.default_rng(2)
    a = rng.normal(1.0, 0.1, (300, 11))
    ret = 0.01 + 0.05 * a[:, 3]
    beta = rule.regression(a, ret)["beta"]
    assert beta[0] == pytest.approx(0.01) and beta[4] == pytest.approx(0.05)


def test_books_and_timing(model):
    panel, books, got = model
    for name in ("smoothed_ols", "ridge", "mom"):
        w = books[name]
        assert np.allclose(w.sum(axis=1), 1.0) and (w.gt(0).sum(axis=1) == 50).all()
    days = got["market"].days
    fill = days[got["scored"][0][0].row + 1]
    assert nyse_calendar.next_session(fill).month != fill.month
    c, scores = got["scored"][0]
    best = rule.top(got["market"].names, c.cols, scores["ridge"])
    assert set(best) == set(got["held"]["ridge"][0][1])
    ranks = report.rank_block(report.rank_table(panel, got))
    assert ranks["months"] > 50 and set(report.falsifiers(ranks)) and ranks["forecast"]["n"]


def test_no_look_ahead(model):
    panel, _, _ = model
    got = report.probe(panel, report.MADE_UP_BENCH, cuts=3)
    assert got["ok"], got["message"]


def test_abroad_and_osap(model):
    _, _, got = model
    foreign = run_replication.made_up_foreign(end="2012-12-31")
    coefs = report.coefficient_table(got)
    out = rule.foreign_model(foreign, coefs)
    assert all(fill > 0 for _, fill in out["months"])
    pooled, by_country = run_replication.foreign_tables(foreign, out)
    assert len(by_country) == 5 and len(pooled)
    round_trip = run_replication.table_from_json(
        {report.day_text(d): {c: {str(k): v for k, v in row[c].items()} for c in rule.CELLS}
         for d, row in coefs.iterrows()})
    assert np.allclose(round_trip[coefs.columns].to_numpy(), coefs.to_numpy())
    osap = run_replication.run_osap(run_replication.made_up_osap(), team="t", prefix="SYN")
    assert osap["verdict"]["falsifier_5"] in (True, False)
    assert isinstance(pooled, pd.DataFrame)
