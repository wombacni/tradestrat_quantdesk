"""The whole development run on made-up sleeves: guard, the four cells through the engine with
the pre-registered costs, the grid average as headline, the average book in whole shares."""

import numpy as np
import pandas as pd
import pytest
from bench import engine, guard, prereg, registry, shares, validate

from tests_multi_premium import CANDIDATE, HYPOTHESIS, PARAMS, TEAM, books, inputs, rule, toy


@pytest.fixture
def run(nl_root):
    pre = prereg.load(CANDIDATE)
    data = toy.market(0)
    panel = guard.dev_panel(CANDIDATE, toy.fetch(data))
    costs = toy.costs_of(pre)
    info = engine.RunInfo(team=TEAM, candidate=CANDIDATE, hypothesis_id=HYPOTHESIS,
                          purpose="dev", params={"roster_of": "toy"})
    grid = engine.run_grid(panel, rule.signal, pre.grid, costs, cash="tbill", info=info, lag=1,
                           missing=PARAMS["missing"], delisting=inputs.delisting_of(panel))
    return pre, panel, costs, info, grid


def test_the_preregistered_costs(run):
    pre, _, costs, _, grid = run
    assert costs.bps["SYNSPY"] == 2 and costs.bps["SYNMUB"] == 15 and costs.bps["*"] == 5
    assert costs.bps["SYNAFB"] == 15 and costs.bps[toy.CRYPTO] == 0
    assert pre.costs["bps"]["CRYPTO_SLEEVE"] == 0
    settings = grid.results[0].diagnostics["settings"]
    assert settings["financing_spread"] == 0.025 and settings["borrow_bps"] == 50
    assert settings["lag"] == 1 and settings["cash"] == "tbill"


def test_the_headline_is_the_average_of_the_four_cells(run):
    pre, panel, _, _, grid = run
    assert panel.eval_start == pd.Timestamp("2009-01-02")
    head = validate.headline(pre, grid)
    assert head.kind == "grid_average" and head.settings["cells"] == 4 and head.lag == 1
    assert head.daily.index[0] == pd.Timestamp("2009-01-02")
    np.testing.assert_allclose(head.daily["net"], sum(r.daily["net"] for r in grid.results) / 4)
    first = head.daily.iloc[0]
    assert first["gross"] == pytest.approx(panel.rf.loc["2009-01-02"], abs=1e-15)  # still cash
    assert first["cost"] > 0  # filled at this close
    assert (head.daily["net_2x"] <= head.daily["net"] + 1e-15).all()
    assert head.daily["exposure"].max() < 1.45  # 1.3 on order days, then drift
    assert head.daily["turnover"].sum() > 1
    assert (grid.excess.std() > 0).all()
    assert registry.own_trials(CANDIDATE) == 4  # one registry row per cell, in the temporary root
    last = str(panel.prices.index[-1].date())
    for result in grid.results:  # only an order of the last day has no fill
        assert {u["decision_date"] for u in result.diagnostics["unfilled"]} <= {last}


def test_the_delisted_names_leave_the_book_with_their_delisting_return(run):
    _, panel, _, _, grid = run
    assert inputs.delisting_of(panel) == {"*": -0.3}
    gone = {d["instrument"] for r in grid.results for d in r.diagnostics["delistings"]}
    assert gone <= set(toy.DELISTS)
    for name, day in toy.DELISTS.items():
        assert (grid.average.held[name].loc[day:].iloc[1:] == 0).all()


def test_the_average_book_in_whole_shares(run):
    _, panel, costs, info, grid = run
    rows = [rule.signal(panel, **cell) for cell in grid.cells]
    book = books.average_book(panel, rows, costs)
    close, dividends, splits = books.whole_share_inputs(panel, fractional=[toy.CRYPTO])
    out = shares.run_shares(
        close, book, costs, rf=panel.rf, cash="tbill", capital=PARAMS["whole_shares"]["capital"],
        dividends=dividends, splits=splits, missing=PARAMS["missing"],
        delisting=inputs.delisting_of(panel), panel=panel, info=info)
    assert out.comparison["correlation"] > 0.99
    assert abs(out.comparison["tracking_difference"]) < 0.01
    whole = books.orders_per_month(out.shares, close, splits)
    every = books.whole_share_inputs(panel, fractional=list(panel.prices.columns))
    fine = shares.run_shares(
        every[0], book, costs, rf=panel.rf, cash="tbill", dividends=every[1], splits=every[2],
        missing=PARAMS["missing"], delisting=inputs.delisting_of(panel), panel=panel, info=info)
    assert 1 < whole <= books.orders_per_month(fine.shares, every[0], every[2])
    alone = engine.run_weights(panel, book, costs, cash="tbill", info=info, missing="hold",
                               delisting=inputs.delisting_of(panel))
    np.testing.assert_allclose(alone.daily["net"].sum(), grid.average.daily["net"].sum(),
                               atol=0.02)


def test_the_benchmarks_run(run):
    _, panel, _, info, _ = run
    sixty = books.sixty_forty(panel, {"SYNSPY": 0.6, "SYNIEF": 0.4})
    both = engine.run_weights(panel, sixty, engine.Costs(bps={"SYNSPY": 2.0, "SYNIEF": 5.0}),
                              cash="tbill", info=info)
    assert both.daily["exposure"].iloc[1:].between(0.9, 1.1).all()
    spy = engine.run_weights(panel, books.spy_alone(panel, "SYNSPY"), engine.Costs(bps=0.0),
                             cash="tbill", info=info)
    level = panel.prices["SYNSPY"].loc[panel.eval_start :]
    np.testing.assert_allclose(spy.daily["net"].iloc[1:], level.pct_change().iloc[1:],
                               atol=1e-12)
    k1 = books.sleeve_alone(panel, "rb_core")
    assert k1.index.equals(both.daily.index)
