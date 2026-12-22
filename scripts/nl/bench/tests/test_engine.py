"""Tests of the weights engine. All data are made up; expected values are written as arithmetic."""

import time

import numpy as np
import pandas as pd
import pytest
from bench import engine
from bench import panel as panel_mod
from bench.engine import Costs, MissingPrice, Ruin, RunInfo, run_grid, run_weights
from bench.panel import Panel, synthetic_panel

from quantdesk.backtest import run_backtest

NAN = np.nan
FREE = Costs(0.0, borrow_bps=0.0, financing_spread=0.0)


def days(n):
    return pd.bdate_range("2020-01-01", periods=n)


def prices(**cols):
    return pd.DataFrame(cols, index=days(len(next(iter(cols.values())))), dtype=float)


def panel_of(p, rf=0.0, eval_start=None):
    return synthetic_panel(p, rf=pd.Series(rf, index=p.index), eval_start=eval_start)


def orders(p, rows):
    """Weights frame from {day number: {instrument: weight}}."""
    frame = pd.DataFrame([rows[i] for i in sorted(rows)], index=p.index[sorted(rows)])
    return frame.reindex(columns=p.columns).fillna(0.0)


def run(p, rows, costs=FREE, *, rf=0.0, cash="zero", lag=1, **kwargs):
    weights = rows if isinstance(rows, pd.DataFrame) else orders(p, rows)
    return run_weights(panel_of(p, rf), weights, costs, cash=cash, lag=lag, info=None, **kwargs)


def close(actual, expected, tol=1e-12):
    np.testing.assert_allclose(np.asarray(actual, float), np.asarray(expected, float),
                               rtol=0, atol=tol)


# ------------------------------------------------------------------------------- hand examples
def test_drift_and_cost_by_hand():
    p = prices(SYNA=[100, 110, 99, 99, 118.8], SYNB=[50, 50, 55, 44, 44])
    res = run(p, {0: {"SYNA": 0.5, "SYNB": 0.5}, 3: {"SYNA": 1.0, "SYNB": 0.0}}, Costs(10.0))
    d = res.daily
    # day 1: the first row is filled: turnover 1, cost 10 bp
    # day 2: r = (-10%, +10%) on (0.5, 0.5): 0, weights become (0.45, 0.55)
    # day 3: r = (0, -20%): 0.55 x -0.2 = -0.11, weights (0.45, 0.44) / 0.89
    # day 4: r = (+20%, 0): 0.09 / 0.89; then the second row trades
    day4 = 0.45 / 0.89 * 0.2
    wa, wb = 0.54 / 0.98, 0.44 / 0.98  # drifted weights at the close of day 4
    turn = (1.0 - wa) + wb
    cost = turn * 10 / 1e4
    close(d["turnover"], [0, 1.0, 0, 0, turn])
    close(d["cost"], [0, 0.001, 0, 0, cost])
    close(d["net"], [0, -0.001, 0, -0.11, (1 + day4) * (1 - cost) - 1])
    close(d["net_2x"], [0, -0.002, 0, -0.11, (1 + day4) * (1 - 2 * cost) - 1])
    close(d["gross"], [0, 0, 0, -0.11, day4])
    close(d["exposure"], [0, 0, 1.0, 1.0, 1.0])
    close(d["n_pos"], [0, 0, 2, 2, 2])
    close(res.held.iloc[3], [0.45, 0.55])
    close(res.held.iloc[4], [0.45 / 0.89, 0.44 / 0.89])
    assert list(d.columns) == list(engine.COLUMNS)
    assert res.info is None and res.dataset == "synthetic" and res.ppy == 252


def test_cash_and_financing_by_hand():
    p = prices(SYNA=[100, 110, 121, 108.9])
    rows = {0: {"SYNA": 0.4}, 1: {"SYNA": 2.0}}
    costs = Costs(0.0, financing_spread=0.0252)  # 1e-4 a day
    d = run(p, rows, costs, rf=0.001, cash="tbill", lag=0).daily
    # day 0: all cash. day 1: 40% in SYNA, 60% earns rf. day 2: 2.0 long, 1.0 borrowed at rf + 1e-4
    close(d["cash_income"], [0.001, 0.6 * 0.001, 0, 0])
    lev = 2.0 * 1.1 / (1 + 0.2 - 0.0011)  # drifted weight after day 2 (target 2.0 set at day 1)
    close(d["financing"], [0, 0, 1.0 * (0.001 + 1e-4), (lev - 1) * (0.001 + 1e-4)])
    close(d["net"].iloc[:3], [0.001, 0.4 * 0.1 + 0.0006, 2.0 * 0.1 - 0.0011])
    close(d["net"].iloc[3], lev * -0.1 - (lev - 1) * 0.0011)
    close(d["excess"], d["net"] - 0.001)
    close(d["turnover"].iloc[1], 2.0 - 0.4 * 1.1 / 1.0406)
    zero = run(p, rows, costs, rf=0.001, cash="zero", lag=0).daily
    close(zero["cash_income"], [0, 0, 0, 0])
    close(zero["excess"].iloc[0], -0.001)  # idle cash is charged the whole T-bill return


