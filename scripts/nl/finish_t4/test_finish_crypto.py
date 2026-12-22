"""finish_t4.finish_crypto_trend on made-up data only (a temporary project root: no real registry,
no real file)."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

_ROOT = Path(__file__).resolve().parents[3]
for _p in (str(_ROOT / "scripts" / "nl"), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, registry, shares  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402
from finish_t4 import finish_crypto_trend as f  # noqa: E402
from tests_crypto_trend import rule  # noqa: E402

from quantdesk.validation import annual_sharpe  # noqa: E402

COINS = ["SYNBTC", "SYNETH"]
CELLS = {"n": [5, 20, 60]}
COSTS = engine.Costs(bps=27.5, borrow_bps=0.0, financing_spread=0.025)


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    (tmp_path / "root" / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path / "root"))


@pytest.fixture(scope="module")
def made_up():
    rng = np.random.default_rng(3)
    days = pd.date_range("2016-01-01", "2019-12-31", freq="D")
    moves = rng.normal(0.002, 0.04, (len(days), 2))
    prices = pd.DataFrame(np.array([9000.0, 400.0]) * np.exp(moves.cumsum(axis=0)),
                          index=days, columns=COINS)
    prices.iloc[700, 0] = np.nan  # a day without a trade
    rf = pd.Series(0.02 / 360, index=days)
    panel = synthetic_panel(prices, rf, eval_start=days[451], ppy=365)
    grid = engine.run_grid(panel, rule.signal, CELLS, COSTS, cash="tbill", info=None, lag=1,
                           missing="hold", delisting=rule.DELISTING)
    books = [rule.book(panel, n) for n in CELLS["n"]]
    rows, asked = f.average_book(books)
    close = panel.prices * pd.Series({"SYNBTC": 1e-4, "SYNETH": 1e-3})
    units = shares.run_shares(close, rows, COSTS, rf=panel.rf, cash="tbill",
                              capital=f.SLEEVE_USD, lag=1, missing="hold",
                              delisting=rule.DELISTING, panel=panel)
    return SimpleNamespace(panel=panel, grid=grid, books=books, rows=rows, asked=asked,
                           close=close, units=units)


def book(rows, held, triggered):
    days = pd.date_range("2020-01-01", periods=len(held), freq="D")
    held = pd.DataFrame(held, index=days, columns=["A", "B"])
    flags = pd.DataFrame(False, index=days, columns=["A", "B"])
    for i, flag in triggered.items():
        flags.iloc[i] = flag
    return rule.Book(rows=pd.DataFrame(list(rows.values()), index=days[list(rows)],
                                       columns=["A", "B"]),
                     held=held, state=held, target=held, triggered=flags)


def test_the_average_book_takes_rows_where_a_cell_orders_and_drifted_weights_else():
    one = book({1: [0.4, 0.0]}, [[0, 0], [0, 0], [0.4, 0.0], [0.42, 0.0]], {1: [True, False]})
    two = book({2: [0.1, 0.3]}, [[0, 0], [0.2, 0], [0.21, 0], [0.1, 0.3]], {2: [False, True]})
    rows, asked = f.average_book([one, two])
    assert list(rows.index) == list(one.held.index[1:3])
    assert rows.iloc[0].tolist() == pytest.approx([(0.4 + 0.2) / 2, 0.0])
    assert rows.iloc[1].tolist() == pytest.approx([(0.4 + 0.1) / 2, (0.0 + 0.3) / 2])
    assert asked.to_numpy().tolist() == [[True, False], [False, True]]


def test_the_one_account_stays_close_to_the_average_of_the_cells(made_up):
    ours, average = made_up.units.fractional["net"], made_up.grid.average.daily["net"]
    assert ours.index.equals(average.index)
    assert np.corrcoef(ours, average)[0, 1] > 0.999
    assert abs(annual_sharpe(ours, 365) - annual_sharpe(average, 365)) < 0.05


def test_orders_are_rebuilt_from_the_units(made_up):
    u = made_up.units
    out = f.unit_orders(u.shares, u.held, u.daily, u.nav, made_up.close, made_up.asked,
                        capital=f.SLEEVE_USD, lag=1)  # raises if the turnover is missed
    assert out["orders"] > 0 and 0 <= out["below_minimum"] <= out["orders"]
    assert out["orders_on_coins_no_cell_asked_for"] <= out["orders"]
    assert out["below_minimum_on_coins_no_cell_asked_for"] <= out["below_minimum"]
    everything = f.unit_orders(u.shares, u.held, u.daily, u.nav, made_up.close, made_up.asked,
                               capital=f.SLEEVE_USD, lag=1, minimum=1e9)
    assert everything["below_minimum"] == everything["orders"]
    assert everything["share_of_traded_dollars_below"] == pytest.approx(1.0)
    wrong = u.shares.copy()
    wrong.iloc[50, 0] += 1000
    with pytest.raises(AssertionError, match="turnover"):
        f.unit_orders(wrong, u.held, u.daily, u.nav, made_up.close, made_up.asked,
                      capital=f.SLEEVE_USD, lag=1)


def test_the_unit_run_is_read_back_as_it_was_saved(made_up, tmp_path):
    u = made_up.units
    u.info = engine.RunInfo("T4", f.CANDIDATE, "H1", "robustness", dict(f.UNIT_PARAMS),
                            f.UNIT_NOTE)
    orders = f.unit_orders(u.shares, u.held, u.daily, u.nav, made_up.close, made_up.asked,
                           capital=f.SLEEVE_USD, lag=1)
    f.save_units(tmp_path, u, made_up.rows, orders)
    back, meta = f.load_units(tmp_path)
    pd.testing.assert_frame_equal(back.daily, u.daily, check_freq=False)
    pd.testing.assert_frame_equal(back.shares, u.shares, check_freq=False)
    assert back.comparison == u.comparison and meta["order_statistics"] == orders
    block = f.units_block(back, meta, made_up.grid.average.daily)
    assert block["excess_sharpe"]["tradable_units"] == annual_sharpe(u.daily["excess"], 365)
    assert block["largest_daily_gap"]["units_to_fractional"] >= 0


def test_the_saved_paths_of_a_set_are_rebuilt_and_checked(made_up, tmp_path, monkeypatch):
    folder = tmp_path / "set"
    folder.mkdir()
    holding = engine.run_weights(made_up.panel, rule.benchmark(made_up.panel), COSTS,
                                 cash="tbill", info=None, lag=1, missing="hold",
                                 delisting=rule.DELISTING)
    record = {"dataset": "made up", "runs": {}}
    for label, run in (("trend", made_up.grid), ("holding", holding),
                       ("holding_same_start", made_up.grid)):
        grid = isinstance(run, engine.GridResult)
        paths = {"average": run.average if grid else run}
        if grid:
            paths |= {engine.combo_key(c): r for c, r in zip(run.cells, run.results, strict=True)}
        for what in ("daily", "held"):
            pd.concat({k: getattr(r, what) for k, r in paths.items()}, axis=1).to_parquet(
                folder / f"{label}_{what}.parquet")
        record["runs"][label] = {"settings": {**paths["average"].diagnostics["settings"],
                                              "kind": "dev"},
                                 "cells": run.cells if grid else []}
    (folder / "engine.json").write_text(json.dumps(record))

    def block(daily):
        return {"sharpe": {"sharpe": annual_sharpe(daily["excess"], 365)},
                "sharpe_2x": {"sharpe": annual_sharpe(daily["excess_2x"], 365)}}

    index = made_up.grid.average.daily.index
    entry = {"period": [str(index[0].date()), str(index[-1].date())],
             "grid_average": block(made_up.grid.average.daily), "holding": block(holding.daily),
             "holding_same_start": block(made_up.grid.average.daily),
             "cells": {str(c["n"]): {"sharpe": annual_sharpe(r.daily["excess"], 365),
                                     "sharpe_2x": annual_sharpe(r.daily["excess_2x"], 365)}
                       for c, r in zip(made_up.grid.cells, made_up.grid.results, strict=True)}}
    monkeypatch.setitem(f.FOLDERS, "dev", folder)
    monkeypatch.setattr(f, "numbers_of", lambda name: entry)
    _, runs = f.load_set("dev")
    pd.testing.assert_frame_equal(runs["trend"].average.daily, made_up.grid.average.daily,
                                  check_freq=False)
    entry["holding"]["sharpe"]["sharpe"] += 0.01
    with pytest.raises(AssertionError, match="holding"):
        f.load_set("dev")


def test_the_sleeve_on_sessions_compounds_days_and_takes_the_weights_of_the_day_before():
    days = pd.date_range("2021-01-01", "2021-01-08", freq="D")  # Friday to Friday
    daily = pd.DataFrame(0.0, index=days, columns=list(engine.COLUMNS))
    daily["net"] = daily["net_2x"] = 0.01
    daily["rf"] = 0.001
    held = pd.DataFrame({"BTC": np.arange(8) / 10, "ETH": 0.0}, index=days)
    result = engine.Result(
        daily=daily, held=held, contributions=pd.Series(dtype=float),
        diagnostics={"settings": {"lag": 1, "kind": "dev"}},
        info=engine.RunInfo("T4", f.CANDIDATE, "H1", "dev", {}, ""), dataset="made up", ppy=365)
    sessions = pd.DatetimeIndex(["2021-01-04", "2021-01-05", "2021-01-06", "2021-01-08"])
    out = f.sleeve_on_sessions(result, sessions)
    monday = out.loc["2021-01-04"]
    assert monday["net"] == pytest.approx(1.01**4 - 1)          # Friday to Monday
    assert monday["rf"] == pytest.approx(1.001**4 - 1)
    assert monday["excess"] == pytest.approx(monday["net"] - monday["rf"])
    assert monday["held_BTC"] == pytest.approx(0.2)             # the row of Sunday the 3rd
    assert out.loc["2021-01-08", "net"] == pytest.approx(1.01**2 - 1)
    assert out.loc["2021-01-08", "held_BTC"] == pytest.approx(0.6)


def entry(trend, holding, trend_2x, holding_2x):
    return {"grid_average": {"sharpe": {"sharpe": trend}, "sharpe_2x": {"sharpe": trend_2x}},
            "holding": {"sharpe": {"sharpe": holding}, "sharpe_2x": {"sharpe": holding_2x}}}


def test_falsifiers_and_the_sentence_of_the_verdict():
    sets = {"dev": (entry(1.5, 1.0, 1.4, 1.0), None),
            "locked": (entry(0.5, 0.45, 0.35, 0.44), None),
            "btc_before_the_paper": (entry(2.8, 2.5, 2.8, 2.5), None),
            "old_coins": (entry(0.68, 0.61, 0.54, 0.60), None)}
    out = f.falsifiers(sets)
    assert not out["falsified"]
    assert out["below_holding_at_double_cost"] == ["locked", "old_coins"]
    assert "0.50" in f.verdict_text(out, {"failed": [5]})
    with pytest.raises(AssertionError):
        f.verdict_text(out, {"failed": []})
    sets["old_coins"] = (entry(0.61, 0.61, 0.5, 0.6), None)  # equal is not above
    assert f.falsifiers(sets)["met"] == ["falsifier 1 (not above holding in both replication sets)"]
    sets["dev"] = (entry(1.0, 1.0, 0.9, 1.0), None)
    assert len(f.falsifiers(sets)["met"]) == 2


def test_one_instrument_gives_yearly_numbers_only():
    saved = {"sharpe": 1, "subperiods": {}, "year_table": {},
             "without_best_10_days": {"total": 1.0, "dropped": ["2013-01-01"]}}
    net = pd.Series(0.01, index=pd.date_range("2013-01-01", periods=40, freq="D"))
    many = f.path_block(saved, net, month_end=True)
    one = f.path_block(saved, net, month_end=False)
    assert many["equity_month_end"]["dates"] == ["2013-01-31", "2013-02-09"]
    assert "equity_month_end" not in one and "subperiods" not in one and "year_table" in one
    assert "dropped" not in many["without_best_10_days"] and "dropped" in saved[
        "without_best_10_days"]


def test_the_deflated_sharpe_without_the_row_of_the_unit_run():
    def add(purpose, params, sharpe):
        info = engine.RunInfo("T4", f.CANDIDATE, "H1", purpose, params, "")
        registry.record_run(info, "made up", "2020-01-01:2020-12-31", sharpe)

    for n, sharpe in ((5, 0.5), (10, 0.9), (20, 1.4)):
        add("dev", {"n": n}, sharpe)
    add("locked", {"n": 5}, 3.0)  # no trial
    add("robustness", dict(f.UNIT_PARAMS), 1.0)
    rng = np.random.default_rng(1)
    head = SimpleNamespace(daily=pd.DataFrame({"excess": rng.normal(0.001, 0.01, 800)}))
    out = f.deflated_with_and_without(head, SimpleNamespace(n_trials=4, dsr=0.5), 3)
    assert out["rows_of_the_unit_run"] == 1 and out["without"]["own_trials"] == 3
    assert registry.own_trials(f.CANDIDATE) == 4
    assert 0 <= out["without"]["dsr"] <= 1
