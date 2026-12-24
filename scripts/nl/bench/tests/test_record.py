import json
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest
from bench import engine, guard, prereg, probes, record, registry, stats, tier, validate
from bench.panel import synthetic_panel
from conftest import git

from quantdesk import lab, private_overlay, report, tearsheet
from quantdesk import validation as qv

#: writing needs the shared record layer (branch research/corrections, amendment A10)
needs_layer = pytest.mark.skipif(record.layer_missing(), reason="quantdesk lacks the record layer")
DAYS = pd.bdate_range("2008-01-02", "2019-12-31")
NAMES = ["SYNA", "SYNB", "SYNC"]
GRID = {"lookback": [21, 63], "top": [1, 2]}
SPLIT = pd.Timestamp("2018-01-01")


def momentum(panel, lookback, top):
    score = panel.prices.pct_change(lookback, fill_method=None)
    weight = (score.rank(axis=1, ascending=False) <= top).astype(float) / top
    return weight.resample("W-FRI").last().reindex(panel.prices.index).dropna()


def panel(start=None, end=None):
    rng = np.random.default_rng(0)
    steps = rng.normal(0.0005, 0.01, (len(DAYS), len(NAMES)))
    prices = pd.DataFrame(100 * np.exp(np.cumsum(steps, axis=0)), DAYS, NAMES).loc[:end]
    return synthetic_panel(prices, rf=pd.Series(0.0001, prices.index), eval_start=start)


def run(start, end, grid=GRID, lag=1):
    return engine.run_grid(panel(start, end), momentum, grid, engine.Costs(bps=5.0),
                           cash="tbill", info=None, lag=lag)


@pytest.fixture(scope="module")
def runs():
    return run(DAYS[100], "2017-12-31"), run(SPLIT, None)


def pre(headline="grid_average"):
    class Pre:
        grid, costs = GRID, {"bps": 5.0}

    Pre.headline = headline
    return Pre


def arguments(out_root, **changes):
    base = {"out_root": out_root, "run": "local-2026-12-22", "name": "Demo momentum",
            "verdict": "inconclusive", "verdict_text": "Made-up data.", "universe": "made up",
            "benchmark": "SPY", "data_source": "synthetic", "command": "pytest",
            "known_biases": ["not real"], "run_date": "2026-12-22", "deflated_sharpe": 0.5,
            "tradable": True}
    return {**base, **changes}


def written(tmp_path, runs, kind="grid_average", **changes):
    dev, locked = runs
    path = validate.headline(pre(kind), dev)
    folder = record.write("demo_rule", path, **arguments(
        tmp_path / "out", locked=locked.average, grid_result=dev, grid=GRID, **changes))
    return folder, path, locked


@needs_layer
@pytest.mark.parametrize("kind", ["grid_average", "walk_forward"])
def test_the_tearsheet_reproduces_point_and_holdout(tmp_path, runs, kind):
    folder, path, locked = written(tmp_path, runs, kind)
    assert folder == tmp_path / "out" / "local-2026-12-22" / "demo_rule"
    rec = report.read_record(folder)
    assert "errors" not in rec
    summary = rec["summary"]
    assert summary["lag"] == 1 == rec["meta"]["lag"]
    assert summary["metric"] == "sharpe" and summary["n_trials"] == 4
    assert summary["point"] == pytest.approx(qv.annual_sharpe(path.daily["excess"]))
    assert summary["double_cost"] == pytest.approx(qv.annual_sharpe(path.daily["excess_2x"]))
    assert summary["double_cost"] < summary["point"]
    assert summary["holdout"]["read_count"] == 1
    assert rec["returns"]["holdout"].sum() == len(locked.average.daily)

    bench = pd.Series(0.0003, DAYS)
    sheet = tearsheet.build_tearsheet(rec, bench, n_boot=200)
    block = sheet["periods"]["oos"]["strategy"]
    assert sheet["headline_block"] == "oos"
    # the excess Sharpe of the page is ours, and the total one is labelled as such
    assert block["sharpe_excess"] == pytest.approx(summary["point"], abs=1e-6)
    assert block["sharpe_excess_lo95"] == pytest.approx(summary["lo"], abs=1e-6)
    assert block["sharpe_excess_hi95"] == pytest.approx(summary["hi"], abs=1e-6)
    assert block["sharpe"] == pytest.approx(summary["total_sharpe"], abs=1e-6)
    assert summary["sharpe_basis"] == "excess" and summary["total_sharpe"] > summary["point"]
    assert sheet["periods"]["holdout"]["strategy"]["sharpe_excess"] == pytest.approx(
        summary["holdout"]["point"], abs=1e-6)
    assert sheet["windows"]["oos"] == summary["period"]
    assert sheet["sensitivity"]["n_rows"] == 4 and sheet["costs"]["x_key"] == "cost_mult"
    assert (sheet["folds"] is None) == (kind == "grid_average")
    assert lab.normalise(summary)["point"] == summary["point"]
    assert lab.scan_runs(tmp_path / "out")["demo_rule"][0]["run"] == "local-2026-12-22"