def test_borrow_on_shorts_and_no_interest_on_short_proceeds():
    p = prices(SYNA=[100, 100, 90], SYNB=[10, 10, 10])
    costs = Costs(0.0, borrow_bps={"SYNA": 252.0}, financing_spread=0.0)  # 1e-4 a day
    res = run(p, {0: {"SYNA": -0.5, "SYNB": 0.5}}, costs, lag=0)
    d = res.daily
    close(d["borrow"], [0, 0.5e-4, 0.5e-4 / (1 - 0.5e-4)], tol=1e-9)
    close(d["net"].iloc[1], -0.5e-4)
    wa = res.held["SYNA"].iloc[2]
    close(d["net"].iloc[2], wa * -0.1 - abs(wa) * 1e-4)
    close(d["short"].iloc[2], -wa)
    close(d["long"].iloc[2], res.held["SYNB"].iloc[2])
    close(res.contributions["SYNA"], d["gross"].sum() - d["borrow"].sum())
    only_short = run(p, {0: {"SYNA": -1.0, "SYNB": 0.0}}, Costs(0.0, borrow_bps=0.0),
                     rf=0.001, cash="tbill", lag=0).daily
    close(only_short["cash_income"].iloc[1], 0.001)  # on the capital once, not on the proceeds


def test_lag_says_which_day_earns():
    p = prices(SYNA=[100, 101, 103, 106, 110, 115])
    r = p["SYNA"].pct_change().fillna(0)
    for lag in (0, 1, 2):
        d = run(p, {1: {"SYNA": 1.0}, 2: {"SYNA": 0.0}}, lag=lag).daily
        expected = np.zeros(6)
        expected[2 + lag] = r.iloc[2 + lag]  # decided at 1: earns day 1 + lag + 1 only
        close(d["net"], expected)


def test_missing_row_drifts_and_nan_row_is_no_trade():
    p = prices(SYNA=[100, 100, 120, 144], SYNB=[1, 1, 1, 1])
    weights = orders(p, {0: {"SYNA": 0.5, "SYNB": 0.5}, 2: {"SYNA": 0.0, "SYNB": 0.0}})
    weights.iloc[1] = NAN
    res = run(p, weights, Costs(10.0), lag=0)
    close(res.daily["turnover"], [1.0, 0, 0, 0])
    close(res.held["SYNA"], [0, 0.5, 0.5, 0.6 / 1.1])


def test_warm_up_is_simulated_but_not_reported():
    p = prices(SYNA=[100, 110, 121, 133.1])
    full = run(p, {0: {"SYNA": 0.5}}, Costs(10.0), lag=0)
    part = run_weights(panel_of(p, eval_start=p.index[2]), orders(p, {0: {"SYNA": 0.5}}),
                       Costs(10.0), cash="zero", lag=0, info=None)
    pd.testing.assert_frame_equal(part.daily, full.daily.iloc[2:])
    pd.testing.assert_frame_equal(part.held, full.held.iloc[2:])
    close(part.daily["turnover"], [0, 0])
    w1 = 0.55 / 1.05
    w2 = w1 * 1.1 / (1 + w1 * 0.1)
    close(part.contributions["SYNA"], w1 * 0.1 + w2 * 0.1)  # the two reported days


def test_eval_end_before_the_end_of_the_data():
    p = prices(SYNA=[100, 110, 121, 133.1, NAN], SYNB=[10] * 5)
    panel = Panel(prices=p, rf=pd.Series(0.0, index=p.index), dataset="synthetic",
                  kind="synthetic", candidate=None, eval_start=p.index[0], eval_end=p.index[2])
    res = run_weights(panel, orders(p, {0: {"SYNA": 0.5}, 2: {"SYNA": 1.0}}), FREE, cash="zero",
                      info=None)
    assert list(res.daily.index) == list(p.index[:3])
    close(res.daily["net"], [0, 0, 0.05])
    assert res.diagnostics["n_unfilled"] == 1  # would fill on day 3, after eval_end


