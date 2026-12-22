"""finish_t4.finish_xs_premia on made-up data only (a temporary project root: no real registry,
no real file)."""

import json
import sys
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

_ROOT = Path(__file__).resolve().parents[3]
for _p in (str(_ROOT / "scripts" / "nl"), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, registry  # noqa: E402
from finish_t4 import finish_xs_premia as f  # noqa: E402
from tests_xs_premia import futures_rule, made_up, report, rule  # noqa: E402

PRE = SimpleNamespace(
    id=f.CANDIDATE, grid={"momentum": ["m12"], "vol": ["sd_63", "sd_252"],
                          "signals": ["with_yield"]},
    costs={"bps": 5, "borrow_bps": 50, "financing_spread": 0.025}, cash="tbill")


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    (tmp_path / "root" / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path / "root"))


@pytest.fixture(scope="module")
def etf():
    panel = made_up.etf_panel(days=1500, eval_start=made_up.days_of(1500)[1300])
    return report.run_etf(panel, PRE, team="t", purpose="dev",
                          signal_fn=partial(rule.signal, buckets=made_up.BUCKETS))


@pytest.fixture(scope="module")
def futures_grid():
    loaded = made_up.futures_loader(made_up.contract_frames(days=900))
    days = made_up.days_of(900)
    panel = made_up.futures_panel(loaded, days[-1], eval_start=days[500])
    return futures_rule.run_grid(panel, loaded, PRE.grid, info=None,
                                 signal_fn=partial(futures_rule.signal, buckets=made_up.BUCKETS))


def daily_of(days, **values):
    out = pd.DataFrame(0.0, index=days, columns=list(engine.COLUMNS))
    for name, value in values.items():
        out[name] = value
    return out


def test_the_parts_of_the_excess_return_by_hand():
    days = pd.date_range("2020-01-01", periods=4, freq="B")
    gross, cash, borrow, cost, rf = 0.002, 0.0005, 0.0001, 0.0003, 0.001
    pre = gross - borrow
    net = (1 + pre) * (1 - cost) - 1
    out = f.components(daily_of(days, gross=gross, cash_income=cash, borrow=borrow, cost=cost,
                                rf=rf, pre=pre, net=net, excess=net - rf))
    assert out["price_return_before_costs"] == pytest.approx((gross - cash) * 252)
    assert out["trading_cost"] == pytest.approx(-cost * (1 + pre) * 252)
    assert out["borrow"] == pytest.approx(-borrow * 252)
    assert out["tbill_earned_minus_hurdle"] == pytest.approx((cash - rf) * 252)
    assert out["excess_mean"] == pytest.approx((net - rf) * 252)
    with pytest.raises(AssertionError, match="add up"):
        f.components(daily_of(days, gross=gross, net=net, excess=net + 0.01, pre=pre))


@pytest.mark.parametrize("which", ["etf", "futures_grid"])
def test_parts_and_buckets_add_up_on_engine_runs(which, request):
    grid = request.getfixturevalue(which)
    parts = f.components(grid.average.daily)
    bps = 50.0 if which == "etf" else 0.0
    out = f.bucket_split(grid, grid.average.contributions.to_dict(), made_up.BUCKETS, bps)
    assert out["excess_mean"] == pytest.approx(parts["excess_mean"])
    borrow = sum(v["borrow_inside_it"] for v in out["buckets"].values())
    assert borrow == pytest.approx(parts["borrow"], abs=1e-9)
    if which == "etf":
        assert borrow < 0 and parts["tbill_earned_minus_hurdle"] < 0


def test_reference_dates_like_the_frozen_code_and_a_date_without_a_row_is_flat():
    days = pd.bdate_range("2021-01-04", periods=10)
    daily = daily_of(days, net=0.01, rf=0.001)
    fewer = days[[0, 2, 3, 7, 9]]
    y, empty = f.on_reference_dates(daily, fewer)
    pd.testing.assert_series_equal(y, report.on_dates(daily, fewer), check_freq=False)
    assert len(empty) == 0 and y.iloc[1] == pytest.approx(1.01**2 - 1.001**2)
    holiday = daily.drop(days[4])
    with pytest.raises(ValueError):
        report.on_dates(holiday, days)          # the bug that broke the futures regressions
    y, empty = f.on_reference_dates(holiday, days)
    assert list(empty) == [days[4]] and y.loc[days[4]] == 0.0
    assert y.loc[days[5]] == pytest.approx(0.01 - 0.001)


