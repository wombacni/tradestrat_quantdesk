"""finish_t4.lib on made-up data only (a temporary project root: no real registry, no real file)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

_ROOT = Path(__file__).resolve().parents[3]
for _p in (str(_ROOT / "scripts" / "nl"), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, tier, validate  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402
from finish_t4 import lib  # noqa: E402

from quantdesk import validation as qv  # noqa: E402

DAYS = pd.bdate_range("2008-01-02", "2015-12-31")
GRID = {"lookback": [21, 63], "top": [1, 2]}


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    (tmp_path / "root" / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path / "root"))


def momentum(panel, lookback, top):
    score = panel.prices.pct_change(lookback, fill_method=None)
    weight = (score.rank(axis=1, ascending=False) <= top).astype(float) / top
    return weight.resample("W-FRI").last().reindex(panel.prices.index).dropna()


@pytest.fixture(scope="module")
def grid():
    rng = np.random.default_rng(0)
    steps = rng.normal(0.0005, 0.01, (len(DAYS), 3))
    prices = pd.DataFrame(100 * np.exp(np.cumsum(steps, axis=0)), DAYS, ["SYNA", "SYNB", "SYNC"])
    panel = synthetic_panel(prices, rf=pd.Series(0.0001, prices.index), eval_start=DAYS[100])
    return engine.run_grid(panel, momentum, GRID, engine.Costs(bps=5.0), cash="tbill", info=None)


def saved_files(grid, folder):
    """The developer's file layout: columns (path key, column), key "average" or the cell."""
    keys = [qv.combo_key(c) for c in grid.cells]
    for name, attr in (("daily", "daily"), ("held", "held")):
        parts = {"average": getattr(grid.average, attr)}
        parts |= {k: getattr(r, attr) for k, r in zip(keys, grid.results, strict=True)}
        pd.concat(parts, axis=1).to_parquet(folder / f"{name}.parquet")
    return [lib.split_keys(pd.read_parquet(folder / f"{n}.parquet")) for n in ("daily", "held")]


def rebuilt(grid, folder):
    daily, held = saved_files(grid, folder)
    settings = grid.average.diagnostics["settings"]
    return lib.rebuild_grid(daily, held, grid.cells, settings, dataset="synthetic",
                            info=engine.RunInfo("t", "demo", "H1", "dev", {}, ""))


def stats_of(daily):
    return {"sharpe": qv.annual_sharpe(daily["excess"]),
            "sharpe_double_cost": qv.annual_sharpe(daily["excess_2x"])}


class Pre:
    id, role, headline, grid = "demo", "diversifier", "grid_average", GRID
    published_evidence, factors, conditions, replication = ["x"], ["mkt_rf"], (), ()
    mix = {"rule": "inverse_vol"}
    costs, cash, lag = {"bps": 5.0}, "tbill", 1


def test_rebuilt_paths_equal_the_run_and_give_the_same_tier_numbers(grid, tmp_path):
    again = rebuilt(grid, tmp_path)
    pd.testing.assert_frame_equal(again.average.daily, grid.average.daily, check_freq=False)
    saved = [{"params": c, **stats_of(r.daily)}
             for c, r in zip(grid.cells, grid.results, strict=True)]
    lib.check_path(again.average.daily, stats_of(grid.average.daily), "average")
    lib.check_cells(again, saved, "cells")
    with pytest.raises(AssertionError):
        lib.check_path(again.average.daily, {"sharpe": 9.0, "sharpe_double_cost": 9.0}, "wrong")
    with pytest.raises(AssertionError):
        lib.check_cells(again, saved[:-1], "a cell less")

    index = grid.average.daily.index
    rng = np.random.default_rng(1)
    base = pd.Series(rng.normal(0.0003, 0.01, len(index)), index)
    factors = pd.DataFrame({"mkt_rf": rng.normal(0.0003, 0.01, len(index))}, index)
    other = lib.outside_headline(grid.average.daily["excess"].copy(), dataset="synthetic",
                                 candidate="demo", cash="tbill", lag=1)
    numbers = []
    for one in (grid, again):
        head = validate.headline(Pre, one)
        inputs = tier.from_results(
            Pre, head, one, benchmark=base, prior_confirmed=True, tradable_declared=None,
            factors=factors, base=base, reimplementation=other)
        numbers.append(tier.check(inputs))
    assert numbers[0] == numbers[1]
    assert numbers[1]["criteria"][9]["numbers"] == {"correlation": pytest.approx(1.0),
                                                    "sharpe_gap": 0.0}
    assert numbers[1]["criteria"][8]["passed"] is None and numbers[1]["tier"] == "C"


