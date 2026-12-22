import json
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from bench import engine, registry, series, validate
from bench import panel as panel_mod
from bench.engine import RunInfo
from bench.panel import Panel, synthetic_panel

DATES = pd.date_range("2000-01-31", periods=30, freq="BME")
WINDOW = DATES[6:]
RF = 0.002


def monthly(values, days=WINDOW):
    return pd.Series(values, index=days, dtype=float)


def draws(seed=1):
    return monthly(np.random.default_rng(seed).normal(0.005, 0.03, len(WINDOW)))


def parts():
    prices = pd.DataFrame({"SYN": 100.0}, index=DATES)
    return prices, pd.Series(RF, index=DATES)


def synthetic():
    prices, rf = parts()
    return synthetic_panel(prices, rf, eval_start=DATES[6], ppy=12)


def dev():
    prices, rf = parts()
    return Panel(prices=prices, rf=rf, dataset="published", kind="dev", candidate="cand",
                 eval_start=DATES[6], eval_end=DATES[-1], ppy=12, token=panel_mod._TOKEN)


INFO = RunInfo("t", "cand", "h1", "dev", {"family": "published"})


def run(panel, x, **kwargs):
    base = {"info": INFO, "lag": 0, "note": "made-up portfolio"}
    return series.run_series(panel, x, **{**base, **kwargs})


def test_excess_returns_by_hand():
    x, cost, exposure = draws(), monthly(0.001), monthly(0.5)
    out = run(synthetic(), x, cost=cost, exposure=exposure)
    d = out.daily
    assert list(d.columns) == list(engine.COLUMNS) and d.index.equals(WINDOW)
    np.testing.assert_allclose(d["pre"], x + RF)
    np.testing.assert_allclose(d["gross"], x + RF)
    np.testing.assert_allclose(d["net"], (1 + x + RF) * 0.999 - 1)
    np.testing.assert_allclose(d["net_2x"], (1 + x + RF) * 0.998 - 1)
    np.testing.assert_allclose(d["excess"], (1 + x + RF) * 0.999 - 1 - RF)
    np.testing.assert_allclose(d["excess_2x"], (1 + x + RF) * 0.998 - 1 - RF)
    assert (d["exposure"] == 0.5).all() and (d["long"] == 0.5).all() and (d["n_pos"] == 1).all()
    assert (d[["short", "turnover", "borrow", "financing", "cash_income"]] == 0).all().all()
    assert out.held.empty and out.contributions.empty and out.ppy == 12
    s = out.diagnostics["settings"]
    assert (s["lag"], s["cash"], s["ppy"], s["kind"], s["source"], s["exposure"]) == (
        0, "zero", 12, "synthetic", "returns computed outside the engine", "given")
    json.dumps(s)


def test_total_returns_without_cost():
    x = draws()
    d = run(synthetic(), x, basis="total").daily
    np.testing.assert_allclose(d["net"], x, rtol=0, atol=1e-15)
    np.testing.assert_allclose(d["excess"], x - RF)
    assert (d["exposure"] == 1.0).all() and (d["cost"] == 0).all()
    np.testing.assert_allclose(run(synthetic(), x).daily["excess"], x, rtol=0, atol=1e-15)


@pytest.mark.parametrize(("change", "message"), [
    (lambda x: {"x": x.mask(x.index == x.index[3])}, "NaN"),
    (lambda x: {"x": x.iloc[1:]}, "exactly the 24 panel dates"),
    (lambda x: {"x": x.reindex(DATES, fill_value=0.0)}, "exactly the 24 panel dates"),
    (lambda x: {"x": x, "cost": -x.abs()}, "cost must be >= 0"),
    (lambda x: {"x": x, "cost": x.abs().iloc[1:]}, "cost must have exactly"),
    (lambda x: {"x": x, "exposure": x.mask(x > 0)}, "exposure"),
    (lambda x: {"x": x, "basis": "gross"}, "basis"),
    (lambda x: {"x": x, "note": " "}, "note"),
    (lambda x: {"x": x, "lag": -1}, "lag"),
])
def test_refused_inputs(change, message):
    args = change(draws())
    with pytest.raises((ValueError, TypeError), match=message):
        run(dev(), args.pop("x"), **args)
    assert len(registry.read()) == 0