def test_decision_after_the_last_day_is_listed_not_filled():
    p = prices(SYNA=[100, 110, 121])
    res = run(p, {1: {"SYNA": 1.0}, 2: {"SYNA": 0.5}}, lag=1)
    assert res.diagnostics["n_unfilled"] == 1
    assert res.diagnostics["unfilled"][0]["decision_date"] == "2020-01-03"
    close(res.daily["net"], [0, 0, 0])
    close(res.daily["turnover"], [0, 0, 1.0])


# ------------------------------------------------------------------------------ missing prices
def test_missing_price_while_held():
    p = prices(SYNA=[100, 110, NAN, 121, 121], SYNB=[10] * 5)
    rows = {0: {"SYNA": 0.5, "SYNB": 0.5}}
    with pytest.raises(MissingPrice, match="SYNA.*2020-01-03.*held"):
        run(p, rows)
    res = run(p, rows, missing="hold")
    close(res.daily["net"], [0, 0, 0, 0.5 * (121 / 110 - 1), 0])  # the full move comes back
    close(res.held["SYNA"].iloc[2:4], [0.5, 0.5])
    assert res.diagnostics["missing_prices"] == [
        {"date": "2020-01-03", "instrument": "SYNA", "weight": 0.5}]
    assert res.diagnostics["n_missing_prices"] == 1


def test_order_on_a_day_without_price_is_skipped_not_queued():
    p = prices(SYNA=[100, 100, NAN, 110, 110], SYNB=[10] * 5)
    rows = {0: {"SYNA": 0.5, "SYNB": 0.5}, 1: {"SYNA": 0.0, "SYNB": 1.0}}
    res = run(p, rows, Costs(10.0, financing_spread=0.0), missing="hold")
    # day 2: SYNB is bought from 0.5 to 1.0 (cost 5 bp of NAV), SYNA cannot be sold
    close(res.daily["turnover"], [0, 1.0, 0.5, 0, 0])
    close(res.daily["cost"].iloc[2], 0.0005)
    # the untraded SYNA keeps its value: 0.5 of the NAV before the cost
    close(res.held.iloc[3], [0.5 / 0.9995, 1.0])
    close(res.daily["net"].iloc[3], 0.5 / 0.9995 * 0.1)
    skipped = res.diagnostics["skipped_orders"]
    assert [(s["date"], s["decision_date"], s["instrument"], s["target"]) for s in skipped] == [
        ("2020-01-03", "2020-01-02", "SYNA", 0.0)]


def test_missing_price_at_a_fill():
    p = prices(SYNA=[100, 100, NAN, 100], SYNB=[10] * 4)
    with pytest.raises(MissingPrice, match="SYNA.*2020-01-03.*fill day.*2020-01-02"):
        run(p, {1: {"SYNA": 0.5}})
    res = run(p, {1: {"SYNA": 0.5, "SYNB": 0.5}}, missing="hold")
    close(res.held.iloc[3], [0.0, 0.5])
    assert res.diagnostics["n_skipped_orders"] == 1
    zero = run(p, {1: {"SYNA": 0.0, "SYNB": 0.5}})  # nothing to do in SYNA: no error
    assert zero.diagnostics["n_skipped_orders"] == 0
    close(zero.held.iloc[3], [0.0, 0.5])


def test_instrument_not_yet_listed():
    p = prices(SYNA=[NAN, NAN, 100, 110], SYNB=[10] * 4)
    with pytest.raises(MissingPrice, match="SYNA"):
        run(p, {0: {"SYNA": 0.5}})
    res = run(p, {0: {"SYNA": 0.5}}, missing="hold")
    assert res.diagnostics["n_skipped_orders"] == 1
    close(res.daily["net"], [0, 0, 0, 0])
    listed = run(p, {0: {"SYNA": 0.0, "SYNB": 1.0}, 1: {"SYNA": 1.0, "SYNB": 0.0}})
    close(listed.daily["net"], [0, 0, 0, 0.1])  # filled on its first day, earns from the next


@pytest.mark.parametrize("entry", [{"SYNA": -0.4}, {"*": -0.4}])
def test_delisting_of_a_held_instrument(entry, monkeypatch):
    monkeypatch.setattr("bench.engine.END_GAP_DAYS", 0)
    p = prices(SYNA=[100, 100, 100, NAN, NAN], SYNB=[10] * 5)
    res = run(p, {0: {"SYNA": 0.5, "SYNB": 0.5}}, Costs(10.0), delisting=entry)
    d = res.daily
    close(d["net"], [0, -0.001, 0, -0.2, 0])
    close(d["cost"].iloc[3], 0.0)  # the proceeds go to cash without cost
    close(res.held.iloc[3], [0.5, 0.5])
    close(res.held.iloc[4], [0.0, 0.5 / 0.8])
    assert res.diagnostics["delistings"] == [
        {"date": "2020-01-06", "instrument": "SYNA", "weight": 0.5, "return": -0.4}]


