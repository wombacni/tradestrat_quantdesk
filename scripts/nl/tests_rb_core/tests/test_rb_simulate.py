"""The mixed-cost simulation: by hand, against ``futures.run_futures`` (contracts, rolls) and
against ``engine.run_weights`` (drift, costs, cash, unfilled orders)."""

import numpy as np
import pandas as pd
import pytest
from bench import engine, futures, series
from bench.panel import synthetic_panel
from rb_toy import synthetic_contracts
from tests_rb_core import load, simulate

TOL = 1e-10


def flat_market(prices: pd.DataFrame, side: dict) -> dict:
    """No rolls; one side costs ``side[leg]`` wherever there is a price."""
    ones = pd.DataFrame(1.0, prices.index, prices.columns)
    none = ones * np.nan
    return {"priced": prices.notna(), "side": ones * pd.Series(side),
            "roll": ones == 0, "roll_old": none.copy(), "roll_new": none.copy(), "ratio": ones}


def run(prices, rows, market, sizing="before_cost", cash="zero", rf=None):
    rf = pd.Series(0.0, prices.index) if rf is None else rf
    return simulate.simulate(prices, rows, market, rf=rf, cash=cash, lag=1,
                             start=prices.index[0], end=prices.index[-1], sizing=sizing)


def test_fill_drift_and_costs_by_hand():
    dates = pd.bdate_range("2000-01-03", periods=4)
    prices = pd.DataFrame({"A": [100.0, 100.0, 110.0, 110.0], "B": [100.0, 100.0, 95.0, 95.0]},
                          dates)
    rows = pd.DataFrame({"A": [0.5], "B": [0.5]}, dates[:1])
    book = run(prices, rows, flat_market(prices, {"A": 0.001, "B": 0.003}))
    cost = 0.5 * 0.001 + 0.5 * 0.003
    assert book.daily["cost"].iloc[1] == pytest.approx(cost, rel=1e-12)
    assert book.daily["net"].iloc[1] == pytest.approx(-cost, rel=1e-12)
    assert book.daily["net_2x"].iloc[1] == pytest.approx(-2 * cost, rel=1e-12)
    assert book.daily["turnover"].iloc[1] == pytest.approx(1.0)
    # sized before the day's costs: the weights after the fill are target / (1 - cost)
    held = np.array([0.5, 0.5]) / (1 - cost)
    np.testing.assert_allclose(book.held.iloc[2], held, rtol=1e-13)
    pre = held @ [0.10, -0.05]
    assert book.daily["net"].iloc[2] == pytest.approx(pre, rel=1e-12)
    np.testing.assert_allclose(book.held.iloc[3], held * [1.10, 0.95] / (1 + pre), rtol=1e-13)
    after = run(prices, rows, flat_market(prices, {"A": 0.001, "B": 0.003}), sizing="after_cost")
    np.testing.assert_allclose(after.held.iloc[2], [0.5, 0.5], rtol=1e-13)


def test_roll_cost_and_notional_by_hand():
    dates = pd.bdate_range("2000-01-03", periods=4)
    prices = pd.DataFrame({"A": [100.0, 100.0, 100.0, 100.0]}, dates)
    market = flat_market(prices, {"A": 0.001})
    market["roll"].iloc[2] = True
    for name, value in (("roll_old", 0.002), ("roll_new", 0.003), ("ratio", 1.05)):
        market[name].iloc[2] = value
    rows = pd.DataFrame({"A": [1.0]}, dates[:1])
    book = run(prices, rows, market)
    weight = 1 / (1 - 0.001)
    # both sides on the whole position; the contracts stay, so the notional is 5% larger
    cost = weight * 0.002 + weight * 1.05 * 0.003
    assert book.daily["cost"].iloc[2] == pytest.approx(cost, rel=1e-12)
    assert book.daily["turnover"].iloc[2] == pytest.approx(weight * 2.05, rel=1e-12)
    assert book.held["A"].iloc[3] == pytest.approx(weight * 1.05 / (1 - cost), rel=1e-12)
    assert book.rolls == [{"date": "2000-01-05", "leg": "A", "weight": pytest.approx(weight)}]
    # above 100% needs no loan where all legs are excess returns, but is one with T-bill cash
    with pytest.raises(ValueError, match="loan"):
        run(prices, rows, market, cash="tbill")