def save(folder, label, grid, info):
    report.save_paths(folder, label, grid)
    path = folder / f"{label}_settings.json"
    meta = json.loads(path.read_text())
    meta["info"] = info
    path.write_text(json.dumps(meta))


INFO = {"team": "T4", "candidate": f.CANDIDATE, "hypothesis_id": "H1", "purpose": "dev",
        "params": {}, "note": ""}


def test_a_set_is_rebuilt_from_its_saved_paths_and_checked(etf, tmp_path, monkeypatch):
    save(tmp_path / "series" / "run", "dev", etf, INFO)
    index = etf.average.daily.index
    numbers = {"path": report.path_block(etf.average.daily), "cells": report.cells_block(etf),
               "n_days": len(index), "window": [str(index[0].date()), str(index[-1].date())]}
    out = tmp_path / "numbers" / "run"
    out.mkdir(parents=True)
    (out / "dev.json").write_text(json.dumps(numbers, default=str))
    monkeypatch.setattr(f, "SERIES", tmp_path / "series")
    monkeypatch.setattr(f, "NUMBERS", tmp_path / "numbers")
    monkeypatch.setitem(f.SOURCES, "dev", ("run", "dev"))
    _, grid, meta = f.load_set("dev")
    pd.testing.assert_frame_equal(grid.average.daily, etf.average.daily, check_freq=False)
    assert meta["contributions"]["average"] == pytest.approx(
        etf.average.contributions.to_dict())
    numbers["cells"][0]["sharpe"] += 0.01
    (out / "dev.json").write_text(json.dumps(numbers, default=str))
    with pytest.raises(AssertionError, match="Sharpe"):
        f.load_set("dev")


def test_the_block_of_a_set_leaves_out_days_and_contract_terms(etf):
    numbers = {k: {} for k in f.KEPT}
    numbers["without_best_days"] = {"total": 1.0, "dropped": ["2020-01-02"]}
    numbers["settings"] = {"lag": 1, "specs": {"X": {}}}
    out = f.set_block("futures", numbers, etf)
    assert "dropped" not in out["without_best_days"] and out["settings"] == {"lag": 1}
    index = out["equity_month_end"]["index"]
    assert index == [round(x, 1) for x in index]


def test_falsifiers_and_the_sentence_of_the_verdict():
    days = pd.bdate_range("2019-01-02", periods=500)
    rng = np.random.default_rng(2)

    def one(mean):
        x = mean + rng.normal(0.0, 0.001, len(days))
        daily = daily_of(days, net=x, excess=x)
        return SimpleNamespace(average=SimpleNamespace(daily=daily))

    def sets(dev, locked, fut, flags):
        return {"dev": ({"falsified": {"falsified": flags[0]}}, one(dev), {}),
                "locked": ({}, one(locked), {}),
                "futures": ({"falsified": {"falsified": flags[1]}}, one(fut), {})}

    lost = sets(-0.001, -0.001, 0.001, (True, False))
    out = f.falsifiers(lost)
    assert out["met"] == ["development grid average with a negative net mean"]
    assert "less than T-bills" in f.verdict_text(out, lost)
    won = sets(0.001, 0.001, 0.001, (False, False))
    assert not f.falsifiers(won)["falsified"]
    with pytest.raises(AssertionError):
        f.verdict_text(f.falsifiers(won), won)
    with pytest.raises(AssertionError, match="flag"):
        f.falsifiers(sets(-0.001, 0.001, 0.001, (False, False)))


def test_the_deflated_sharpe_without_the_row_of_the_whole_share_run():
    def add(purpose, params, sharpe):
        info = engine.RunInfo("T4", f.CANDIDATE, "H1", purpose, params, "")
        registry.record_run(info, "made up", "2020-01-01:2020-12-31", sharpe)

    for vol, sharpe in (("sd_63", -0.5), ("sd_252", -0.9)):
        add("dev", {"vol": vol}, sharpe)
    add("locked", {"vol": "sd_63"}, 3.0)  # no trial
    add("robustness", {"form": "whole_shares", "capital": 100000}, -0.7)
    head = SimpleNamespace(daily=pd.DataFrame(
        {"excess": np.random.default_rng(1).normal(0.001, 0.01, 800)}))
    out = f.deflated_with_and_without(head, SimpleNamespace(n_trials=3, dsr=0.5), 2)
    assert out["rows_of_the_whole_share_run"] == 1 and out["without"]["own_trials"] == 2
    assert registry.own_trials(f.CANDIDATE) == 3
