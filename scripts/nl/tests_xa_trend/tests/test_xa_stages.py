"""Whole stages on made-up data: which runs are made, what is saved, what is computed."""

import made_up
import numpy as np
import pandas as pd
import pytest
from bench import engine, probes, registry
from tests_xa_trend import analysis, output, stages

SETTINGS = made_up.settings(n_boot=100)
COSTS = engine.Costs(bps={"*": 5.0, "SYN00": 2.0}, borrow_bps=50.0, financing_spread=0.015)
ETF_GRID = {"rule": ["return_sign", "moving_average", "breakout"], "speed": ["fast", "slow"],
            "universe": ["broad31", "core12"]}
FUTURES_GRID = {"rule": ["return_sign", "moving_average", "breakout"], "speed": ["fast", "slow"]}


def etf_panel():
    days = made_up.nyse_days("2012-01-03", "2016-12-30")
    prices = made_up.walks(days, made_up.MARKETS, seed=11, late={"SYN09": 300, "SYN11": 700})
    return made_up.panel(prices, made_up.rates(days), start=600)


@pytest.fixture(scope="module")
def etf():
    stage, grid = stages.etf_stage(etf_panel(), SETTINGS, ETF_GRID, COSTS, "tbill", name="dev",
                                   purpose="dev")
    return stage, grid


@pytest.fixture(scope="module")
def futures_run():
    days = pd.bdate_range("2009-01-02", "2012-12-31")
    panel, contracts, held = made_up.futures_inputs(["SYNSP", *made_up.MARKETS], days, 500)
    specs = made_up.specs(["SYNSP", *made_up.MARKETS])
    return stages.futures_stage(panel, SETTINGS, "futures_before_etfs", FUTURES_GRID, contracts,
                                held, specs, name="replication_x", purpose="replication")


def test_etf_stage_holds_the_grid_the_benchmarks_and_the_extras(etf):
    stage, grid = etf
    cells = [s for s in stage.daily if s.startswith("cell:")]
    assert len(cells) == 12 and sum(s.startswith("ls:") for s in stage.daily) == 12
    assert {"average", "static", "static:broad31", "static:core12", "ls_average", "60_40",
            "base_tbill"} <= set(stage.daily)
    assert len(stage.daily) == 31 and set(stage.orders) == set(stage.held) == set(stage.daily)
    for column in ("net", "excess", "excess_2x"):
        mean = sum(stage.daily[s][column] for s in cells) / 12
        np.testing.assert_allclose(stage.daily["average"][column], mean, atol=1e-15)
        static = (stage.daily["static:broad31"][column]
                  + stage.daily["static:core12"][column]) / 2
        np.testing.assert_allclose(stage.daily["static"][column], static, atol=1e-15)
    assert stage.static_of[cells[-1]] == "static:core12"
    assert stage.daily["average"].index[0] == etf_panel().eval_start
    assert not registry.count_trials()          # made-up data is never registered


def test_order_rows_of_the_average_are_the_mean_of_the_cells(etf):
    stage, _ = etf
    cells = [s for s in stage.daily if s.startswith("cell:")]
    assert not stage.orders["average"].isna().any().any()
    row = stage.orders["average"].index[50]
    mean = sum(stage.orders[s].loc[row].reindex(made_up.MARKETS, fill_value=0.0)
               for s in cells) / 12
    pd.testing.assert_series_equal(stage.orders["average"].loc[row], mean, check_names=False)


def test_mean_orders_of_books_with_other_markets_and_later_starts():
    days = pd.bdate_range("2020-01-06", periods=3)
    one = pd.DataFrame({"SYNA": [0.4, 0.4, 0.4], "SYNB": [0.2, 0.2, 0.2]}, index=days)
    other = pd.DataFrame({"SYNA": [0.8, 0.6]}, index=days[1:])
    got = stages.mean_orders([one, other])
    np.testing.assert_allclose(got[["SYNA", "SYNB"]], [[0.2, 0.1], [0.6, 0.1], [0.5, 0.1]])


def test_orders_become_positions_at_the_close_after_the_row(etf):
    """Lag 1: the row dated F-1 is held (start-of-day) from the second session after it."""
    stage, _ = etf
    name = next(s for s in stage.daily if s.startswith("static:broad31"))
    orders, held = stage.orders[name], stage.held[name]
    row = orders.index[orders.index > held.index[0]][3]
    at = held.index.get_loc(row)
    wanted = orders.loc[row]
    np.testing.assert_allclose(held.iloc[at + 2][wanted.index], wanted, atol=1e-12)
    assert not np.allclose(held.iloc[at + 1][wanted.index], wanted, atol=1e-12)


def test_costs_and_cash(etf):
    stage, _ = etf
    daily = stage.daily["static:broad31"]
    assert (daily["cost"] >= 0).all() and daily["cost"].sum() > 0
    np.testing.assert_allclose(daily["net"], (1 + daily["pre"]) * (1 - daily["cost"]) - 1,
                               atol=1e-15)
    np.testing.assert_allclose(daily["excess"], daily["net"] - daily["rf"], atol=1e-15)


def check_round_trip(stage, folder, universe):
    classes = SETTINGS.universes[universe].classes
    output.save_stage(stage, folder)
    again = output.load_stage(stage.name, folder)
    assert set(again.daily) == set(stage.daily) and again.static_of == stage.static_of
    for series in stage.daily:
        pd.testing.assert_frame_equal(again.daily[series], stage.daily[series][list(output.DAILY)],
                                      check_names=False, check_freq=False)
        held = stage.held[series]
        pd.testing.assert_frame_equal(again.held[series][held.columns], held, check_names=False,
                                      check_freq=False)
    first = analysis.analyse(stage, mix_rule="inverse_vol", classes=classes, n_boot=100, seed=0,
                             dsr_candidate=None)
    second = analysis.analyse(again, mix_rule="inverse_vol", classes=classes, n_boot=100, seed=0,
                              dsr_candidate=None)
    return first, second