def test_an_order_without_a_price_is_skipped_and_listed():
    dates = pd.bdate_range("2000-01-03", periods=4)
    prices = pd.DataFrame({"A": [100.0, np.nan, 101.0, 101.0], "B": [100.0] * 4}, dates)
    rows = pd.DataFrame({"A": [0.5], "B": [0.5]}, dates[:1])
    book = run(prices, rows, flat_market(prices, {"A": 0.001, "B": 0.001}))
    assert [s["leg"] for s in book.skipped] == ["A"]
    assert book.held["A"].iloc[-1] == 0.0
    assert book.daily["cost"].iloc[1] == pytest.approx(0.0005)


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_against_run_futures(seed):
    calendar = pd.bdate_range("2000-01-03", periods=400)
    terms = {"SYN_A": (0.05, 2.0, 100.0, 23), "SYN_B": (0.02, 0.0, 1000.0, 41),
             "SYN_C": (0.10, 1.5, 10.0, 17)}  # spread, per block, point size, rows per contract
    rng = np.random.default_rng(100 + seed)
    contracts, held, specs, tables = {}, {}, {}, {}
    for k, (name, (spread, fee, size, every)) in enumerate(terms.items()):
        frame = synthetic_contracts(calendar, seed + k, every)
        if name == "SYN_B":  # days without a price, never a roll day or the day before one
            changes = frame["price_contract"] != frame["price_contract"].shift(-1)
            safe = calendar[~(changes | changes.shift(1, fill_value=False)).to_numpy()]
            fill_days = calendar[21::21].intersection(safe)[2:5]  # orders that must fail
            gone = fill_days.union(pd.DatetimeIndex(rng.choice(safe[50:-5], 25, False)))
            frame = frame.drop(gone)
        contracts[name], held[name] = futures.contracts_from_multiple(frame)
        specs[name] = futures.Spec(size, spread, 1.0, fee)
        tables[name] = load.onto_calendar(
            load.market_table(frame, spread=spread, per_block=fee, pointsize=size), calendar)
    data = load.replication_data(tables)
    decisions = calendar[20::21]
    weights = rng.dirichlet(np.ones(3), len(decisions))
    targets = pd.DataFrame(weights, decisions, list(terms))
    rf = pd.Series(0.0, calendar)
    theirs = futures.run_futures(contracts, held, targets, specs, rf=rf, cash="zero",
                                 capital=1e9, whole=False, info=None, lag=1, missing="hold")
    mine = run(data["prices"], targets, data["extra"])
    assert theirs.daily.index.equals(mine.daily.index)
    for column in ("net", "net_2x", "cost", "turnover", "exposure", "pre"):
        np.testing.assert_allclose(mine.daily[column], theirs.daily[column], rtol=0, atol=TOL,
                                   err_msg=column)
    np.testing.assert_allclose(mine.held, theirs.held, rtol=0, atol=TOL)
    np.testing.assert_allclose(mine.contributions, theirs.contributions, rtol=0, atol=TOL)
    assert len(mine.rolls) == len(theirs.diagnostics["rolls"]) > 20
    assert len(mine.skipped) == len(theirs.diagnostics["skipped_orders"]) >= 3


def test_against_engine_run_weights():
    calendar = pd.bdate_range("2000-01-03", periods=500)
    rng = np.random.default_rng(7)
    names = ["SYN_A", "SYN_B", "SYN_C"]
    returns = pd.DataFrame(rng.normal(0.0002, 0.012, (500, 3)), calendar, names)
    prices = series.levels(returns)
    decisions = calendar[10::21]
    prices.loc[decisions[[2, 5, 9]] + pd.offsets.BDay(1), "SYN_B"] = np.nan  # fill days
    prices.iloc[[33, 34, 35, 120], 2] = np.nan
    # small targets: a skipped order then never needs a loan, which the engine would charge
    weights = 0.45 * rng.dirichlet(np.ones(3), len(decisions))
    targets = pd.DataFrame(weights, decisions, names)
    rf = pd.Series(rng.uniform(0, 3e-4, 500), calendar)
    bps = {"SYN_A": 2.0, "SYN_B": 5.0, "SYN_C": 25.0}
    panel = synthetic_panel(prices, rf=rf, eval_start=calendar[15])
    theirs = engine.run_weights(panel, targets, engine.Costs(bps=bps), cash="tbill", info=None,
                                lag=1, missing="hold")
    market = flat_market(prices, {k: v / 1e4 for k, v in bps.items()})
    mine = simulate.simulate(prices, targets, market, rf=rf, cash="tbill", lag=1,
                             start=calendar[15], end=calendar[-1], sizing="after_cost")
    assert theirs.daily.index.equals(mine.daily.index)
    for column in ("net", "net_2x", "cost", "turnover", "exposure", "pre", "excess"):
        np.testing.assert_allclose(mine.daily[column], theirs.daily[column], rtol=0, atol=TOL,
                                   err_msg=column)
    np.testing.assert_allclose(mine.held, theirs.held, rtol=0, atol=TOL)
    np.testing.assert_allclose(mine.contributions, theirs.contributions, rtol=0, atol=TOL)
    assert len(mine.skipped) == len(theirs.diagnostics["skipped_orders"]) == 3
