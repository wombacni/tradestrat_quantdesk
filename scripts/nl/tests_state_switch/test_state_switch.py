"""Tests of state_switch on made-up data only (no file of the real store is read).

    <python> -m pytest -q scripts/nl/tests_state_switch
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import prereg, registry  # noqa: E402

from tests_state_switch import data, report, rule, run_locked, run_replication  # noqa: E402


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path / "ext"))
    return root


@pytest.fixture
def pre(nl_root):
    shutil.copy(ROOT / "docs" / "research" / "next-level" / "prereg" / "state_switch.md",
                nl_root / "docs" / "research" / "next-level" / "prereg")
    return prereg.load("state_switch")


@pytest.fixture(scope="module")
def members():
    return report.made_up_members()


def test_state_needs_confirmation():
    days = pd.bdate_range("2000-01-03", periods=8)
    above = pd.Series([1, 1, 0, 1, 0, 0, 1, 1], index=days, dtype=float)
    one = rule.walk_state(above, 1, days[1])
    two = rule.walk_state(above, 2, days[1])
    assert one.tolist() == [True, False, True, False, False, True, True]
    assert two.tolist() == [True, True, True, True, False, False, True]


def test_state_starts_as_the_side_of_the_first_close():
    days = pd.bdate_range("2000-01-03", periods=4)
    above = pd.Series([1, 0, 0, 0], index=days, dtype=float)
    assert rule.walk_state(above, 2, days[1]).tolist() == [False, False, False]


def test_average_includes_the_last_close():
    x = pd.Series([1.0, 2.0, 3.0, 1.0], index=pd.bdate_range("2000-01-03", periods=4))
    got = rule.above_average(x, 3)
    assert got.iloc[:2].isna().all() and got.iloc[2:].tolist() == [1.0, 0.0]


def test_switch_book_holds_the_right_side(members):
    panel, spec = members
    target, order = rule.fills(panel, spec, "switch", confirm=1)
    state = rule.state_of(panel, spec, 1).shift(1).reindex(target.index)
    stocks = [c for c in target.columns if c.startswith("SYNM")]
    funds = list(spec.names)
    on = state > 0.5
    assert 0 < on.sum() < len(on)                      # both states occur
    assert (target.loc[on, funds] == 0).all().all()
    assert (target.loc[~on, stocks] == 0).all().all()
    held = target.loc[on, stocks]
    assert ((held > 0).sum(axis=1) == 5).all()
    assert np.allclose(held.sum(axis=1), 1.0)
    assert target.loc[~on, funds].isin([0.0, 0.5]).all().all()
    first = target.index[1:][(on.to_numpy()[1:] != on.to_numpy()[:-1])]
    assert order.loc[first].all()                      # every switch is traded


def test_filter_and_index_switch(members):
    panel, spec = members
    switch = rule.fills(panel, spec, "switch", confirm=2)[0]
    filt = rule.fills(panel, spec, "filter", confirm=2)[0]
    qqq = rule.fills(panel, spec, "qqq_switch", confirm=2)[0]
    mom = rule.fills(panel, spec, "momentum")[0]
    on = rule.state_of(panel, spec, 2).shift(1).reindex(switch.index) > 0.5
    stocks = [c for c in switch.columns if c.startswith("SYNM")]
    assert (filt.loc[~on] == 0).all().all()
    pd.testing.assert_frame_equal(filt.loc[on], switch.loc[on])
    pd.testing.assert_frame_equal(switch.loc[on, stocks], mom.loc[on, stocks])
    assert (qqq.loc[on, spec.state] == 1).all()


def test_momentum_list_changes_only_on_month_ends(members):
    panel, spec = members
    target, order = rule.fills(panel, spec, "momentum")
    days = panel.prices.index
    moved = target.index[1:][(target.to_numpy()[1:] != target.to_numpy()[:-1]).any(axis=1)]
    for day in moved:
        following = days[days.get_loc(day) + 1]
        assert following.month != day.month
        assert order.loc[day]


def test_dated_rows(members):
    panel, spec = members
    same = rule.signal(panel, book="switch", confirm_closes=1, form="1540", spec=spec)
    late = rule.signal(panel, book="filter", confirm_closes=1, form="next_day", spec=spec)
    days = panel.prices.index
    assert same.index[0] == days[days.get_loc(spec.start) - 1]
    assert late.index[0] == days[days.get_loc(spec.start) - 2]


def test_probes_pass(members, pre):
    panel, spec = members
    rows = report.probe_all(panel, spec, pre.grid, "1540", cuts=8)
    assert [r for r in rows if not r["ok"]] == []


def test_a_look_ahead_is_caught(members, pre, monkeypatch):
    panel, spec = members
    real = rule.state_of
    monkeypatch.setattr(rule, "state_of", lambda p, s, c: real(p, s, c).shift(-2).ffill())
    rows = report.probe_all(panel, spec, pre.grid, "1540", cuts=8)
    assert any(not r["ok"] for r in rows if r["book"] in ("filter", "switch"))


def test_costs(pre):
    costs = report.costs_of(pre.costs, rule.MAIN)
    assert costs.bps == {"*": 5.0, "QQQ": 2.0, "SPY": 2.0}
    pub = report.costs_of(pre.costs, rule.spec_of(data.SET_PUBLISHED))
    assert pub.bps == {"*": 5.0, "^GSPC": 2.0}


def test_published_panel_keeps_returns_of_other_days():
    days = pd.bdate_range("2000-01-03", periods=6)
    winners = pd.Series(0.01, index=days)
    bars = pd.DataFrame({k: 100.0 for k in ("high", "low", "close")}, index=days.delete(2))
    got = data.published_panel(winners, bars, pd.Series(0.0, index=days), 0.0)
    level = got["prices"][rule.WINNERS]
    assert np.isclose(level.iloc[2] / level.iloc[1], 1.01 ** 2)


def test_smoke_runs_write_no_registry_row(pre):
    run_locked.smoke_test(pre)
    run_replication.smoke_test(pre, data.SET_PUBLISHED)
    run_replication.smoke_test(pre, data.SET_SURVIVORS)
    assert not registry.registry_path().exists()