def test_delisting_needs_an_entry_and_covers_shorts_and_the_last_day(monkeypatch):
    monkeypatch.setattr("bench.engine.END_GAP_DAYS", 0)
    p = prices(SYNA=[100, 100, 100, NAN], SYNB=[10] * 4)
    for mode in ("error", "hold"):
        with pytest.raises(MissingPrice, match="no delisting return"):
            run(p, {0: {"SYNA": 0.5}}, missing=mode)
    short = run(p, {0: {"SYNA": -0.5}}, delisting={"SYNA": -1.0})
    close(short.daily["net"], [0, 0, 0, 0.5])  # day 3 is the last day
    # not held when it goes: no entry needed
    assert run(p, {0: {"SYNB": 1.0}}).diagnostics["n_delistings"] == 0


def test_gap_then_delisting_and_orders_afterwards():
    p = prices(SYNA=[100, 100, NAN, 110, NAN, NAN], SYNB=[10] * 6)
    rows = {0: {"SYNA": 0.5}, 3: {"SYNA": 0.5}}
    res = run(p, rows, missing="hold", delisting={"SYNA": -0.2})
    close(res.daily["net"], [0, 0, 0, 0.05, 0.55 / 1.05 * -0.2, 0])
    assert res.diagnostics["n_missing_prices"] == 1
    assert res.diagnostics["n_delistings"] == 1
    assert res.diagnostics["n_skipped_orders"] == 1  # the order of day 3 meets no price on day 4
    close(res.held["SYNA"].iloc[5], 0.0)
    with pytest.raises(MissingPrice, match="2020-01-03"):
        run(p, rows, delisting={"SYNA": -0.2})


def test_ruin_names_the_day():
    p = prices(SYNA=[100, 100, 200, 200])
    with pytest.raises(Ruin, match="2020-01-03"):
        run(p, {0: {"SYNA": -1.0}})
    with pytest.raises(Ruin, match="trading costs"):
        run(p, {0: {"SYNA": 1.0}}, Costs(20_000.0))
    with pytest.raises(Ruin, match="double-cost"):
        run(p, {0: {"SYNA": 1.0}}, Costs(6_000.0))


# ------------------------------------------------------------------------------------- inputs
def test_bad_input_is_refused():
    p = prices(SYNA=[100, 101, 102], SYNB=[10, 11, 12])
    good = orders(p, {0: {"SYNA": 0.5, "SYNB": 0.5}})
    saturday = good.set_axis([pd.Timestamp("2020-01-04")])
    partial = good.copy()
    partial["SYNB"] = NAN
    cases = [
        (saturday, "calendar"),
        (good.rename(columns={"SYNB": "SYNX"}), "unknown"),
        (good * np.inf, "infinite"),
        (partial, "NaN"),
        (pd.concat([good, good]), "unique"),
        (good.reset_index(drop=True), "DatetimeIndex"),
    ]
    for weights, message in cases:
        with pytest.raises(ValueError, match=message):
            run(p, weights)
    with pytest.raises(ValueError, match="no entry for"):
        run(p, good, Costs({"SYNA": 1.0}))
    with pytest.raises(ValueError, match="borrow_bps"):
        run(p, orders(p, {0: {"SYNB": -1.0}}), Costs(1.0, borrow_bps={"SYNA": 1.0}))
    run(p, orders(p, {0: {"SYNA": 1.0}}), Costs({"SYNA": 1.0}))  # SYNB is never traded
    for bad in ({"cash": "none"}, {"lag": -1}, {"missing": "skip"},
                {"delisting": {"SYNX": -1.0}}, {"delisting": {"*": -2.0}}):
        with pytest.raises(ValueError):
            run_weights(panel_of(p), good, FREE, **{"cash": "zero", "info": None, **bad})
    with pytest.raises(ValueError):
        run(p, good, Costs(-1.0))
    with pytest.raises(TypeError):
        run_weights(panel_of(p), good, FREE, info=None)  # cash has no default


def test_probe_panel_never_yields_performance():
    p = prices(SYNA=[100, 101, 102])
    probe = panel_of(p).with_prices(p * 2)
    with pytest.raises(ValueError, match="probe"):
        run_weights(probe, orders(p, {0: {"SYNA": 1.0}}), FREE, cash="zero", info=None)
    with pytest.raises(ValueError, match="probe"):
        run_grid(probe, lambda panel: orders(p, {}), {}, FREE, cash="zero", info=None)