@needs_layer
def test_returns_are_total_with_the_t_bill_beside_them(tmp_path, runs):
    bench = pd.Series(np.random.default_rng(3).normal(0.0004, 0.01, len(DAYS)), DAYS)
    folder, path, _ = written(tmp_path, runs, benchmark_returns=bench)
    rec = report.read_record(folder)
    head = rec["returns"].iloc[: len(path.daily)]
    for column, ours in (("ret", "net"), ("ret_2x", "net_2x"), ("ret_gross", "pre"),
                         ("rf", "rf")):
        assert np.allclose(head[column], path.daily[ours], atol=1e-7), column
    summary = rec["summary"]
    assert qv.annual_sharpe(head["ret"] - head["rf"]) == pytest.approx(summary["point"], abs=1e-5)
    fit = stats.newey_west_alpha(path.daily["excess"],
                                 bench.reindex(path.daily.index) - path.daily["rf"])
    assert summary["alpha_t"] == pytest.approx(fit["t_alpha"])
    levels = {c["cost_mult"]: c for c in rec["costs"]}
    assert levels[1]["sharpe"] == pytest.approx(summary["point"])
    assert levels[2]["sharpe"] == pytest.approx(summary["double_cost"], abs=1e-9)
    assert levels[1]["cagr"] == pytest.approx(
        np.prod(1 + path.daily["net"]) ** (252 / len(path.daily)) - 1)
    assert levels[0]["sharpe"] > levels[1]["sharpe"] > levels[4]["sharpe"]


# --------------------------------------------------------------------------- disclosure (A10)
def one_name(runs, days):
    """The headline path, with one instrument alone in the book for ``days`` days in a row."""
    path = validate.from_result(runs[0].average)
    held = path.held.copy() * 0 + 0.3
    held.iloc[50:50 + days] = [0.95, 0.02, 0.0]
    return replace(path, held=held)


def test_disclosure_limits(runs):
    assert record.disclosure([one_name(runs, 20)], False)["publish_daily"]
    found = record.disclosure([one_name(runs, 21)], False)
    assert not found["publish_daily"] and found["longest_run_days"] == 21
    assert found["instrument_most_days"] == "SYNA"
    share = record.disclosure([one_name(runs, int(0.2 * len(runs[0].average.daily)))], False)
    assert not share["publish_daily"] and share["share_of_days"] > 0.1
    assert not record.disclosure([one_name(runs, 0)], True)["publish_daily"]  # licensed source


def test_unknown_holdings_are_not_published(runs):
    path = validate.from_result(runs[0].average)
    unknown = record.disclosure([replace(path, held=None)], False)
    assert unknown["checked"] is False and unknown["publish_daily"] is False
    daily = path.daily.copy()
    daily.iloc[5, daily.columns.get_loc("exposure")] = 0.0  # earned something, held nothing:
    inside = record.disclosure([replace(path, daily=daily)], False)  # opened and closed that day
    assert inside["publish_daily"] is False


