"""reversal_lowturn on made-up data only."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402
from bench import engine  # noqa: E402

from tests_reversal_lowturn import data, report, rule  # noqa: E402


def test_industry_relative_falls_back_to_sector_below_five_peers():
    ret = np.arange(12, dtype=float)
    industry = np.array([1] * 6 + [2] * 3 + [3] * 3)
    sector = np.array([1] * 6 + [2] * 6)
    irr, level = rule.industry_relative(ret, industry, sector)
    assert list(level) == [0] * 6 + [1] * 6
    assert irr[0] == pytest.approx(0 - np.mean([1, 2, 3, 4, 5]))
    assert irr[6] == pytest.approx(6 - np.mean([7, 8, 9, 10, 11]))
    irr, level = rule.industry_relative(ret, industry, np.array([1] * 6 + [2] * 3 + [3] * 3))
    assert list(level[6:]) == [2] * 6
    assert irr[6] == pytest.approx(6 - (ret.sum() - 6) / 11)


def test_announcement_adjustment_only_inside_the_window():
    assert list(rule.window_sessions(np.array([50]), 60)) == [49, 50, 51]
    assert list(rule.window_sessions(np.array([60]), 60)) == [59, 60]     # t+1 is not known
    assert list(rule.window_sessions(np.array([39]), 60)) == [40]         # window starts at 40
    assert list(rule.window_sessions(np.array([38, 61]), 60)) == []
    close = np.full(70, 100.0)
    close[50:] = 110.0
    bench = np.full(70, 100.0)
    bench[50:] = 101.0
    x = rule.announcement_return(close, bench, rule.window_sessions(np.array([50]), 60))
    assert x == pytest.approx(0.10 - 0.01)
    assert rule.announcement_return(close, bench, np.zeros(0, dtype=int)) == 0.0


def test_turnover_is_on_the_share_basis_of_the_filing_day():
    cum = np.ones(100)
    cum[70:] = 2.0                                   # a 2:1 split at row 70
    volume = np.where(np.arange(100) >= 70, 2000.0, 1000.0)
    value, n = rule.daily_turnover(volume, cum, 1e6, 50, 99)
    assert n == 63 and value == pytest.approx(1000 / 1e6)
    after, _ = rule.daily_turnover(volume, cum, 2e6, 80, 99)     # count filed after the split
    assert after == pytest.approx(1000 / 1e6)
    assert np.isnan(rule.daily_turnover(np.where(np.arange(100) < 60, np.nan, 1.0), cum, 1.0,
                                        0, 99)[0])


def test_two_step_sort():
    m = type("M", (), {"names": np.array([f"n{k}" for k in range(20)])})()
    cross = rule.Cross(0, np.arange(20), np.arange(20, dtype=float),
                       -np.arange(20, dtype=float), np.arange(20, dtype=float), np.zeros(20), {})
    assert set(rule.select(m, cross, "low", 0.4)) == set(range(8))
    assert set(rule.select(m, cross, "book", 0.4)) == {7, 6}      # ceil(0.2 * 8), lowest S
    assert set(rule.select(m, cross, "control", 0.4)) == {0, 1}
    assert set(rule.select(m, cross, "plain", 0.4)) == {0, 1}     # lowest IRR in all of U
    assert len(rule.select(m, cross, "book", 0.2)) == 1


def test_reaction_day():
    sessions = pd.bdate_range("2014-01-02", "2014-01-31")
    at = pd.Series(pd.to_datetime(["2014-01-10 14:00Z", "2014-01-10 21:30Z",
                                   "2014-01-11 14:00Z"]))
    got = data.reaction_days(at, sessions)["d0"]
    assert list(got.dt.day) == [10, 13, 13]


def test_weights_sit_on_the_month_end_and_fill_a_day_later():
    panel = report.made_up_panel()
    m = rule.market_of(panel, "SYN_SPY")
    crosses = rule.cross_sections(m)
    weights = rule.weights_of(m, crosses, "book", 0.4)
    assert len(weights)
    assert set(weights.index) <= set(panel.prices.index[report.month_ends(panel.prices.index)])
    assert weights.sum(axis=1).to_numpy() == pytest.approx(1.0)
    got = engine.run_weights(panel, weights, engine.Costs(bps=5.0), cash="tbill", info=None,
                             lag=1, missing="hold", delisting=report.DELISTING)
    first = weights.index[weights.index >= pd.Timestamp("2010-12-31")][0]
    held = got.held.abs().sum(axis=1)
    fill = panel.prices.index[panel.prices.index.get_loc(first) + 1]
    assert held.loc[:fill].iloc[-1] == 0 or fill < got.held.index[0]
    assert held.loc[fill:].iloc[1] > 0.9


def test_look_ahead_probe_and_statistics_on_made_up_data():
    panel = report.made_up_panel(names=40, last="2012-06-29")
    rows = report.probe_all(panel, bench="SYN_SPY", cuts=3, books=("book", "plain"))
    assert all(r["ok"] for r in rows), [r["message"] for r in rows]


def test_forward_returns_apply_delisting():
    close = np.full((20, 2), 100.0)
    close[8:, 0] = np.nan
    close[10:, 1] = 110.0
    m = type("M", (), {"close": close})()
    got = rule.forward_returns(m, 5, 12, np.array([0, 1]), -0.30)
    assert got == pytest.approx([-0.30, 0.10])


def test_the_whole_locked_path_on_made_up_data(tmp_path, monkeypatch):
    from bench import prereg

    from tests_reversal_lowturn import run_locked, run_replication

    pre = prereg.load(report.CANDIDATE)
    run_locked.smoke_test(pre)
    for name in run_replication.SETS:
        out = run_replication.reading(name, *run_replication.made_up(name))
        assert len(out["_path"]) > 100