# ----------------------------------------------------------------------------------- registry
def real_panel(p, kind="dev", eval_start=None):
    """A panel as bench.guard would build it, on made-up prices."""
    return Panel(prices=p, rf=pd.Series(0.0, index=p.index), dataset="toy", kind=kind,
                 candidate="cand", eval_start=eval_start or p.index[0], eval_end=p.index[-1],
                 token=panel_mod._TOKEN)


def info(purpose="dev", **kwargs):
    base = {"team": "t", "candidate": "cand", "hypothesis_id": "h1", "purpose": purpose,
            "params": {"family": "toy"}}
    return RunInfo(**{**base, **kwargs})


@pytest.fixture
def rows_written(monkeypatch):
    rows = []
    monkeypatch.setattr(engine, "record_run",
                        lambda i, dataset, period, sharpe, note="": rows.append(
                            (i.params, i.purpose, dataset, period, sharpe, note)))
    return rows


def signal(panel, w):
    return pd.DataFrame(w, index=panel.prices.index, columns=panel.prices.columns)


def test_one_registry_row_per_run_and_per_cell(rows_written):
    p = prices(SYNA=[100, 101, 103, 102, 104])
    panel = real_panel(p, eval_start=p.index[1])
    res = run_weights(panel, signal(panel, 1.0), Costs(1.0), cash="zero", info=info())
    (params, purpose, dataset, period, sharpe, note), = rows_written
    assert (params, purpose, dataset, period) == (
        {"family": "toy"}, "dev", "toy", "2020-01-02:2020-01-07")
    x = res.daily["excess"]
    assert sharpe == pytest.approx(x.mean() / x.std() * np.sqrt(252))
    rows_written.clear()
    run_grid(panel, signal, {"w": [0.5, 1.0]}, Costs(1.0), cash="zero", info=info())
    assert [r[0] for r in rows_written] == [{"family": "toy", "w": 0.5},
                                            {"family": "toy", "w": 1.0}]


def test_registry_rules(rows_written):
    p = prices(SYNA=[100, 101, 103])
    w = signal(synthetic_panel(p), 1.0)
    for kind, good, bad in (("dev", ("dev", "robustness"), "locked"),
                            ("locked", ("locked",), "dev"),
                            ("replication", ("replication",), "locked")):
        for purpose in good:
            run_weights(real_panel(p, kind), w, FREE, cash="zero", info=info(purpose))
        with pytest.raises(ValueError, match="purpose"):
            run_weights(real_panel(p, kind), w, FREE, cash="zero", info=info(bad))
    assert len(rows_written) == 4
    with pytest.raises(ValueError, match="register=False"):
        run_weights(real_panel(p), w, FREE, cash="zero", info=info(), register=False)
    with pytest.raises(ValueError, match="needs info"):
        run_weights(real_panel(p), w, FREE, cash="zero", info=None)
    with pytest.raises(ValueError, match="candidate"):
        run_weights(real_panel(p), w, FREE, cash="zero", info=info(candidate="other"))
    assert len(rows_written) == 4
    run_weights(synthetic_panel(p), w, FREE, cash="zero", info=info())
    run_grid(synthetic_panel(p), signal, {"w": [1.0]}, FREE, cash="zero", info=info())
    assert len(rows_written) == 4  # synthetic runs are not registered