def test_probe_panel_and_missing_register_are_refused():
    probe = synthetic().with_prices(synthetic().prices)
    with pytest.raises(ValueError, match="probe"):
        run(probe, draws())
    with pytest.raises(ValueError, match="register"):
        run(dev(), draws(), register=False)
    with pytest.raises(ValueError, match="needs info"):
        run(dev(), draws(), info=None)


def test_real_panel_writes_a_registry_row_also_on_ruin():
    x = draws()
    out = run(dev(), x, cash="tbill")
    ruined = x.copy()
    ruined.iloc[2] = -1.1
    with pytest.raises(engine.Ruin):
        run(dev(), ruined)
    table = registry.read()
    assert len(table) == 2 and out.diagnostics["settings"]["kind"] == "dev"
    e = out.daily["excess"]
    assert table["result_sharpe"].iloc[0] == pytest.approx(e.mean() / e.std() * np.sqrt(12),
                                                           abs=1e-5)
    assert np.isnan(table["result_sharpe"].iloc[1]) and "ruin" in table["note"].iloc[1]
    assert "made-up portfolio" in table["note"].iloc[0]


def test_grid_of_cells():
    grid = {"k": [1, 2]}
    keys = [engine.combo_key({"k": k}) for k in (1, 2)]
    frame = pd.DataFrame({keys[0]: draws(1), keys[1]: draws(2)})
    cost = pd.DataFrame(0.001, index=WINDOW, columns=keys)
    out = series.run_series_grid(dev(), frame, cost=cost, info=INFO, lag=1, note="pooled")
    assert out.cells == [{"k": 1}, {"k": 2}] and list(out.excess.columns) == keys
    one = run(synthetic(), draws(2), cost=cost[keys[1]], lag=1)
    pd.testing.assert_series_equal(out.net[keys[1]], one.daily["net"], check_names=False)
    np.testing.assert_allclose(out.average.daily["excess"], out.excess.mean(axis=1))
    table = registry.read()
    assert [json.loads(p)["k"] for p in table["params"]] == [1, 2]
    head = validate.headline(SimpleNamespace(grid=grid, headline="grid_average"), out)
    assert head.ppy == 12 and head.lag == 1 and head.candidate == "cand"
    with pytest.raises(ValueError, match="combo_key"):
        series.run_series_grid(dev(), frame.set_axis(["a", "b"], axis=1), info=INFO, lag=1,
                               note="x")
    frame.iloc[0, 1] = np.nan  # one bad cell: nothing is run, nothing registered
    with pytest.raises(ValueError, match="NaN"):
        series.run_series_grid(dev(), frame, info=INFO, lag=1, note="x")
    assert len(registry.read()) == 2


def test_levels():
    r = pd.DataFrame({"a": [0.1, -0.5, 0.2, 0.0], "b": [np.nan, np.nan, 0.1, 0.2],
                      "c": [np.nan, 0.1, np.nan, np.nan]}, index=DATES[:4])
    got = series.levels(r)
    np.testing.assert_allclose(got["a"], [110, 55, 66, 66])
    np.testing.assert_allclose(got["b"], [np.nan, 100, 110, 132])
    np.testing.assert_allclose(got["c"], [100, 110, np.nan, np.nan])
    pd.testing.assert_series_equal(series.levels(r["a"]), got["a"])
    with pytest.raises(ValueError, match="hole"):
        series.levels(monthly([0.1, np.nan, 0.1], DATES[:3]))
    with pytest.raises(ValueError, match="-1"):
        series.levels(monthly([-1.0], DATES[:1]))


def test_levels_give_the_returns_back_through_the_engine():
    x = monthly(np.random.default_rng(4).normal(0, 0.05, 29), DATES[1:])
    prices = pd.DataFrame({"SYN": series.levels(x.reindex(DATES))})
    panel = synthetic_panel(prices, eval_start=DATES[2], ppy=12)
    weights = pd.DataFrame({"SYN": 1.0}, index=DATES[:1])
    out = engine.run_weights(panel, weights, engine.Costs(bps=0.0), cash="zero", info=None)
    np.testing.assert_allclose(out.daily["net"], x.loc[DATES[2]:], rtol=0, atol=1e-14)
