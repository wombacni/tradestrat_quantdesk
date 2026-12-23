"""short_term_mix on made-up data only."""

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
from tests_reversal_lowturn import rule as rl  # noqa: E402

from tests_short_term_mix import report, rule, run_locked, run_replication  # noqa: E402


def test_percentile_ranks_and_ties():
    assert rule.percentile(np.array([3.0, 1.0, 2.0])) == pytest.approx([5 / 6, 1 / 6, 0.5])
    assert rule.percentile(np.array([1.0, 1.0, 2.0, np.nan]))[:3] == pytest.approx(
        [1 / 3, 1 / 3, 5 / 6])


def test_signs_of_reversal_momentum_and_own_risk():
    ret = np.array([0.1, 0.0, 0.0, 0.0, 0.0, -0.1, -0.2, -0.2, -0.2, -0.2])
    industry = np.array([1] * 5 + [2] * 5)
    irr, level = rl.industry_relative(ret, industry, industry)
    a = -irr
    assert a[0] < 0 < -irr[5] or a[0] < a[1]          # the winner of its group ranks low
    b = rule.industry_momentum(ret, industry, industry, level)
    assert b[0] == pytest.approx(0.02) and b[0] > b[5]   # the better industry ranks high
    rng = np.random.default_rng(0)
    bench = 100 * np.cumprod(1 + np.r_[0, rng.normal(0, 0.01, 21)])
    calm = 2 * bench                                   # pure index exposure: no own risk
    wild = 100 * np.cumprod(1 + np.r_[0, rng.normal(0, 0.05, 21)])
    d = rule.own_risk(np.column_stack([calm, wild]), bench)
    assert d[0] == pytest.approx(0, abs=1e-12) and d[1] < d[0]


def test_seasonality_sign_and_neutral_rank():
    r = np.full((140, 4), 0.01)
    month = 130
    for k in range(1, 11):
        r[month - 12 * k, 0] = 0.05                    # stock 0 is strong in this month
        r[month - 12 * k, 1] = -0.03
    r[: month - 48, 3] = np.nan                        # four years only
    c = rule.seasonality(r, month, np.arange(4))
    assert c[0] > c[2] > c[1] and np.isnan(c[3])
    # nothing from month-11 on is read
    other = r.copy()
    other[month - 11 :] = 9.0
    assert rule.seasonality(other, month, np.arange(4)) == pytest.approx(c, nan_ok=True)
    raw = {"A": np.array([4.0, 3, 2, 1]), "B": np.zeros(4), "C": c, "D": np.zeros(4),
           "IRR": np.array([1.0, 2, 3, 4])}
    score = rule.scores_of(raw)
    assert np.isnan(score["C"][3])
    assert score["composite"][3] == pytest.approx((score["A"][3] + 0.5 + 0.5 + 0.5) / 4)
    assert score["composite"][0] > score["composite"][1]
    assert score["composite_irr"] == pytest.approx(score["composite"])   # IRR = -A here


def test_holding_band():
    names = np.array([f"n{k:02d}" for k in range(20)])
    score = np.arange(20, 0, -1, dtype=float)          # n00 best
    first = rule.hold(names, score, set())
    assert list(first) == [0, 1]                       # top tenth
    held = {"n05", "n09", "n10", "n19"}
    after = rule.hold(names, score, held)
    assert list(after) == [0, 1, 5, 9]                 # first half = positions 0..9
    assert list(rule.hold(names, score, held, band=False)) == [0, 1]
    nan = score.copy()
    nan[0] = np.nan                                    # no value: not ranked, not kept
    assert 0 not in rule.hold(names, nan, {"n00"})
    assert list(rule.hold(names, np.ones(20), set())) == [0, 1]   # ties by name


def test_weights_on_month_ends_filled_a_day_later():
    panel = report.made_up_panel()
    m = rule.market_of(panel, "SYN_SPY")
    crosses = rule.cross_sections(m)
    weights = rule.weights_of(m, crosses, "book")
    assert len(weights) and weights.sum(axis=1).to_numpy() == pytest.approx(1.0)
    assert any(c.counts.get("with_seasonality", 0) > 0 for c in crosses)
    got = engine.run_weights(panel, weights, engine.Costs(bps=5.0), cash="tbill", info=None,
                             lag=1, missing="hold", delisting=report.DELISTING)
    start = panel.prices.index.get_loc(weights.index[0])
    held = got.held.abs().sum(axis=1)
    before = held.loc[: panel.prices.index[start + 1]]
    assert not len(before) or before.iloc[-1] == 0
    assert held.loc[panel.prices.index[start + 2] :].iloc[0] > 0.9
    sizes = [len(h) for h in rule.holdings(m, crosses, "book")]
    full = [len(h) for h in rule.holdings(m, crosses, "full")]
    assert sum(sizes) >= sum(full)


def test_look_ahead_probe_on_made_up_data():
    panel = report.made_up_panel(names=30, last="2012-06-29")
    rows = report.probe_all(panel, bench="SYN_SPY", cuts=3, books=("book", "c"))
    assert all(r["ok"] for r in rows), [r["message"] for r in rows]


def test_the_whole_locked_and_replication_path_on_made_up_data():
    pre = prereg.load(report.CANDIDATE)
    run_locked.smoke_test(pre)                         # checks every row as a locked row
    for name in run_replication.SETS:
        out = run_replication.reading(name, run_replication.made_up(name))
        assert isinstance(out["_path"], pd.DataFrame) and len(out["_path"]) > 100
        for info in run_replication.rows(pre, name, "reader"):
            report.check_row(report.stand_in(pre, "replication"), info)


def test_a_row_without_the_grid_is_refused():
    pre = prereg.load(report.CANDIDATE)
    fake = report.stand_in(pre, "locked")
    fake.grid = {"x": [1]}
    info = engine.RunInfo("t", report.CANDIDATE, "H1", "locked", {"book": "book"})
    with pytest.raises(ValueError):
        report.check_row(fake, info)
