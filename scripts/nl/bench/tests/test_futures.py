"""Tests of the futures account. All data are made up."""

import json

import numpy as np
import pandas as pd
import pytest
from bench import futures as futures_mod
from bench import panel as panel_mod
from bench.engine import MissingPrice, Ruin, RunInfo
from bench.futures import Spec, contracts_from_multiple, run_futures
from bench.panel import Panel, synthetic_panel
from bench.validate import from_result

NAN = np.nan
CAL = pd.bdate_range("2020-01-01", periods=10)
SPEC = Spec(multiplier=10, tick_size=0.25, ticks_per_side=1, fee=1.0)  # 3.50 a contract a side
C1 = [100, 102, 101, NAN, NAN]
C2 = [103, 105, 104, 106, 108]


def one(c1=C1, c2=C2, held=("C1", "C1", "C2", "C2", "C2"), name="SYNF"):
    index = CAL[: len(c1)]
    return ({name: pd.DataFrame({"C1": c1, "C2": c2}, index=index, dtype=float)},
            {name: pd.Series(list(held), index=index)})


def targets(rows, name="SYNF"):
    return pd.DataFrame({name: [rows[i] for i in sorted(rows)]}, index=CAL[sorted(rows)])


def run(market_, rows, *, rf=0.0, cash="zero", capital=10_000.0, whole=True, lag=1,
        spec=SPEC, **kwargs):
    contracts, held = market_
    name = next(iter(contracts))
    weights = rows if isinstance(rows, pd.DataFrame) else targets(rows, name)
    return run_futures(contracts, held, weights, {name: spec}, rf=pd.Series(rf, index=CAL),
                       cash=cash, capital=capital, whole=whole, lag=lag, info=None, **kwargs)


def close(actual, expected, tol=1e-9):
    np.testing.assert_allclose(np.asarray(actual, float), np.asarray(expected, float),
                               rtol=0, atol=tol)


def test_pnl_and_roll_by_hand():
    res = run(one(), {0: 1.0})
    # day 1: 10,000 / (102 x 10) = 9.8, so 9 contracts, 9 x 3.50 = 31.50
    # day 2: 9 x 10 x (101 - 102) = -90, then roll: close 9 C1, open 9 C2, 18 x 3.50 = 63
    # days 3 and 4: 9 x 10 x 2 = 180, on the C2 price of day 2 (104), not on C1's
    nav = [10_000, 9968.5, 9815.5, 9995.5, 10175.5]
    close(res.nav, nav)
    close(res.daily["net"], [0, *(np.diff(nav) / nav[:-1])])
    close(res.daily["cost"], [0, 31.5 / 10_000, 63 / 9878.5, 0, 0])
    close(res.daily["pre"].iloc[2], -90 / 9968.5)
    close(res.daily["turnover"], [0, 9 * 1020 / 10_000, 9 * (1010 + 1040) / 9878.5, 0, 0])
    close(res.daily["exposure"], [0, 0, 9 * 1020 / 9968.5, 9 * 1040 / 9815.5,
                                  9 * 1060 / 9995.5])
    close(res.daily["n_pos"], [0, 0, 1, 1, 1])
    close(res.positions["SYNF"], [0, 9, 9, 9, 9])
    assert list(res.contract["SYNF"]) == ["C1", "C1", "C2", "C2", "C2"]
    assert res.diagnostics["rolls"] == [{"date": "2020-01-03", "instrument": "SYNF", "from": "C1",
                                         "to": "C2", "closed": 9.0, "opened": 9.0,
                                         "stale_close": False}]
    close(res.daily["net_2x"].iloc[1], -2 * 31.5 / 10_000)
    close(res.contributions.sum(), res.daily["net"].sum())
    settings = res.diagnostics["settings"]
    assert from_result(res).lag == 1 and settings["kind"] == "synthetic"
    json.dumps(settings)  # goes into meta.json


def test_roll_on_a_rebalance_day_uses_the_new_count():
    res = run(one(), {0: 1.0, 1: 0.5})
    # day 2: 0.5 x 9878.5 / 1040 = 4.7: close 9 C1, open 4 C2, 13 x 3.50
    close(res.positions["SYNF"].iloc[2], 4)
    close(res.daily["cost"].iloc[2], 13 * 3.5 / 9878.5)


def test_collateral_earns_tbill_and_excess_is_the_trading_result():
    res = run(one(), {0: 1.0}, rf=1e-4, cash="tbill")
    nav0 = 10_000 * (1 + 1e-4)
    close(res.nav.iloc[:2], [nav0, nav0 * (1 + 1e-4) - 31.5])
    close(res.daily["cash_income"], [1e-4] * 5, tol=1e-15)
    previous = res.nav.shift().fillna(10_000)
    close(res.daily["excess"] * previous, [0, -31.5, -90 - 63, 180, 180], tol=1e-6)
    zero = run(one(), {0: 1.0}, rf=1e-4, cash="zero")
    close(zero.daily["excess"].iloc[0], -1e-4)


