"""The shared record layer (quantdesk/evidence.py): conventions, disclosure, verdict, writing."""

import json

import numpy as np
import pandas as pd
import pytest

from quantdesk import evidence as ev
from quantdesk import lab, report, store
from quantdesk import validation as va

IDX = pd.bdate_range("2018-01-02", periods=1500)


@pytest.fixture
def world(monkeypatch, tmp_path):
    """No price store: constant T-bill return, random benchmark, empty history."""
    rng = np.random.default_rng(1)
    spy = pd.Series(rng.normal(0.0004, 0.01, len(IDX)), index=IDX)
    monkeypatch.setattr(ev, "tbill", lambda ix: pd.Series(1e-4, index=pd.DatetimeIndex(ix)))
    monkeypatch.setattr(ev, "benchmark", lambda s: spy)
    monkeypatch.setattr(ev, "SNAP", tmp_path / "snap")
    monkeypatch.setattr(ev, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(ev, "REGISTRY", tmp_path / "registry.csv")
    return spy


def make(spy, weight=0.3, names=("SPY",), seed=0):
    rng = np.random.default_rng(seed)
    held = pd.DataFrame({n: weight / len(names) for n in names}, index=IDX)
    gross = weight * spy + pd.Series(rng.normal(2e-4, 0.002, len(IDX)), index=IDX)
    cost = pd.Series(1e-5, index=IDX)
    return ev.BookPath.from_weights(held, gross, cost)


def spec(**kw):
    d = dict(id="mom_rot_sectors", name="n", family="f", universe="u", metric="sharpe",
             benchmark="SPY", selection="walk_forward", out_of_sample="unseen years",
             execution="signal t-1, fill t", n_trials=5, correction="was wrong", command="c")
    return ev.Spec(**{**d, **kw})


def flags(cut="2022-01-01"):
    return pd.Series(1, index=IDX), pd.Series((IDX >= cut).astype(int), index=IDX)


def test_cash_and_cost_convention(world):
    p = make(world, 0.3)
    r = p.ret()
    pd.testing.assert_series_equal(r, p.gross + 0.7 * 1e-4 - 1e-5, check_names=False)
    assert np.allclose(p.ret(2.0), r - p.cost) and np.allclose(p.ret(0.0), r + p.cost)


def test_short_proceeds_earn_nothing_and_leverage_is_financed(world):
    z = pd.Series(0.0, index=IDX)
    ls = ev.BookPath.from_weights(pd.DataFrame({"A": 0.5, "B": -0.5}, index=IDX), z, z)
    assert np.allclose(ls.interest(), 0.5e-4) and np.allclose(ls.exposure, 1.0)
    lev = ev.BookPath.from_weights(pd.DataFrame({"A": 2.0}, index=IDX), z, z)
    assert (lev.interest() < -1e-4).all()


def test_concat_charges_the_switch_once_and_refuses_overlap(world):
    p = make(world)
    a, b = p.loc(None, IDX[99]), p.loc(IDX[100], None)
    j = ev.concat([a, b], [0.0, 0.001])
    d = j.cost - p.cost
    assert d.iloc[100] == pytest.approx(0.001) and d.drop(IDX[100]).abs().max() < 1e-15
    with pytest.raises(ValueError):
        ev.concat([a, p])


def test_disclosure_flags_a_single_fund_and_not_a_basket(world):
    assert not ev.disclosure(make(world))["publish_daily"]
    assert ev.disclosure(make(world, 0.3, ("A", "B", "C")))["publish_daily"]
    held = pd.DataFrame({"A": 0.0, "B": 0.5, "C": 0.5}, index=IDX)
    held.iloc[10:35] = [1.0, 0.0, 0.0]                 # 25 days in a row: rebuildable
    z = pd.Series(0.0, index=IDX)
    d = ev.disclosure(ev.BookPath.from_weights(held, z, z))
    assert d["longest_run_days"] == 25 and not d["publish_daily"]


def test_record_is_consistent_and_loads_in_the_lab(world, tmp_path):
    p = make(world, 0.6, ("A", "B", "C"))
    o, h = flags()
    tr = [{"params": {"a": i}, "sharpe": 0.1 * i} for i in range(5)]
    s = ev.write(spec(), p, oos=o, holdout=h, trials=tr, upper_bound={"point": 9.0, "label": "x"})
    d = ev.SNAP / ev.RUN / "mom_rot_sectors"
    df = pd.read_csv(d / "returns.csv", index_col=0, parse_dates=True)
    head = df[(df.oos == 1) & (df.holdout == 0)]
    assert va.annual_sharpe(head.ret - head.rf) == pytest.approx(s["point"], abs=1e-5)
    assert va.annual_sharpe(head.ret_2x - head.rf) == pytest.approx(s["double_cost"], abs=1e-5)
    costs = {c["cost_mult"]: c for c in json.loads((d / "costs.json").read_text())}
    assert costs[1.0]["sharpe"] == pytest.approx(s["point"], abs=1e-9)
    assert costs[2.0]["headline_metric"] == pytest.approx(s["double_cost"], abs=1e-9)
    t = json.loads((d / "trials.json").read_text())
    sh = [x["sharpe"] for x in t["trials"]]
    again = va.deflated_sharpe(head.ret - head.rf, sh, n_trials=5)
    assert again == pytest.approx(s["deflated_sharpe_trial_spread"], abs=1e-5)
    # five near-identical settings: the spread of skill-less estimates is larger and counts
    assert s["deflated_sharpe"] == s["deflated_sharpe_null_variance"] < again
    idx, sheets = lab.build_all(ev.SNAP, tmp_path / "log.csv", {"series": {"SPY": world}}, 50)
    row = idx["strategies"][0]
    assert row["has_tearsheet"] and row["audit"]["verdict"] == "hold"
    blk = sheets["mom_rot_sectors"]["periods"]["oos"]["strategy"]
    assert blk["sharpe_excess"] == pytest.approx(s["point"], abs=1e-5)


def test_withheld_record_has_no_daily_file_but_a_tearsheet(world, tmp_path):
    o, h = flags()
    ev.write(spec(), make(world, 1.0), oos=o, holdout=h, trials=[])
    d = ev.SNAP / ev.RUN / "mom_rot_sectors"
    assert not (d / "returns.csv").exists()
    text = (d / "tearsheet.json").read_text()
    assert json.loads(text)["curves"] is None and len(text) < 60_000
    idx, sheets = lab.build_all(ev.SNAP, tmp_path / "log.csv", None, 50)
    assert idx["strategies"][0]["has_tearsheet"] and sheets["mom_rot_sectors"]["daily_withheld"]
    assert [p["id"] for p in idx["risk_return"]["points"]] == ["mom_rot_sectors"]


def test_frozen_parameters_are_reported_in_sample_and_never_pass(world):
    o, h = flags()
    with pytest.raises(ValueError):
        ev.write(spec(selection="frozen_in_sample"), make(world), oos=o, holdout=h, trials=[])
    s = ev.write(spec(selection="frozen_in_sample"), make(world), oos=h, holdout=h, trials=[])
    assert s["in_sample"] and s["verdict"] != "pass"
    df_period = s["period"]
    assert df_period[0] == str(IDX[0].date()) and df_period[1] < "2022-01-01"


def test_lag0_needs_a_reason_to_be_tradable(world):
    o, h = flags()
    with pytest.raises(ValueError):
        ev.write(spec(lag=0), make(world), oos=o, holdout=h, trials=[])


def test_verdict_rule():
    h = dict(point=0.8, lo=0.1, hi=1.2, double_cost=0.7, alpha_ann=0.03, alpha_t=2.5,
             excess_sharpe=0.8)
    kw = dict(dsr=0.96, holdout={"point": 0.5}, tradable=True, selection="walk_forward",
              has_benchmark=True)
    assert ev.verdict(h, "sharpe", **kw)[0] == "pass"
    assert ev.verdict(h, "sharpe", **{**kw, "tradable": False})[0] == "inconclusive"
    assert ev.verdict({**h, "alpha_ann": -0.01}, "sharpe", **kw)[0] == "lags_benchmark"
    assert ev.verdict({**h, "lo": -0.1}, "sharpe", **kw)[0] == "no_edge"
    assert ev.verdict({**h, "point": -0.1}, "sharpe", **kw)[0] == "loses"
    assert ev.verdict({**h, "point": -0.1}, "information_ratio", **kw)[0] == "lags_benchmark"


def test_overlay_must_beat_the_strategy_it_changes():
    h = dict(point=0.8, lo=0.1, hi=1.2, double_cost=0.7, alpha_ann=0.03, alpha_t=2.5,
             excess_sharpe=0.8)
    kw = dict(dsr=0.96, holdout={"point": 0.5}, tradable=True, selection="walk_forward",
              has_benchmark=False)
    assert ev.verdict(h, "sharpe", **kw, base={"diff": 0.2, "diff_lo": 0.1})[0] == "pass"
    assert ev.verdict(h, "sharpe", **kw, base={"diff": 0.1, "diff_lo": -0.1})[0] == "no_edge"
    assert ev.verdict(h, "sharpe", **kw, base={"diff": -0.1, "diff_lo": -0.3})[0] == (
        "lags_benchmark")


def test_cost_columns_can_be_left_out(world):
    o, h = flags()
    p = make(world, 0.6, ("A", "B", "C"))
    s = ev.write(spec(hide_costs="They would give away a price."), p, oos=o, holdout=h, trials=[])
    df = pd.read_csv(ev.SNAP / ev.RUN / "mom_rot_sectors" / "returns.csv")
    assert not {"ret_2x", "ret_gross"} & set(df.columns) and s["double_cost"] is not None


def test_daily_file_can_be_withheld_for_a_stated_reason(world):
    o, h = flags()
    s = ev.write(spec(withhold_daily="Costs per share give prices away."),
                 make(world, 0.6, ("A", "B", "C")), oos=o, holdout=h, trials=[])
    d = ev.SNAP / ev.RUN / "mom_rot_sectors"
    assert not s["daily_file"] and not (d / "returns.csv").exists()
    assert json.loads((d / "tearsheet.json").read_text())["withheld_note"].startswith("Costs per")


def test_the_private_clone_gets_what_the_record_withholds(world, tmp_path, monkeypatch):
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_PRIVATE_REPO", str(clone))
    monkeypatch.setattr(ev, "SNAP", tmp_path / "history" / "snapshots")
    o, h = flags()
    p = make(world, 0.6, ("A", "B", "C"))
    ev.write(spec(hide_costs="They would give away a price."), p, oos=o, holdout=h, trials=[])
    assert not (clone / "records").exists()            # a public daily file: nothing to keep apart
    ev.write(spec(hide_costs="They would give away a price.", withhold_daily="Costs per share."),
             p, oos=o, holdout=h, trials=[])
    public = ev.SNAP / ev.RUN / "mom_rot_sectors"
    kept = pd.read_csv(clone / "records" / ev.RUN / "mom_rot_sectors" / "returns.csv")
    assert not (public / "returns.csv").exists()
    assert {"ret_2x", "ret_gross"} <= set(kept.columns)
    assert np.allclose(kept["ret"], p.ret())


def test_register_is_append_only_and_skips_duplicates(world):
    r = {"candidate": "a", "params": {"x": 1}, "period": "dev", "result_sharpe": 0.5}
    assert ev.register([r]) == 1 and ev.register([r]) == 0


def test_every_strategy_with_a_record_has_an_audit_verdict():
    ids = {p.parent.name for p in (ev.ROOT / "history" / "snapshots").glob("*/*/summary.json")}
    for sid in ids:
        v = ev.audit_verdict(sid)
        assert v["verdict"] in ("improve", "hold", "retire") and len(v["reason"]) > 15


def test_rf_column_is_in_the_contract():
    assert "rf" in report.RETURN_COLUMNS and store.trading_days