def test_the_check_is_the_one_of_evidence_py(runs):
    evidence = pytest.importorskip("quantdesk.evidence")
    limits = ("MAX_SHARE", "MAX_RUN", "DOMINANT")
    assert all(getattr(record, k) == getattr(evidence, k) for k in limits)
    rng = np.random.default_rng(0)
    base = validate.from_result(runs[0].average)
    days = base.daily.index
    zero = pd.Series(0.0, days)
    decisions = set()
    for _ in range(40):
        raw = rng.dirichlet([rng.uniform(0.01, 1.0)] * 3, len(days) // 5 + 1)
        held = pd.DataFrame(np.repeat(raw, 5, axis=0)[: len(days)], days, NAMES)
        held[rng.random(len(days)) < 0.2] = 0.0
        ours = record.disclosure([replace(base, held=held)], False)
        flat = held.sum(axis=1) == 0
        daily = base.daily.copy()
        daily["exposure"] = held.sum(axis=1)
        daily.loc[flat, "gross"] = daily.loc[flat, "rf"]
        ours = record.disclosure([replace(base, daily=daily, held=held)], False)
        theirs = evidence.disclosure(evidence.BookPath.from_weights(held, zero, zero))
        for key in ("instrument_most_days", "share_of_days", "longest_run_days",
                    "publish_daily"):
            assert ours[key] == theirs[key], key
        decisions.add(ours["publish_daily"])
    assert decisions == {True, False}


@needs_layer
@pytest.mark.parametrize("why", ["one instrument", "licensed", "asked for"])
def test_a_withheld_record_has_statistics_and_no_daily_file(tmp_path, runs, why):
    path = one_name(runs, 60 if why == "one instrument" else 0)
    changes = {"licensed": {"data_source": "ext/french 48 industries"},
               "asked for": {"statistics_only": True}}.get(why, {})
    folder = record.write("demo_rule", path, **arguments(tmp_path / "out", **changes))
    assert not (folder / "returns.csv").exists()
    sheet = json.loads((folder / "tearsheet.json").read_text())
    assert sheet["curves"] is None and sheet["daily_withheld"]
    summary = report.read_record(folder)["summary"]
    assert summary["daily_file"] is False
    assert sheet["periods"]["oos"]["strategy"]["sharpe_excess"] == pytest.approx(
        summary["point"], abs=1e-6)
    if why != "one instrument":
        with pytest.raises(record.RecordRefused, match="trade log"):
            record.write("demo_two", path, **arguments(
                tmp_path / "out", trades=pd.DataFrame({"id": [1]}), **changes))


@needs_layer
def test_the_daily_file_goes_to_the_private_clone_when_one_is_named(tmp_path, runs, monkeypatch):
    log = pd.DataFrame({"entry_date": ["2010-01-04"], "exit_date": ["2010-01-05"],
                        "entry_price": [1.0], "ret": [0.1]})
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    # made-up data never goes into history/: this test looks only at where the files land
    monkeypatch.setattr(private_overlay, "is_snapshot", lambda folder: True)

    def make(out, **changes):
        return record.write("demo_rule", one_name(runs, 0), **arguments(out, **changes))

    monkeypatch.delenv("QUANTDESK_PRIVATE_REPO", raising=False)
    unset = make(tmp_path / "a", statistics_only=True, private_trades=log)
    assert not (clone / "records").exists()
    monkeypatch.setenv("QUANTDESK_PRIVATE_REPO", str(clone))
    folder = make(tmp_path / "b", statistics_only=True, private_trades=log)
    assert {p.name: p.read_bytes() for p in folder.iterdir()} == {
        p.name: p.read_bytes() for p in unset.iterdir()}       # the public record is the same
    assert not (folder / "returns.csv").exists() and not (folder / "trades.csv").exists()
    kept = clone / "records" / "local-2026-12-22" / "demo_rule"
    assert {"returns.csv", "trades.csv"} <= {p.name for p in kept.iterdir()}


def test_without_the_record_layer_nothing_is_written(tmp_path, runs, monkeypatch):
    monkeypatch.setattr(record, "layer_missing", lambda: True)
    with pytest.raises(record.RecordRefused, match="record layer"):
        record.write("demo_rule", runs[0].average, **arguments(tmp_path / "out"))
    assert not (tmp_path / "out").exists()


@needs_layer
def test_an_existing_record_is_never_overwritten(tmp_path, runs):
    folder, _, _ = written(tmp_path, runs)
    before = (folder / "summary.json").read_text()
    with pytest.raises(record.RecordRefused, match="never overwritten"):
        written(tmp_path, runs, verdict_text="better now")
    assert (folder / "summary.json").read_text() == before


@needs_layer
def test_synthetic_results_stay_out_of_history(tmp_path, runs):
    with pytest.raises(record.RecordRefused, match="history"):
        record.write("demo_rule", runs[0].average, **arguments(tmp_path / "history"))
    assert not (tmp_path / "history").exists()


@needs_layer
def test_refusals(tmp_path, runs):
    dev, locked = runs
    out = tmp_path / "out"
    with pytest.raises(record.RecordRefused, match="upper bound"):
        record.write("demo_rule", run(DAYS[100], "2017-12-31", lag=0).average, **arguments(out))
    with pytest.raises(record.RecordRefused, match="start after"):
        record.write("demo_rule", dev.average, **arguments(out, locked=dev.average))
    with pytest.raises(record.RecordRefused, match="'pass' needs"):
        record.write("demo_rule", dev.average, **arguments(out, verdict="pass"))
    path = validate.from_result(dev.average)
    with pytest.raises(record.RecordRefused, match="365"):
        record.write("demo_rule", replace(path, ppy=365), **arguments(out))
    with pytest.raises(record.RecordRefused, match="must not replace"):
        record.write("demo_rule", path, **arguments(out, extra_summary={"point": 9.0}))
    with pytest.raises(report.RecordError):
        record.write("demo_rule", path, **arguments(out, verdict="great"))
    assert not out.exists()


@needs_layer
def test_real_data_needs_registry_rows_and_takes_the_trial_count_from_them(tmp_path, runs,
                                                                           nl_root):
    git(nl_root, "init", "-q")
    def as_real(result, kind):
        path = validate.from_result(result)
        return replace(path, dataset="some_ds", candidate="cand",
                       settings={**path.settings, "kind": kind})

    real = as_real(runs[0].average, "dev")
    with pytest.raises(record.RecordRefused, match="no registry row"):
        record.write("demo_rule", real, **arguments(tmp_path / "history"))
    info = engine.RunInfo("3B", "cand", "H1", "dev", {"lookback": 21})
    for k in range(3):
        registry.record_run(replace(info, params={"lookback": k}), "some_ds", ("a", "b"), 0.1)
    folder = record.write("demo_rule", real, **arguments(tmp_path / "history"))
    summary = json.loads((folder / "summary.json").read_text())
    assert summary["n_trials"] == 3 and summary["headline_kind"] == "single"
    out = tmp_path / "history"
    with pytest.raises(record.RecordRefused, match="locked_reads"):
        record.write("demo_two", real, **arguments(out, locked=as_real(runs[1].average, "locked")))
    with pytest.raises(record.RecordRefused, match="from a locked panel"):
        record.write("demo_two", real, **arguments(out, locked=as_real(runs[1].average, "dev")))
    with pytest.raises(record.RecordRefused, match="from a dev panel"):
        record.write("demo_two", as_real(runs[0].average, "locked"), **arguments(out))


# ------------------------------------------------------ the whole chain on a guarded panel
def test_from_preregistration_to_record_and_tier(tmp_path, make_prereg):
    """Pre-register, freeze, develop, read the locked period once, record and judge it (made-up
    numbers passed through the guard, so the real-data rules apply)."""
    digest = make_prereg("demo", grid=GRID, costs={"bps": 5.0})

    def fetch(start, end):
        rng = np.random.default_rng(1)
        days = pd.bdate_range("2008-01-02", "2021-12-31")
        steps = rng.normal(0.0005, 0.01, (len(days), 3))
        prices = pd.DataFrame(100 * np.exp(np.cumsum(steps, axis=0)), days, ["AAA", "BBB", "CCC"])
        return {"prices": prices, "rf": pd.Series(0.0001, days)}

    pre = prereg.load("demo")
    info = engine.RunInfo("3B", "demo", "H1", "dev", {})
    panel_dev = guard.dev_panel("demo", fetch)
    assert probes.lookahead(momentum, panel_dev, {"lookback": 63, "top": 1}, cuts=3).ok
    assert registry.count_trials() == 0  # probes leave no performance behind
    dev = engine.run_grid(panel_dev, momentum, pre.grid, engine.Costs(bps=5.0), cash=pre.cash,
                          info=info)
    assert registry.count_trials("demo") == 4
    head = validate.headline(pre, dev)
    assert head.candidate == "demo" and head.dataset == "demo_ds"

    locked_panel = guard.locked_panel("demo", digest, fetch, "main")
    locked = engine.run_grid(locked_panel, momentum, pre.grid, engine.Costs(bps=5.0),
                             cash=pre.cash, info=replace(info, purpose="locked"))
    assert registry.count_trials("demo") == 8
    assert set(registry.read()["purpose"]) == {"dev", "locked"}

    bench = pd.Series(np.random.default_rng(2).normal(0.0003, 0.01, len(head.daily)),
                      head.daily.index)
    inputs = tier.from_results(pre, head, dev, benchmark=bench, locked=locked.average,
                               prior_confirmed=True, tradable_declared=True)
    assert inputs.locked_reads == 1 and inputs.n_trials == 4
    with pytest.raises(ValueError, match="from a locked panel"):
        tier.from_results(pre, head, dev, benchmark=bench, locked=dev.average,
                          prior_confirmed=True, tradable_declared=True)
    verdict = tier.check(inputs)
    assert verdict["tier"] in ("A", "B", "C") and verdict["criteria"][5]["passed"] is not None

    if record.layer_missing():
        return  # the rest of the chain is tested above
    folder = record.write(
        "demo", head, **arguments(tmp_path / "history" / "snapshots", locked=locked.average,
                                  grid_result=dev, grid=pre.grid,
                                  deflated_sharpe=inputs.dsr))
    summary = report.read_record(folder)["summary"]
    assert summary["n_trials"] == 4 and summary["holdout"]["read_count"] == 1
    assert summary["holdout"]["point"] == pytest.approx(inputs.locked_sharpe)
    assert summary["point"] == pytest.approx(inputs.sharpe)