def test_fractional_and_short():
    res = run(one(), {0: 1.0}, whole=False)
    close(res.positions["SYNF"].iloc[1], 10_000 / 1020)
    short = run(one(), {0: -1.0})
    close(short.positions["SYNF"].iloc[1], -9)  # toward zero
    close(short.nav, [10_000, 9968.5, 9995.5, 9815.5, 9635.5])
    close(short.daily["short"].iloc[2], 9 * 1020 / 9968.5)


def test_negative_prices_work_in_price_differences():
    held = ("C1", "C1", "C2", "C2")
    res = run(one([20, 5, -10, NAN], [8, -2, -4, -5], held), {0: 0.1})
    # 0.1 x 10,000 / 50 = 20 contracts; -3000 on C1; roll at -10 / -4; -200 on C2
    close(res.nav, [10_000, 9930, 9930 - 3000 - 140, 9930 - 3000 - 140 - 200])
    with pytest.raises(ValueError, match="notional target"):
        run(one([20, 5, -10, NAN], [8, -2, -4, -5], held), {0: 0.1, 1: 0.1})
    flat = run(one([20, 5, -10, NAN], [8, -2, -4, -5], held), {0: 0.1, 1: 0.0})
    close(flat.positions["SYNF"], [0, 20, 0, 0])  # closing needs no sizing


def test_missing_price_of_the_contract_held():
    mk = one([100, 102, NAN, 101, 103], C2, ("C1",) * 5)
    with pytest.raises(MissingPrice, match="SYNF.*2020-01-03.*held"):
        run(mk, {0: 1.0})
    res = run(mk, {0: 1.0}, missing="hold")
    close(res.nav, [10_000, 9968.5, 9968.5, 9878.5, 10_058.5])
    assert res.diagnostics["n_missing_prices"] == 1


def test_target_without_a_price_is_refused():
    mk = one([100, NAN, 101, 102, 103], C2, ("C1",) * 5)
    with pytest.raises(MissingPrice, match="refused"):
        run(mk, {0: 1.0})
    res = run(mk, {0: 1.0}, missing="hold")
    close(res.positions["SYNF"], [0, 0, 0, 0, 0])
    assert res.diagnostics["skipped_orders"][0]["date"] == "2020-01-02"
    assert res.diagnostics["n_skipped_orders"] == 1


def test_roll_without_a_price():
    late = one(C1[:3] + [103, NAN], [103, 105, NAN, 106, 108])
    with pytest.raises(MissingPrice, match="roll into"):
        run(late, {0: 1.0})
    res = run(late, {0: 1.0}, missing="hold")
    assert list(res.contract["SYNF"]) == ["C1", "C1", "C1", "C2", "C2"]
    assert res.diagnostics["n_postponed_rolls"] == 1
    close(res.nav, [10_000, 9968.5, 9878.5, 9878.5 + 180 - 63, 9995.5 + 180])

    gone = one([100, 102, NAN, NAN, NAN], C2)
    res = run(gone, {0: 1.0}, missing="hold")
    assert res.diagnostics["rolls"][0]["stale_close"] is True
    close(res.nav.iloc[2], 9968.5 - 63)  # closed at the last price seen, 102


def test_targets_that_round_to_no_contract_are_counted():
    res = run(one(), {0: 0.05})
    close(res.positions["SYNF"], 0 * res.positions["SYNF"])
    assert res.diagnostics["n_rounded_to_zero"] == 1
    assert res.diagnostics["mean_abs_weight_error"] == pytest.approx(0.05)


def test_account_starts_with_the_capital_at_the_first_reported_day():
    contracts, held = one([100, 100, 150, 160], [1] * 4, ("C1",) * 4)
    levels = pd.DataFrame({"SYNF": [1.0, 1, 1, 1]}, index=CAL[:4])
    panel = synthetic_panel(levels, eval_start=CAL[3])
    res = run_futures(contracts, held, targets({0: 1.0}), {"SYNF": SPEC},
                      rf=panel.rf, cash="zero", capital=10_000, whole=True, lag=0,
                      info=None, panel=panel)
    # 10 contracts from day 0; 4,965 + 5,000 = 14,965 at day 2; scaled to 10,000: 6 contracts
    close(res.positions["SYNF"], [6])
    close(res.nav, [10_000 + 6 * 10 * 10])
    close(res.daily["exposure"], [6 * 1500 / 10_000])


def test_two_markets_and_a_dict_of_specs():
    a, ha = one()
    b, hb = one([50, 50, 51, 52, 53], C2, ("C1",) * 5, name="SYNG")
    frame = pd.DataFrame({"SYNF": [1.0], "SYNG": [-1.0]}, index=CAL[[0]])
    terms = {"multiplier": 100, "tick_size": 0.01, "ticks_per_side": 2, "fee": 0.5}
    res = run_futures({**a, **b}, {**ha, **hb}, frame, {"SYNF": SPEC, "SYNG": terms},
                      rf=pd.Series(0.0, CAL), cash="zero", capital=100_000, whole=True,
                      info=None)
    close(res.positions.iloc[1], [98, -20])
    close(res.daily["cost"].iloc[1], (98 * 3.5 + 20 * 2.5) / 100_000)
    close(res.contributions.sum(), res.daily["net"].sum())
    # SYNG loses 20 x 100 x 1 on each of days 2 to 4, each a fraction of that day's starting NAV
    lost = sum(-20 * 100 / res.nav.iloc[i - 1] for i in (2, 3, 4))
    close(res.contributions["SYNG"], lost - 20 * 2.5 / 100_000, tol=1e-12)


