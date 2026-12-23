"""Tests of ``crypto_trend_slow`` on made-up data only. No real price is read."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT / "scripts" / "nl"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import prereg, probes, registry  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402
from tests_crypto_trend import rule as parent_rule  # noqa: E402

from tests_crypto_trend_slow import data, rule, run_dev, run_locked, run_replication  # noqa: E402

FROZEN = ROOT / "docs" / "research" / "next-level" / "prereg" / "crypto_trend_slow.md"


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    return root


@pytest.fixture
def pre(nl_root):
    shutil.copy(FROZEN, prereg.path_of("crypto_trend_slow"))
    return prereg.load("crypto_trend_slow")


@pytest.fixture
def panel():
    return run_locked.made_up()


def test_grid_is_the_parents_without_the_two_fastest(pre):
    assert pre.grid["n"] == rule.PARENT_GRID[2:]
    assert rule.PARENT_GRID[:2] == [5, 10]


@pytest.mark.parametrize("n", [5, 20, 90, 360, None])
def test_defaults_equal_the_parents_book(panel, n):
    mine, theirs = rule.book(panel, n), parent_rule.book(panel, n)
    pd.testing.assert_frame_equal(mine.rows, theirs.rows)
    pd.testing.assert_frame_equal(mine.held, theirs.held)


def test_vol_target_and_scale_change_the_target_only(panel):
    base = rule.book(panel, 20)
    double = rule.book(panel, 20, vol_target=0.5)
    scaled = rule.book(panel, 20, scale=1.5)
    np.testing.assert_allclose(scaled.target, 1.5 * base.target)
    pd.testing.assert_frame_equal(base.state, double.state)
    assert (double.target >= base.target - 1e-12).all().all()
    assert double.target.max().max() <= 0.5 + 1e-12  # weight cap 1 times the share


def test_weekday_orders_fill_on_xetra_sessions_only(panel):
    rows = rule.book(panel, 20, weekdays=True).rows
    fills = rows.index + pd.Timedelta(days=1)
    assert len(rows) and (fills.day_of_week < 5).all()
    days = pd.DatetimeIndex(["2024-03-28", "2024-03-29", "2024-04-01", "2024-12-23"])
    # fills on Good Friday, a Saturday, a Tuesday and Christmas Eve
    assert rule.decision_days(days, True).tolist() == [False, False, True, False]
    assert rule.decision_days(days, False).all()


def test_weekend_exit_is_ordered_on_sunday():
    index = pd.date_range("2023-01-02", periods=200, freq="D", name="date")  # a Monday
    close = np.linspace(100, 200, 200) + np.sin(np.arange(200))
    crash = index.get_loc(pd.Timestamp("2023-07-01"))  # a Saturday
    close[crash:] = 50.0
    prices = pd.DataFrame({"SYNBTC": close, "SYNETH": close}, index=index)
    book = rule.book(synthetic_panel(prices, ppy=365), 20, weekdays=True)
    after = book.rows.loc["2023-07-01":]
    assert after.index[0] == pd.Timestamp("2023-07-02")  # fills on Monday
    assert (after.iloc[0] == 0).all()


def test_shares():
    assert rule.shares(["SYNBTC", "SYNETH"]).tolist() == [0.5, 0.5]
    assert rule.shares(["LTC", "XRP"]).tolist() == [0.125, 0.125]
    assert rule.shares(["AAA", "BBB", "CCC", "DDD"]).tolist() == [0.25] * 4
    with pytest.raises(ValueError):
        rule.shares(["BTC", "AAA"])


@pytest.mark.parametrize("name", ["rule n=20", "weekday parent n=5", "vol50 n=360",
                                  "parent scaled n=5", "holding scaled"])
def test_no_look_ahead(pre, panel, name):
    signal, params = run_dev.probe_books(pre)[name]
    assert probes.lookahead(signal, panel, params, cuts=4).ok


def test_other_coins_selection_reads_no_later_volume():
    def rows(coin, first, volume, kind="coin"):
        days = pd.date_range(first, "2023-12-31", freq="D")
        v = np.where(days.year == 2021, volume, 1e9)
        return pd.DataFrame({"date": days, "coin": coin, "kind": kind, "dollar_volume": v})

    table = pd.concat([rows("AAA", "2019-01-01", 6e5), rows("THIN", "2019-01-01", 4e5),
                       rows("LATE", "2021-01-02", 1e7), rows("LTC", "2019-01-01", 1e7),
                       rows("USDX", "2019-01-01", 1e7, "stablecoin")])
    assert data.other_coins(table) == ["AAA"]
    assert data.other_coins(table[table["date"] <= "2021-12-31"]) == ["AAA"]


def test_dev_warm_up_is_cut():
    index = pd.date_range("2012-01-01", "2015-02-01", freq="D")
    full = {"prices": pd.DataFrame({"BTC": 1.0}, index=index), "rf": pd.Series(0.0, index=index),
            "extra": {"dollar_volume": pd.DataFrame({"BTC": 1.0}, index=index)}}
    cut = data.cut_warmup(full, "2015-01-01")
    first = pd.Timestamp("2015-01-01") - pd.Timedelta(days=451)
    assert cut["prices"].index[0] == cut["rf"].index[0] == first


def test_worst_window():
    net = pd.Series([0.0] * 5 + [-0.1] * 3 + [0.0] * 40)
    assert run_dev.worst_window(net) == pytest.approx(0.9 ** 3 - 1)


def test_falsifiers_across_periods():
    def facts(cost, loss, weekday):
        return {"cost_not_below_matched_parent": cost, "loss_deeper_by_more_than_limit": loss,
                "weekday_lower_by_more_than_limit": weekday}

    out = run_locked.with_development(facts(True, False, True),
                                      {"falsifier_facts": facts(False, True, True)})
    assert out == {"cost": False, "cost_either_period": True, "loss": True, "weekday_form": True}


def test_whole_main_path_on_made_up_prices(pre, tmp_path):
    runner = run_dev.Runner(run_locked.made_up(), pre, tmp_path / "out")
    books = run_dev.main_books(runner)
    report = run_dev.evaluate(pre, runner.panel, books, spy=None)
    matched = report["comparisons"]["rule_vs_parent_matched"]["exposure"]
    assert matched[1] == pytest.approx(matched[0], rel=0.05)
    assert report["books"]["rule"]["cells"].keys() == {str(n) for n in pre.grid["n"]}
    assert not registry.registry_path().exists()  # made-up panels write no row
    assert (tmp_path / "out" / "rule_daily.parquet").exists()


def test_replication_path_on_made_up_prices(pre):
    run_replication.smoke_test(pre)
