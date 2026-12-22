"""scripts/corrections/rotation.py on synthetic prices (no store): no look-ahead in the
walk-forward or the nested walk-forward, the record path equals the simulator, switch costs."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts" / "corrections"), str(ROOT / "scripts")]

import research_momentum_rotation as RM  # noqa: E402
import rotation as rot  # noqa: E402

from quantdesk import store  # noqa: E402
from quantdesk.strategies import momentum_rotation as MR  # noqa: E402

CUT = pd.Timestamp("2016-03-31")
RATES = pd.Series(2.0, index=pd.bdate_range("2011-12-01", "2019-01-31"))
AXES = {"signal": ["mom_6_1", "mom_3_1"], "top_n": [2, 3, 4], "overlay": ["none", "trend_200"],
        "buffer": [1.0, 2.0]}
FROZEN = {"signal": "mom_6_1", "top_n": 3, "weighting": "equal", "rebalance": "monthly",
          "buffer": 1.0, "overlay": "none"}
SPEC = {"universe": "synthetic", "benchmark": "SPY", "start": "2012-06-01",
        "base": {"signal": "mom_6_1", "top_n": 3}, "design": AXES}


def config() -> dict:
    cfg = yaml.safe_load(RM.CONFIG.read_text())
    cfg["validation"]["train_years"] = 2.0
    cfg["dev_end"], cfg["holdout_start"] = "2017-12-31", "2018-01-01"
    return cfg


def data(later_seed: int | None = None) -> RM.Data:
    """Eight random shares and a benchmark; ``later_seed`` replaces everything after CUT."""
    idx = pd.bdate_range("2012-01-02", "2018-12-31")
    names = list("ABCDEFGH")
    rng = np.random.default_rng(0)
    r = rng.normal(np.linspace(-0.0002, 0.0012, len(names)), 0.015, (len(idx), len(names)))
    b = rng.normal(0.0003, 0.01, len(idx))
    if later_seed is not None:
        later = idx > CUT
        other = np.random.default_rng(later_seed)
        r[later] = other.normal(0.0, 0.03, (later.sum(), len(names)))
        b[later] = other.normal(0.0, 0.03, later.sum())
    d = RM.Data.__new__(RM.Data)
    d.index, d.spec, d.stock = idx, SPEC, False
    d.close = pd.DataFrame(100 * np.cumprod(1 + r, axis=0), idx, names)
    d.rets = d.close.pct_change(fill_method=None)
    d.member = pd.DataFrame(True, idx, names)
    d.start = pd.Timestamp(SPEC["start"])
    bench = pd.Series(100 * np.cumprod(1 + b), idx, name="SPY")
    d.market = d.trend_bench = bench
    d.bench = {"SPY": bench.pct_change().fillna(0.0)}
    d.rf = MR.tbill_daily(RATES, idx)
    d.ew = MR.ew_returns(d.close, d.member)
    d._scores = {}
    return d


@pytest.fixture(autouse=True)
def rates(monkeypatch):
    monkeypatch.setattr(store, "read_rates", lambda *a, **k: RATES)


def walk(d: RM.Data):
    run = rot.LagRunner(d, config(), 1)
    wf = rot.walk_forward(run, AXES, FROZEN, d.bench["SPY"])
    path, holdout = rot.record_path(run, wf, FROZEN)
    return run, wf, path, holdout


def test_record_path_equals_the_simulator_and_costs_double():
    run, wf, path, holdout = walk(data())
    assert rot.check_against_simulator(run, wf, FROZEN, path) < 1e-9
    assert (path.ret(2.0) <= path.ret() + 1e-15).all()
    assert path.index[0] == wf["folds"]["test_start"].iloc[0]
    assert holdout[holdout == 1].index[0] >= pd.Timestamp("2018-01-01")
    assert path.reveals is not None


def test_walk_forward_choices_ignore_later_data():
    _, wf_a, path_a, _ = walk(data())
    _, wf_b, path_b, _ = walk(data(later_seed=7))
    a, b = wf_a["folds"], wf_b["folds"]
    before = a["test_start"] <= CUT
    assert before.sum() >= 2
    assert a.loc[before, "params"].tolist() == b.loc[before, "params"].tolist()
    pd.testing.assert_series_equal(path_a.ret().loc[:CUT], path_b.ret().loc[:CUT])
    assert not path_a.ret().loc[CUT:].equals(path_b.ret().loc[CUT:])


def test_nested_walk_forward_ignores_later_data():
    out = []
    for d in (data(), data(later_seed=7)):
        run = rot.LagRunner(d, config(), 1)
        out.append(rot.nested_walk_forward(run, d.bench["SPY"], FROZEN))
    a, b = out
    n = sum(f["train"][1] <= CUT for f in a["folds"])
    assert n >= 2
    for x, y in zip(a["folds"][:n], b["folds"][:n], strict=True):
        assert (x["params"], x["axes"]) == (y["params"], y["axes"])
    pd.testing.assert_series_equal(a["path"].ret().loc[:CUT], b["path"].ret().loc[:CUT])


def test_decision_uses_prices_up_to_the_day_before():
    d = data()
    day = MR.rebalance_dates(d.index)[20]
    changed = data()
    changed.close.loc[day, "A"] *= 3.0
    for c in ("signal", "weighting"):
        assert c in FROZEN
    params = {**FROZEN, "weighting": "inv_vol", "overlay": "trend_200"}
    a = rot.LagRunner(d, config(), 1).rotation(params).targets
    b = rot.LagRunner(changed, config(), 1).rotation(params).targets
    pd.testing.assert_frame_equal(a.loc[:day], b.loc[:day])


def test_switch_cost_only_when_the_settings_change():
    run = rot.LagRunner(data(), config(), 1)
    a, b, c = pd.Timestamp("2015-01-01"), pd.Timestamp("2015-06-30"), pd.Timestamp("2015-12-31")
    second = pd.Timestamp("2015-07-01")
    other = {**FROZEN, "top_n": 2}
    same = rot.stitch(run, [(FROZEN, a, b), (FROZEN, second, c)])
    changed = rot.stitch(run, [(FROZEN, a, b), (other, second, c)])
    free = rot.stitch(run, [(FROZEN, a, b), (other, second, c)], [True, False])
    assert same.cost.loc[second] == rot.book(run, FROZEN, second, c).cost.iloc[0]
    assert free.cost.loc[second] == rot.book(run, other, second, c).cost.iloc[0]
    assert changed.cost.loc[second] - free.cost.loc[second] == pytest.approx(0.001)