def test_contracts_from_multiple_give_same_contract_returns():
    idx = CAL[:6]
    df = pd.DataFrame({
        "price": [100, 101, 103, 110, 112, 90],
        "price_contract": ["03", "03", "03", "06", "06", "09"],
        "carry": [105, 106, 108, 115, 117, 95],
        "carry_contract": ["06", "06", "06", "09", "09", "12"],
        "forward": [104, 105, 108, 114, 89, 94],
        "forward_contract": ["06", "06", "06", "09", "09", "12"]}, index=idx)
    contracts, held = contracts_from_multiple(df)
    assert list(held) == ["03", "03", "06", "06", "09", "09"]
    assert contracts.loc[idx[2], "06"] == 108 and contracts.loc[idx[4], "09"] == 89
    free = Spec(1, 0, 0, 0)
    weights = pd.DataFrame({"SYNF": 1.0}, index=idx)
    res = run_futures({"SYNF": contracts}, {"SYNF": held}, weights, {"SYNF": free},
                      rf=pd.Series(0.0, idx), cash="zero", capital=1e6, whole=False, lag=0,
                      info=None)
    expected = [0, 101 / 100 - 1, 103 / 101 - 1, 110 / 108 - 1, 112 / 110 - 1, 90 / 89 - 1]
    close(res.daily["net"], expected, tol=1e-12)
    with pytest.raises(ValueError, match="missing columns"):
        contracts_from_multiple(df.drop(columns="forward"))


def test_no_dependence_on_later_prices():
    rng = np.random.default_rng(1)
    c1, c2 = (100 + np.cumsum(rng.normal(0, 1, 10)) for _ in range(2))
    held = ("C1",) * 4 + ("C2",) * 6
    weights = {i: float(rng.uniform(-1, 1)) for i in range(0, 10, 2)}
    base = run(one(c1, c2, held), weights, rf=1e-4, cash="tbill", capital=1e5)
    for t in (2, 4, 7):
        other = run(one(np.r_[c1[: t + 1], c1[t + 1:] + 5], np.r_[c2[: t + 1], c2[t + 1:] - 3],
                        held), weights, rf=1e-4, cash="tbill", capital=1e5)
        pd.testing.assert_frame_equal(other.daily.iloc[: t + 1], base.daily.iloc[: t + 1],
                                      check_exact=True)


def test_bad_input_and_ruin():
    with pytest.raises(Ruin, match="2020-01-03"):
        run(one([100, 100, 1, 1, 1], C2, ("C1",) * 5), {0: 3.0})
    with pytest.raises(ValueError, match="contract without prices"):
        run(one(held=("C9",) * 5), {0: 1.0})
    with pytest.raises(ValueError, match="unknown"):
        run(one(), targets({0: 1.0}, "SYNX"))
    with pytest.raises(ValueError, match="capital"):
        run(one(), {0: 1.0}, capital=0)
    with pytest.raises(ValueError, match="multiplier"):
        Spec(0, 1, 1, 1)


def test_real_markets_need_a_panel_and_are_registered(monkeypatch):
    written = []
    monkeypatch.setattr(futures_mod, "register_run", lambda *a: written.append(a))
    contracts, held = one(name="CL")
    with pytest.raises(ValueError, match="pass panel"):
        run((contracts, held), {0: 1.0})
    levels = pd.DataFrame({"CL": [1.0] * 5}, index=CAL[:5])
    rf = pd.Series(0.0, CAL[:5])
    panel = Panel(prices=levels, rf=rf, dataset="toy", kind="locked", candidate="cand",
                  eval_start=CAL[0], eval_end=CAL[4], token=panel_mod._TOKEN)
    args = (contracts, held, targets({0: 1.0}, "CL"), {"CL": SPEC})
    kwargs = {"rf": rf, "cash": "zero", "capital": 10_000, "whole": True, "panel": panel}
    with pytest.raises(ValueError, match="purpose"):
        run_futures(*args, **kwargs, info=RunInfo("t", "cand", "h", "dev", {}))
    with pytest.raises(ValueError, match="needs info"):
        run_futures(*args, **kwargs, info=None)
    info = RunInfo("t", "cand", "h", "locked", {})
    res = run_futures(*args, **kwargs, info=info)
    (got, dataset, window, excess, ppy, note), = written
    assert (got, dataset, len(window), ppy) == (info, "toy", 5, 252)
    assert "futures" in note
    close(excess, res.daily["excess"])
    with pytest.raises(ValueError, match="probe"):
        run_futures(*args, **{**kwargs, "panel": panel.with_prices(levels)}, info=info)