def test_saved_paths_that_do_not_match_the_cells_are_refused(grid, tmp_path):
    daily, held = saved_files(grid, tmp_path)
    settings = grid.average.diagnostics["settings"]
    info = engine.RunInfo("t", "demo", "H1", "dev", {}, "")
    with pytest.raises(ValueError):
        lib.rebuild_grid(daily, held, grid.cells[:-1], settings, dataset="synthetic", info=info)
    daily["average"] = daily["average"] * 1.001
    with pytest.raises(AssertionError):
        lib.rebuild_grid(daily, held, grid.cells, settings, dataset="synthetic", info=info)


def test_agreement_of_two_paths():
    x = pd.Series([0.01, -0.02, 0.005, 0.0], pd.bdate_range("2020-01-06", periods=4))
    same = lib.agreement(x, x.copy())
    assert same["correlation"] == pytest.approx(1.0) and same["max_abs_daily_difference"] == 0.0
    with pytest.raises(ValueError):
        lib.agreement(x, x.iloc[1:])


def test_book_excess_starts_with_the_first_position_and_charges_the_bill_as_told():
    days = pd.bdate_range("2020-01-06", periods=4)
    frame = pd.DataFrame({"ret": [0.0, 0.01, 0.02, -0.01], "exposure": [0.0, 1.0, 0.5, 0.0]}, days)
    rf = pd.Series(0.001, days)
    assert lib.book_excess(frame, rf, "tbill").tolist() == pytest.approx([0.009, 0.019, -0.011])
    assert lib.book_excess(frame, rf, "none").tolist() == pytest.approx([0.009, 0.0195, -0.01])
    with pytest.raises(ValueError):
        lib.book_excess(frame, rf, "other")


def test_a_return_booked_on_a_holiday_moves_to_the_next_session():
    calendar = pd.DatetimeIndex(["2020-01-02", "2020-01-06"])
    days = pd.DatetimeIndex(["2020-01-02", "2020-01-03", "2020-01-06"])
    frame = pd.DataFrame({"ret": [0.01, 0.02, 0.03], "exposure": [1.0, 0.0, 0.5]}, days)
    out = lib.onto_calendar(frame, calendar)
    assert out["ret"].tolist() == pytest.approx([0.01, 1.02 * 1.03 - 1.0])
    assert out["exposure"].tolist() == [1.0, 0.5]


def test_correlation_on_common_days_and_on_the_worst_days_of_the_reference():
    days = pd.bdate_range("2020-01-06", periods=50)
    ref = pd.Series(np.linspace(-0.05, 0.05, 50), days)
    a = ref.copy()
    b = ref.where(ref > ref.quantile(0.2), -ref)   # moves against a on the 10 worst days
    row = lib.correlation_row(a, b.iloc[:-1], ref)
    assert row["n_days"] == 49 and row["n_worst"] == 10
    assert row["correlation_worst"] == pytest.approx(-1.0)
    assert lib.correlation_row(a.iloc[:5], b, ref)["correlation"] is None


def test_month_end_index_is_rounded_and_the_drawdown_comes_from_the_rounded_index():
    days = pd.DatetimeIndex(["2020-01-02", "2020-01-31", "2020-02-28", "2020-03-02"])
    net = pd.Series([0.10, 0.00333, -0.10, 0.05], days)
    out = lib.month_end(net, index_digits=1)
    assert out["dates"] == ["2020-01-31", "2020-02-28", "2020-03-02"]
    assert out["index"] == [110.4, 99.3, 104.3]
    assert out["drawdown"] == [0.0, round(99.3 / 110.4 - 1, 4), round(104.3 / 110.4 - 1, 4)]
    loss = lib.month_end(pd.Series([-0.2], days[:1]))
    assert loss["drawdown"] == [-0.2]   # measured from the start value of 100
    months = lib.monthly_returns(net)
    assert months["months"] == ["2020-01", "2020-02", "2020-03"]
    assert months["net"] == pytest.approx([1.1 * 1.00333 - 1, -0.10, 0.05], abs=1e-6)


def test_json_has_no_nan(tmp_path):
    lib.write_json(tmp_path / "a" / "x.json", {"a": float("nan"), "b": np.float64(1.5),
                                               "c": pd.Timestamp("2020-01-02")})
    text = (tmp_path / "a" / "x.json").read_text()
    assert "NaN" not in text and '"a": null' in text and '"c": "2020-01-02"' in text