def test_no_row_no_result_and_ruin_is_recorded(monkeypatch, rows_written):
    p = prices(SYNA=[100, 100, 200, 200])
    panel = real_panel(p)
    with pytest.raises(Ruin):
        run_grid(panel, signal, {"w": [0.5, -1.0]}, FREE, cash="zero", info=info(), lag=0)
    (params, _, _, _, sharpe, note), = rows_written
    assert params["w"] == -1.0 and sharpe is None and "ruin" in note

    def broken(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(engine, "record_run", broken)
    with pytest.raises(OSError):
        run_weights(panel, signal(panel, 0.5), FREE, cash="zero", info=info())


def test_rows_reach_the_real_registry(nl_root):
    from bench import registry

    p = prices(SYNA=[100, 101, 103])
    panel = real_panel(p)
    run_grid(panel, signal, {"w": [np.float64(0.5), 1.0]}, FREE, cash="zero", info=info())
    table = registry.read()
    assert list(table["params"]) == ['{"family": "toy", "w": 0.5}',
                                     '{"family": "toy", "w": 1.0}']
    assert registry.registry_path().is_relative_to(nl_root)


# ------------------------------------------------------------- agreement with the old engine
def random_prices(rng, n_days, n_inst, vol=0.02):
    moves = rng.normal(0.0003, vol, (n_days, n_inst))
    return pd.DataFrame(100 * np.exp(np.cumsum(moves, axis=0)), index=days(n_days),
                        columns=[f"SYN{i:02d}" for i in range(n_inst)])


@pytest.mark.parametrize("lag", [0, 1])
def test_old_engine_single_instrument_long_flat(lag):
    rng = np.random.default_rng(1)
    p = random_prices(rng, 300, 1)
    weights = pd.DataFrame((rng.random((300, 1)) > 0.5).astype(float), p.index, p.columns)
    old = run_backtest(p, weights, cost_bps=7.0, lag=lag)
    new = run(p, weights, Costs(7.0), lag=lag).daily.loc[old.returns.index]
    close(new["gross"], old.gross_returns)
    close(new["turnover"], old.turnover)  # 0 or 1 in one instrument does not drift
    # old: gross - cost; new: (1 + gross)(1 - cost) - 1
    close(new["net"], old.returns - old.gross_returns * old.costs)


@pytest.mark.parametrize(("n_inst", "choices"), [(1, [-1.0, 0.0, 1.0]),
                                                 (4, [-0.5, -0.2, 0.0, 0.3, 0.6])])
def test_old_engine_daily_rebalanced(n_inst, choices):
    rng = np.random.default_rng(2)
    p = random_prices(rng, 300, n_inst)
    weights = pd.DataFrame(rng.choice(choices, (300, n_inst)), p.index, p.columns)
    old = run_backtest(p, weights, cost_bps=10.0, lag=0)
    new = run(p, weights, Costs(10.0, borrow_bps=0.0, financing_spread=0.0), lag=0)
    new = new.daily.loc[old.returns.index]
    close(new["gross"], old.gross_returns)
    held = old.weights                                  # the targets of the day before
    r = p.pct_change().fillna(0).loc[held.index]
    target = weights.loc[held.index]
    gross = old.gross_returns
    # the old engine pays |target - previous target|; this one pays the trade from the drifted
    # weights, held (1 + r) / (1 + gross), and takes it from the NAV after the day's return:
    #   net = gross - c sum |target (1 + gross) - held (1 + r)|
    traded = (target.mul(1 + gross, axis=0) - held * (1 + r)).abs().sum(axis=1)
    close(new["net"], gross - 0.001 * traded)
    close(old.returns, gross - 0.001 * (target - held).abs().sum(axis=1))
    assert np.abs(new["net"] - old.returns).max() > 1e-6  # the drift trade is real
    free = run(p, weights, FREE, lag=0).daily.loc[old.returns.index]
    close(free["net"], old.gross_returns)


# -------------------------------------------------------------------------- timing, no leakage
def test_perfect_foresight_earns_only_where_the_lag_allows():
    rng = np.random.default_rng(3)
    p = random_prices(rng, 200, 1)
    r = p.pct_change().fillna(0).iloc[:, 0]
    next_day = np.sign(p.pct_change().shift(-1)).fillna(0)   # row t knows r[t+1]
    second = np.sign(p.pct_change().shift(-2)).fillna(0)     # row t knows r[t+2]
    lag0 = run(p, next_day, lag=0).daily["net"]
    close(lag0.iloc[1:], r.abs().iloc[1:])
    lag1 = run(p, next_day, lag=1).daily["net"]
    # filled a day late: the sign of r[t-1] is applied to r[t]
    close(lag1.iloc[2:], np.sign(r.shift(1)).iloc[2:] * r.iloc[2:])
    assert abs(lag1.mean()) < 0.2 * lag0.mean()
    late = run(p, second, lag=1).daily["net"]
    close(late.iloc[2:], r.abs().iloc[2:])
    close(late.iloc[:2], [0, 0])


def test_future_prices_do_not_change_past_rows():
    rng = np.random.default_rng(4)
    p = random_prices(rng, 120, 4)
    p.iloc[30:33, 1] = NAN
    p.iloc[100:, 2] = NAN
    weights = pd.DataFrame(rng.uniform(-0.5, 0.5, (120, 4)), p.index, p.columns)
    weights.iloc[99:, 2] = 0.0
    kwargs = {"cash": "tbill", "rf": 1e-4, "missing": "hold", "delisting": {"*": -0.3}}
    base = run(p, weights, Costs(5.0), **kwargs)
    for t in (0, 31, 60, 101):
        other = p.copy()
        other.iloc[t + 1:] *= rng.uniform(0.9, 1.1, other.iloc[t + 1:].shape)
        changed = run(other, weights, Costs(5.0), **kwargs)
        pd.testing.assert_frame_equal(changed.daily.iloc[: t + 1], base.daily.iloc[: t + 1],
                                      check_exact=True)
        pd.testing.assert_frame_equal(changed.held.iloc[: t + 1], base.held.iloc[: t + 1],
                                      check_exact=True)
        assert not changed.daily["net"].equals(base.daily["net"])


# -------------------------------------------------------- independent reference in dollars
def reference(prices_by_name, rf, decisions, bps, borrow_bps, spread, tbill, lag, delist):
    """The same account with plain dictionaries and amounts of money. Missing price: carried."""
    names = list(prices_by_name)
    n_days = len(rf)
    last_seen = {n: max(i for i in range(n_days) if prices_by_name[n][i] is not None)
                 for n in names}
    cash, value, last_price = 1.0, dict.fromkeys(names, 0.0), dict.fromkeys(names)
    out = []
    for i in range(n_days):
        nav0 = cash + sum(value.values())
        longs = sum(v for v in value.values() if v > 0)
        shorts = -sum(v for v in value.values() if v < 0)
        income = max(0.0, nav0 - longs) * rf[i] if tbill else 0.0
        financing = max(0.0, longs - nav0) * (rf[i] + spread / 252)
        borrow = sum(-value[n] * borrow_bps[n] / 1e4 / 252 for n in names if value[n] < 0)
        pnl = 0.0
        for n in names:
            price = prices_by_name[n][i]
            if i == last_seen[n] + 1 and value[n] != 0:
                pnl += value[n] * delist[n]
                cash += value[n] * (1 + delist[n])
                value[n] = 0.0
            elif price is not None and last_price[n] is not None:
                change = value[n] * (price / last_price[n] - 1)
                pnl += change
                value[n] += change
            if price is not None:
                last_price[n] = price
        cash += income - financing - borrow
        nav1 = cash + sum(value.values())
        cost = traded = 0.0
        decision = decisions.get(i - lag)
        if decision is not None:
            tradable = [n for n in names if prices_by_name[n][i] is not None]
            trade = {n: decision[n] * nav1 - value[n] for n in tradable}
            cost = sum(abs(t) * bps[n] / 1e4 for n, t in trade.items())
            traded = sum(abs(t) for t in trade.values())
            after = nav1 - cost
            for n in tradable:
                value[n] = decision[n] * after
            cash = after - sum(value.values())
        out.append({"net": (nav1 - cost) / nav0 - 1, "gross": (pnl + income) / nav0,
                    "cost": cost / nav1, "turnover": traded / nav1, "borrow": borrow / nav0,
                    "financing": financing / nav0, "exposure": (longs + shorts) / nav0})
    return pd.DataFrame(out)


@pytest.mark.parametrize(("seed", "lag", "cash"), [(5, 0, "tbill"), (6, 1, "zero"),
                                                   (7, 2, "tbill"), (8, 1, "tbill")])
def test_against_the_reference(seed, lag, cash):
    rng = np.random.default_rng(seed)
    p = random_prices(rng, 150, 5)
    p = p.mask(rng.random(p.shape) < 0.04)
    p.iloc[:20, 0] = NAN       # listed late
    p.iloc[90:, 1] = NAN       # delisted
    p.iloc[86:90, 1] = 50.0    # priced up to day 89, gone from day 90
    p.iloc[149] = [101.0, NAN, 99.0, 100.0, 102.0]
    delist = {n: float(rng.uniform(-0.8, 0.2)) for n in p.columns}
    bps = {n: float(rng.uniform(0, 30)) for n in p.columns}
    borrow = {n: float(rng.uniform(0, 500)) for n in p.columns}
    rows = {}
    for i in np.flatnonzero(rng.random(150) < 0.25):
        w = rng.uniform(-0.7, 0.9, 5) * (rng.random(5) < 0.8)
        rows[int(i)] = dict(zip(p.columns, w.tolist(), strict=True))
    for i in (86, 88, 89):
        rows.pop(i, None)
    rows[87] = dict(zip(p.columns, [0.2, 0.3, -0.4, 0.5, -0.1], strict=True))  # holds SYN01
    res = run(p, rows, Costs(bps, borrow_bps=borrow, financing_spread=0.02), rf=2e-4, cash=cash,
              lag=lag, missing="hold", delisting=delist)
    lists = {n: [None if np.isnan(x) else float(x) for x in p[n]] for n in p.columns}
    ref = reference(lists, [2e-4] * 150, rows, bps, borrow, 0.02, cash == "tbill", lag, delist)
    for column in ref.columns:
        close(res.daily[column], ref[column], tol=1e-10)
    assert res.daily["exposure"].max() > 1 and res.daily["short"].max() > 0
    assert res.diagnostics["n_delistings"] == 1 and res.diagnostics["n_skipped_orders"] > 0


# ------------------------------------------------------------------- identities, grid, output
def test_identities():
    rng = np.random.default_rng(9)
    p = random_prices(rng, 100, 3)
    weights = pd.DataFrame(rng.uniform(-1, 1, (100, 3)), p.index, p.columns)
    res = run(p, weights, Costs(12.0), rf=1e-4, cash="tbill")
    d = res.daily
    weighted = (res.held * p.pct_change().fillna(0)).sum(axis=1)
    close(d["gross"], weighted + d["cash_income"])
    close(d["pre"], d["gross"] - d["financing"] - d["borrow"])
    close(d["net"], (1 + d["pre"]) * (1 - d["cost"]) - 1)
    close(d["net"], weighted + d["cash_income"] - d["financing"] - d["borrow"]
          - d["cost"] * (1 + d["pre"]))
    close(res.contributions.sum() + d["cash_income"].sum() - d["financing"].sum(), d["net"].sum())
    close(d["net_2x"], (1 + d["pre"]) * (1 - 2 * d["cost"]) - 1)
    close(d["excess_2x"], d["net_2x"] - d["rf"])


def test_at_cost_and_to_frame():
    rng = np.random.default_rng(10)
    p = random_prices(rng, 60, 2)
    weights = pd.DataFrame(rng.uniform(0, 0.5, (60, 2)), p.index, p.columns)
    res = run(p, weights, Costs(20.0))
    pd.testing.assert_series_equal(res.at_cost(1), res.daily["net"], check_names=False)
    close(res.at_cost(0), res.daily["pre"])
    close(res.at_cost(2), res.daily["net_2x"])
    close(res.at_cost(3.5), (1 + res.daily["pre"]) * (1 - 3.5 * res.daily["cost"]) - 1)
    # same trades: a run at 3.5 times the cost gives the same path
    close(res.at_cost(3.5), run(p, weights, Costs(70.0)).daily["net"])
    with pytest.raises(ValueError):
        res.at_cost(-1)
    with pytest.raises(Ruin):
        res.at_cost(10_000)
    frame = res.to_frame()
    assert list(frame.columns) == ["ret", "exposure", "ret_2x", "ret_gross", "n_pos"]
    assert frame.index.name == "date"
    close(frame["ret"], res.daily["net"])
    close(frame["ret_gross"], res.daily["gross"])


def test_grid_cells_equal_single_runs_and_average_is_their_mean():
    rng = np.random.default_rng(11)
    p = random_prices(rng, 80, 3)
    panel = panel_of(p, rf=1e-4, eval_start=p.index[10])

    def pick(panel, n, size):
        ret = panel.prices.pct_change(n)
        return (ret > 0).astype(float).mul(size).where(ret.notna().all(axis=1), axis=0)

    grid = {"n": [2, 5], "size": [0.2, 0.5]}
    out = run_grid(panel, pick, grid, Costs(8.0), cash="tbill", info=info())
    assert out.cells == [{"n": 2, "size": 0.2}, {"n": 2, "size": 0.5}, {"n": 5, "size": 0.2},
                         {"n": 5, "size": 0.5}]
    assert list(out.net.columns) == [engine.combo_key(c) for c in out.cells]
    for cell, result in zip(out.cells, out.results, strict=True):
        single = run_weights(panel, pick(panel, **cell), Costs(8.0), cash="tbill", info=None)
        pd.testing.assert_frame_equal(result.daily, single.daily)
        assert result.info.params == {"family": "toy", **cell}
    close(out.average.daily["net"], out.net.mean(axis=1))
    close(out.average.daily["excess_2x"], out.excess_2x.mean(axis=1))
    close(out.average.at_cost(3), sum(r.at_cost(3) for r in out.results) / 4)
    close(out.average.contributions, sum(r.contributions for r in out.results) / 4)
    assert out.average.info.params["grid"] == grid
    assert out.average.diagnostics["settings"]["cells"] == 4


def test_speed_of_a_large_grid():
    rng = np.random.default_rng(12)
    p = random_prices(rng, 5040, 100, vol=0.01)
    panel = panel_of(p)
    raw = rng.random((5040, 100))

    def every_day(panel, k):
        w = (raw < 0.01 * k).astype(float) / 100
        return pd.DataFrame(w, panel.prices.index, panel.prices.columns)

    start = time.perf_counter()
    out = run_grid(panel, every_day, {"k": list(range(1, 13))}, Costs(5.0), cash="tbill",
                   info=None)
    seconds = time.perf_counter() - start
    print(f"\n12 cells x 100 instruments x 5040 days, daily rebalancing: {seconds:.2f} s")
    assert seconds < 60
    assert out.net.shape == (5040, 12)