def same(a, b, path="summary"):
    if isinstance(a, dict):
        assert set(a) == set(b), path
        for key in a:
            same(a[key], b[key], f"{path}.{key}")
    elif isinstance(a, list):
        assert len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            same(x, y, f"{path}[{i}]")
    elif isinstance(a, float):
        assert b == pytest.approx(a, abs=1e-9), path
    else:
        assert a == b, path


def test_saved_stage_gives_the_same_statistics(etf, tmp_path):
    stage, _ = etf
    first, second = check_round_trip(stage, tmp_path, "broad31")
    same(first, second)
    assert first["n_cells"] == 12 and first["pbo"]["pbo"] is not None
    assert "contributions" not in first["average"]          # they are files, not statistics
    for name in ("average", "static"):
        got = first[name]["contributions_by_class"]
        assert set(got) == {"equity", "rates", "commodities", "currencies"}
        assert sum(got.values()) == pytest.approx(stage.contributions[name].sum())
    assert set(first["groups"]) == {"rule", "speed", "universe"}
    assert first["groups"]["universe"]["core12"]["static"] == "static:core12"
    assert set(first["static_universes"]) == {"broad31", "core12"}
    assert first["average"]["vs_static"]["diff"]["sharpe_other"] == pytest.approx(
        first["static"]["sharpe"])
    assert first["average"]["vs_base"]["mix_gain"]["warmup_days"] > 0


def test_futures_stage(futures_run, tmp_path):
    stage = futures_run
    assert sum(s.startswith("cell:") for s in stage.daily) == 6
    assert "static" in stage.daily and not any(s.startswith("static:") for s in stage.daily)
    daily = stage.daily["average"]
    assert (daily["rf"] == 0).all() and np.array_equal(daily["excess"], daily["net"])
    assert list(stage.held["60_40"].columns) == ["SYNSP", "SYN03"]
    assert "SYNSP" not in stage.held["average"].columns
    assert stage.diagnostics["static"]["n_rolls"] > 0
    assert (stage.orders["average"] >= 0).all().all()           # long or flat
    assert (stage.orders["ls_average"] < 0).any().any()
    first, second = check_round_trip(stage, tmp_path, "futures_before_etfs")
    same(first, second)
    assert first["pbo"]["pbo"] is None and first["n_cells"] == 6
    assert set(first["groups"]) == {"rule", "speed"}


def test_monthly_table_compounds_the_daily_series(etf):
    stage, _ = etf
    got = output.monthly_table(stage)
    assert list(got.columns) == [f"{n}_{k}" for n in ("average", "static", "60_40", "syn00")
                                 for k in ("excess", "net")]
    daily = stage.daily["static"]
    month = daily.index.to_period("M")[30]
    rows = daily[daily.index.to_period("M") == month]
    assert got.loc[month, "static_net"] == pytest.approx(np.prod(1 + rows["net"]) - 1)
    assert got.loc[month, "static_excess"] == pytest.approx(np.prod(1 + rows["excess"]) - 1)
    assert len(got) == daily.index.to_period("M").nunique()


def test_series_go_beside_the_ext_folder_of_the_main_checkout(monkeypatch, tmp_path):
    assert output.private_folder() == tmp_path / "nl_results" / "xa_trend"
    monkeypatch.delenv("QUANTDESK_EXT")
    assert output.private_folder().parts[-4:] == ("data", "store", "nl_results", "xa_trend")


def test_a_class_is_needed_for_every_instrument():
    contributions = pd.Series({"SYNA": 0.1, "SYNB": 0.2})
    assert analysis.by_class(contributions, {"SYNA": "rates", "SYNB": "rates"}) == {
        "rates": pytest.approx(0.3)}
    with pytest.raises(ValueError, match="SYNB"):
        analysis.by_class(contributions, {"SYNA": "rates"})


def summary(static_gain, base_gain, positive=12):
    return {"cells_positive": positive,
            "average": {"vs_static": {"diff": {"diff": static_gain}},
                        "vs_base": {"mix_gain": {"diff": base_gain}}}}


def test_falsifiers():
    got = analysis.falsifiers(summary(0.0, 0.1, 9), summary(0.2, 0.1), summary(-0.1, -1.0))
    assert got["1_not_above_static_in_futures"] == {
        "falsified": False, "mean_difference": pytest.approx(0.05), "differences": [0.2, -0.1]}
    assert not got["2_no_gain_for_spy_tbill"]["falsified"]      # second set does not enter
    assert not got["3_fewer_than_9_of_12_positive"]["falsified"]
    got = analysis.falsifiers(summary(0.0, 0.0, 8), summary(-0.2, 0.1), summary(0.2, 0.1))
    assert got["1_not_above_static_in_futures"]["falsified"]     # mean 0 is "not above"
    assert got["2_no_gain_for_spy_tbill"]["falsified"]
    assert got["3_fewer_than_9_of_12_positive"]["falsified"]
    assert analysis.falsifiers(summary(0, 1), None, None)["1_not_above_static_in_futures"] is None


@pytest.mark.parametrize("version", ["long", "long_short", "static"])
def test_the_benchs_look_ahead_probe(version):
    panel = etf_panel()
    params = ([{"universe": u} for u in ETF_GRID["universe"]] if version == "static" else
              [{"universe": "broad31", "rule": r, "speed": "fast"} for r in ETF_GRID["rule"]])
    for one in params:
        got = probes.lookahead(stages.etf_signal(SETTINGS, version), panel, one)
        assert got.ok, got.message()
