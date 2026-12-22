"""The replication combination of two excess-return series, by hand."""

import numpy as np
import pandas as pd
import pytest
from bench.panel import synthetic_panel

from tests_multi_premium import PARAMS, combine

from .hand import DAYS, DECIDED, FIRST_FILL, zigzag


def frame(net: pd.Series, extra_cost: float = 0.0) -> pd.DataFrame:
    return pd.DataFrame({"net": net, "net_2x": net - extra_cost})


def test_returns_on_other_dates_are_compounded_onto_the_french_dates():
    dates = pd.DatetimeIndex(["2009-01-02", "2009-01-06", "2009-01-07", "2009-01-09",
                              "2009-01-12"])
    own = pd.Series([0.01, 0.02, 0.03, 0.05],
                    index=pd.DatetimeIndex(["2009-01-05", "2009-01-06", "2009-01-09",
                                            "2009-01-12"]))
    got = combine.onto_dates(own, dates)
    assert np.isnan(got.iloc[0])
    np.testing.assert_allclose(got.iloc[1:], [1.01 * 1.02 - 1, 0.0, 0.03, 0.05])
    assert np.isnan(combine.onto_dates(own.iloc[:2], dates).iloc[2:]).all()
    with pytest.raises(ValueError, match="hole"):
        combine.onto_dates(own.where(own > 0.01), dates)
    with pytest.raises(ValueError, match="reach back"):
        combine.onto_dates(own, dates[1:])


def test_the_replication_settings():
    assert PARAMS["replication"] == {
        "first_fill": "1985-07-01", "budgets": {"rb_core": 1.0, "xa_trend": 1.0},
        "remainder": "rb_core", "share_cost_bps": 5}


def two_series():
    a, b = zigzag(0.01), zigzag(0.01)
    a.loc["2009-01-07"], b.loc["2009-01-07"] = 0.02, -0.01
    return frame(a, 0.001), frame(b, 0.002)


def test_half_and_half_with_the_shares_drifting_and_no_netting():
    core, trend = two_series()
    out = combine.combine(core, trend, "sd_252", first_fill=FIRST_FILL)
    assert out.index[0] == FIRST_FILL and out["before_cost"].iloc[0] == 0
    np.testing.assert_allclose(out[["share_rb_core", "share_xa_trend"]].iloc[0], [0.5, 0.5])
    z = core["net"].loc["2009-01-05"]
    assert out["before_cost"].loc["2009-01-05"] == pytest.approx(z, abs=1e-15)
    assert out["before_cost"].loc["2009-01-07"] == pytest.approx(0.5 * 0.02 - 0.5 * 0.01)
    after = out.loc["2009-01-07", ["share_rb_core", "share_xa_trend"]].to_numpy()
    np.testing.assert_allclose(after, np.array([1.02, 0.99]) / 2.01)
    day = "2009-01-08"
    want = after @ [core["net"].loc[day], trend["net"].loc[day]]
    assert out["before_cost"].loc[day] == pytest.approx(want, abs=1e-15)
    want_2x = after @ [core["net_2x"].loc[day], trend["net_2x"].loc[day]]
    assert out["before_cost_2x"].loc[day] == pytest.approx(want_2x, abs=1e-15)
    assert (out["cost"] == 0).all()
    np.testing.assert_allclose(out["net"], out["before_cost"], rtol=0, atol=1e-15)


def test_the_cost_on_share_changes():
    core, trend = two_series()
    # opposite moves of one size: c stays near half, the shares drift 2.5% away from it
    core.loc["2009-01-07", "net"], trend.loc["2009-01-07", "net"] = 0.05, -0.05
    out = combine.combine(core, trend, "sd_252", cost_bps=5.0, first_fill=FIRST_FILL)
    assert out["cost"].iloc[0] == pytest.approx(5e-4 * 1.0)  # both shares from 0 to half
    fill = pd.Timestamp("2009-02-02")
    before = out.loc["2009-01-30", ["share_rb_core", "share_xa_trend"]].to_numpy()
    assert np.abs(before - 0.5).max() > 0.02
    traded = np.abs(out.loc[fill, ["share_rb_core", "share_xa_trend"]] - before).sum()
    assert out["cost"].loc[fill] > 0
    assert traded == pytest.approx(out["cost"].loc[fill] / 5e-4, rel=0.05)  # drift of the day
    np.testing.assert_allclose(out["net"], (1 + out["before_cost"]) * (1 - out["cost"]) - 1)
    np.testing.assert_allclose(out["net_2x"],
                               (1 + out["before_cost_2x"]) * (1 - 2 * out["cost"]) - 1)
    assert (out["cost"].drop([FIRST_FILL, fill]) == 0).all()


def test_k2_is_absent_until_it_has_252_returns():
    core = frame(zigzag(0.01))
    start = DAYS[DAYS.get_loc(pd.Timestamp("2009-03-31")) - 251]
    out = combine.combine(core, frame(zigzag(0.01).loc[start:]), "sd_252",
                          first_fill=FIRST_FILL)
    assert (out["share_xa_trend"].loc[:"2009-03-31"] == 0).all()
    assert (out["share_rb_core"].loc[:"2009-03-31"] == 1).all()
    np.testing.assert_allclose(out.loc["2009-04-01", ["share_rb_core", "share_xa_trend"]],
                               [0.5, 0.5])


def test_the_two_cells_through_the_bench():
    core, trend = two_series()
    rf = pd.Series(0.0, index=DAYS)
    p = synthetic_panel(pd.DataFrame({"SYNX": 100.0}, index=DAYS), rf, eval_start=FIRST_FILL)
    grid = combine.run_combination(p, core, trend, info=None, cost_bps=5.0,
                                   first_fill=FIRST_FILL)
    assert grid.cells == [{"vol": "sd_252"}, {"vol": "sd_756"}]
    for cell, result in zip(grid.cells, grid.results, strict=True):
        own = combine.combine(core, trend, cell["vol"], cost_bps=5.0, first_fill=FIRST_FILL)
        np.testing.assert_allclose(result.daily["excess"], own["net"], atol=1e-15)
        np.testing.assert_allclose(result.daily["excess_2x"], own["net_2x"], atol=1e-15)
    np.testing.assert_allclose(grid.average.daily["excess"],
                               (grid.results[0].daily["excess"]
                                + grid.results[1].daily["excess"]) / 2)
    assert DECIDED not in grid.average.daily.index
