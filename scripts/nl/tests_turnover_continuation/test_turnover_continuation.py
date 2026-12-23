"""turnover_continuation on made-up data only."""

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
from bench import engine, prereg  # noqa: E402

from tests_turnover_continuation import report, rule, run_locked, run_replication  # noqa: E402


def test_turnover_over_21_sessions_on_the_filing_day_basis():
    cum = np.ones(100)
    cum[90:] = 2.0                                    # a 2:1 split at row 90
    volume = np.where(np.arange(100) >= 90, 2000.0, 1000.0)
    volume[:79] = 5000.0                              # before t-20: not used
    assert rule.turnover_1m(volume, cum, 1e6, 50, 99) == pytest.approx(1e-3)
    assert rule.turnover_1m(volume, cum, 2e6, 95, 99) == pytest.approx(1e-3)
    few = np.where(np.arange(100) < 87, np.nan, 1000.0)          # 13 sessions
    assert np.isnan(rule.turnover_1m(few, cum, 1e6, 50, 99))
    few[86] = 1000.0                                             # 14
    assert np.isfinite(rule.turnover_1m(few, cum, 1e6, 50, 99))


def test_momentum_needs_the_full_year():
    level = np.arange(1.0, 301.0)
    assert rule.momentum(level, 299) == pytest.approx(level[278] / level[47] - 1)
    level[100] = np.nan
    assert np.isnan(rule.momentum(level, 299))
    assert np.isnan(rule.momentum(level, 100))


def month(n=20):
    x = np.arange(n, dtype=float)
    return rule.Month(0, np.arange(n), x, x[::-1].copy(), x.copy(), x.copy(), x + 1.0,
                      x % 2 == 0, {})


def test_two_step_sort():
    names = np.array([f"n{k:02d}" for k in range(20)])
    mo = month()                                      # TO1 rises, R falls with the number
    assert set(rule.pick(names, mo, "base", 0.4)) == set(range(12, 20))
    assert set(rule.pick(names, mo, "book", 0.4)) == {12, 13}      # ceil(0.2 * 8), highest R
    assert set(rule.pick(names, mo, "control", 0.4)) == {18, 19}
    assert set(rule.pick(names, mo, "industry", 0.4)) == {18, 19}
    assert set(rule.pick(names, mo, "plain", 0.4)) == {0, 1}       # highest R in all of U
    assert set(rule.pick(names, mo, "momentum", 0.4)) == {18, 19}
    assert len(rule.pick(names, mo, "book", 0.2)) == 1
    tied = rule.Month(0, np.arange(20), np.zeros(20), np.zeros(20), np.zeros(20), np.zeros(20),
                      np.ones(20), np.zeros(20, bool), {})
    assert list(rule.pick(names, tied, "book", 0.2)) == [0]        # ties by name
    assert len(rule.without_tech(mo).cols) == 10


def test_weights_sit_on_the_month_end_and_fill_a_day_later():
    panel = report.made_up_panel()
    m, _, months = rule.build(panel, "SYN_SPY")
    weights = rule.weights_of(m, months, "book", 0.4)
    assert set(weights.index) <= set(panel.prices.index[report.base_report.month_ends(
        panel.prices.index)])
    assert weights.sum(axis=1).to_numpy() == pytest.approx(1.0)
    vw = rule.weights_of(m, months, "value_weighted", 0.4)
    assert vw.sum(axis=1).to_numpy() == pytest.approx(1.0)
    assert ((vw > 0) == (weights > 0)).all().all()
    got = engine.run_weights(panel, weights, engine.Costs(bps=5.0), cash="tbill", info=None,
                             lag=1, missing="hold", delisting=report.DELISTING)
    first = weights.index[weights.index >= pd.Timestamp("2010-12-31")][0]
    fill = panel.prices.index[panel.prices.index.get_loc(first) + 1]
    held = got.held.abs().sum(axis=1)
    assert held.loc[fill:].iloc[1] > 0.9
    assert (held.loc[:fill].iloc[:-1] == 0).all()


def test_look_ahead_probe_on_made_up_data():
    panel = report.made_up_panel(names=40, last="2012-06-29")
    rows = report.probe_all(panel, bench="SYN_SPY", cuts=3,
                            books=("book", "momentum", "value_weighted"))
    assert all(r["ok"] for r in rows), [r["message"] for r in rows]


def test_every_locked_and_replication_row_passes_the_grid_check():
    pre = prereg.load(report.CANDIDATE)
    rows = run_locked.smoke_test(pre)
    assert len(rows) == run_locked.N_ROWS
    assert all(r.params["grid"] == pre.grid for r in rows)
    run_replication.check_grid(pre, run_replication.info_of("test"))
    assert len(run_replication.reading(run_replication.made_up())["_path"]) > 100
