"""Tests of the event-driven engine. All data are made up."""

import json

import numpy as np
import pandas as pd
import pytest
from bench import events as events_mod
from bench import panel as panel_mod
from bench.engine import Costs, MissingPrice, Ruin, RunInfo, run_weights
from bench.events import run_events
from bench.panel import Panel, synthetic_panel
from bench.validate import from_result

NAN = np.nan
FREE = Costs(0.0, borrow_bps=0.0, financing_spread=0.0)
CAL = pd.bdate_range("2020-01-01", periods=60)


def frame(cols):
    return pd.DataFrame(cols, index=CAL[: len(next(iter(cols.values())))], dtype=float)


def market(close_, open_=None, rf=0.0, **panel_args):
    """(panel, ohlc) from closes {symbol: values}; high/low just enclose open and close."""
    c = frame(close_)
    o = c.copy() if open_ is None else frame(open_).reindex(columns=c.columns).fillna(c)
    ohlc = {"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}
    return synthetic_panel(c, rf=pd.Series(rf, c.index), **panel_args), ohlc


def order(oid, symbol="SYNA", *, side="long", weight=0.5, priority=1, signal=0, entry=1,
          at="close", exit=None, exit_at="close", **more):
    """One order row; days are positions in the calendar."""
    row = {"id": oid, "symbol": symbol, "side": side, "weight": weight, "priority": priority,
           "signal_date": CAL[signal], "entry_date": CAL[entry], "entry_at": at,
           "exit_at": exit_at, **more}
    if exit is not None:
        row["exit_date"] = CAL[exit]
    return row


def run(mk, rows, costs=FREE, *, cash="zero", **kwargs):
    panel, ohlc = mk
    return run_events(panel, pd.DataFrame(rows), costs, cash=cash, info=None, ohlc=ohlc, **kwargs)


def close(actual, expected, tol=1e-12):
    np.testing.assert_allclose(np.asarray(actual, float), np.asarray(expected, float),
                               rtol=0, atol=tol)


def reasons(res):
    return {r["id"]: r["reason"] for r in res.diagnostics["rejected_orders"]}


def test_entry_at_the_open_exit_at_the_close_of_the_same_day():
    mk = market({"SYNA": [100, 110, 100]}, open_={"SYNA": [100, 100, 100]})
    res = run(mk, [order(1, at="open", exit=1, setup="gap")], Costs(10.0))
    d = res.daily
    # 0.005 shares bought at 100 (cost 0.0005), sold at 110 (cost 0.00055): price result 0.05
    close(d["gross"], [0, 0.05, 0])
    close(d["cost"], [0, 0.001, 0])
    close(d["net"], [0, 0.04895, 0])
    close(d["net_2x"], [0, 1.05 * (1 - 0.002) - 1, 0])
    close(d["turnover"], [0, 1.0, 0])
    close(d["exposure"], [0, 0, 0])
    trade = res.trades.iloc[0]
    assert list(res.trades.columns) == ["id", "symbol", "side", "entry_date", "exit_date",
                                        "days", "ret", "r_multiple", "exit_reason", "setup"]
    assert (trade["entry_date"], trade["exit_date"], trade["days"]) == (
        "2020-01-02", "2020-01-02", 0)
    assert (trade["exit_reason"], trade["setup"]) == ("exit", "gap")
    assert trade["ret"] == pytest.approx((0.05 - 0.00105) / 0.5)
    assert res.rejected.empty
    settings = res.diagnostics["settings"]
    assert settings["lag"] == 1 and settings["kind"] == "synthetic"
    json.dumps(settings)  # goes into meta.json
    assert from_result(res).lag == 1


def test_short_with_hold_days_and_borrow():
    mk = market({"SYNA": [100, 100, 90, 99, 99]})
    res = run(mk, [order(1, side="short", weight=0.4, hold_days=2, exit_reason="time")],
              Costs(0.0, borrow_bps=252.0, financing_spread=0.0))  # 1e-4 a day
    d = res.daily
    nav = 1 + 0.04 - 4e-5
    close(d["borrow"], [0, 0, 4e-5, 3.6e-5 / nav, 0])
    close(d["net"], [0, 0, 0.04 - 4e-5, (-0.036 - 3.6e-5) / nav, 0])
    close(d["short"], [0, 0, 0.4, 0.36 / nav, 0])
    close(d["n_pos"], [0, 0, 1, 1, 0])
    trade = res.trades.iloc[0]
    assert (trade["side"], trade["days"], trade["exit_reason"]) == ("short", 2, "time")
    assert trade["exit_date"] == "2020-01-06"
    assert trade["ret"] == pytest.approx((0.004 - 7.6e-5) / 0.4)


def test_leverage_pays_financing_and_cash_earns_rf():
    mk = market({"SYNA": [100, 100, 110], "SYNB": [100, 100, 100]}, rf=0.001)
    res = run(mk, [order(1, weight=1.0), order(2, "SYNB", weight=1.0)],
              Costs(0.0, financing_spread=0.0252), cash="tbill", max_gross=2.0)
    d = res.daily
    fin = (2 * 1.001 - 1.001**2) * (0.001 + 1e-4)  # bought on a NAV of 1.001
    close(d["cash_income"], [0.001, 0.001, 0])
    close(d["financing"], [0, 0, fin / 1.001**2])
    close(d["net"], [0.001, 0.001, (0.1001 - fin) / 1.001**2])
    assert list(res.trades["exit_reason"]) == ["open", "open"]
    close(res.held.iloc[2], [1.001 / 1.001**2] * 2)


def test_priority_decides_who_is_rejected():
    mk = market({s: [10, 10, 10] for s in ("SYNA", "SYNB", "SYNC")})
    rows = [order(1, "SYNA", priority=2), order(2, "SYNB", priority=1),
            order(3, "SYNC", priority=3)]
    assert reasons(run(mk, rows)) == {3: "max_gross"}
    assert reasons(run(mk, rows, max_positions=1)) == {1: "max_positions", 3: "max_positions"}
    assert list(run(mk, rows, max_positions=1).trades["id"]) == [2]


def test_capital_is_freed_in_the_order_of_the_day():
    mk = market({"SYNA": [10] * 6, "SYNB": [10] * 6})

    def full(oid, symbol, **kwargs):
        return order(oid, symbol, weight=1.0, **kwargs)

    at_open = [full(1, "SYNA", exit=3, exit_at="open"), full(2, "SYNB", entry=3, at="open")]
    assert reasons(run(mk, at_open)) == {}
    at_close = [full(1, "SYNA", exit=3), full(2, "SYNB", entry=3, at="open"),
                full(3, "SYNB", entry=3)]
    assert reasons(run(mk, at_close)) == {2: "max_gross"}  # the close exit comes too late


def test_limits_are_checked_at_the_previous_close():
    mk = market({"SYNA": [100, 100, 200, 200], "SYNB": [10] * 4})
    for weight, rejected in ((0.4, {2: "max_gross"}), (0.3, {})):
        rows = [order(1), order(2, "SYNB", weight=weight, signal=2, entry=3)]
        assert reasons(run(mk, rows)) == rejected  # SYNA is 1.0 of a NAV of 1.5


def test_orders_that_cannot_be():
    mk = market({"SYNA": [100] * 6})
    rows = [order(1, signal=1, entry=3, exit=2), order(2, exit=1),
            order(3, at="close", hold_days=0), order(4, at="open", exit=1, exit_at="open"),
            order(5, at="open", hold_days=0)]
    res = run(mk, rows)
    assert reasons(res) == dict.fromkeys([1, 2, 3, 4], "exit before entry")
    assert list(res.trades["id"]) == [5]
    for bad in (order(1, signal=1, entry=1), order(1, signal=2, entry=1)):
        with pytest.raises(ValueError, match="looks ahead"):
            run(mk, [bad])
    for bad, message in ((order(1, side="buy"), "side"), (order(1, weight=0.0), "weight"),
                         (order(1, symbol="SYNZ"), "unknown symbol"),
                         (order(1, at="noon"), "entry_at"),
                         (order(1, exit=2, hold_days=1), "not both"),
                         (order(1, stop=5), "unknown columns")):
        with pytest.raises(ValueError, match=message):
            run(mk, [bad])
    with pytest.raises(ValueError, match="missing columns"):
        run(mk, [{k: v for k, v in order(1).items() if k != "priority"}])
    with pytest.raises(ValueError, match="unique"):
        run(mk, [order(1), order(1)])


def test_given_prices_must_lie_inside_the_day():
    panel, ohlc = market({"SYNA": [100, 100, 100, 100]})
    ohlc["high"] = ohlc["high"] + 5
    ohlc["low"] = ohlc["low"] - 10
    res = run((panel, ohlc), [order(1, weight=0.95, exit=2, entry_price=95.0, exit_price=103.0)])
    close(res.daily["net"], [0, 0.95 / 95 * 5, 0.95 / 95 * 3 / (1 + 0.95 / 95 * 5), 0])
    assert res.trades["ret"].iloc[0] == pytest.approx(103 / 95 - 1)
    for bad in ({"entry_price": 89.0}, {"exit_price": 106.0}):
        with pytest.raises(ValueError, match="low-high"):
            run((panel, ohlc), [order(1, exit=2, **bad)])


def test_open_positions_and_orders_after_the_end():
    mk = market({"SYNA": [100, 100, 120]})
    rows = [order(1, exit=10), order(2, signal=2, entry=3), order(3, hold_days=5, priority=2)]
    res = run(mk, rows, Costs(10.0), max_gross=1.0)
    assert reasons(res) == {2: "entry after the last day"}
    assert list(res.trades["exit_reason"]) == ["open", "open"]
    assert list(res.trades["exit_date"]) == ["2020-01-03"] * 2
    # marked at the last close, only the entry cost
    close(res.trades["ret"], [0.2 - 0.001] * 2)


def test_missing_prices():
    mk = market({"SYNA": [100, 100, NAN, 110, 121], "SYNB": [10] * 5})
    held = [order(1, exit=4)]
    with pytest.raises(MissingPrice, match="SYNA.*held"):
        run(mk, held)
    res = run(mk, held, missing="hold")
    close(res.daily["net"], [0, 0, 0, 0.05, 0.055 / 1.05])
    assert res.diagnostics["n_missing_prices"] == 1

    entry = [order(1, signal=1, entry=2)]
    with pytest.raises(MissingPrice, match="entry of order 1"):
        run(mk, entry)
    assert reasons(run(mk, entry, missing="hold")) == {1: "no price at entry"}

    out = [order(1, exit=2)]
    with pytest.raises(MissingPrice, match="exit of order 1"):
        run(mk, out)
    late = run(mk, out, missing="hold")
    assert late.diagnostics["delayed_exits"] == [
        {"id": 1, "symbol": "SYNA", "date": "2020-01-03", "reason": "no price at exit"}]
    trade = late.trades.iloc[0]
    assert (trade["exit_date"], trade["days"]) == ("2020-01-06", 2)
    assert trade["ret"] == pytest.approx(0.1)


def test_delisting_closes_the_trade(monkeypatch):
    monkeypatch.setattr("bench.engine.END_GAP_DAYS", 0)
    mk = market({"SYNA": [100, 100, 100, NAN, NAN], "SYNB": [10] * 5})
    rows = [order(1, exit=4)]
    with pytest.raises(MissingPrice, match="no delisting return"):
        run(mk, rows)
    res = run(mk, rows, Costs(10.0), delisting={"SYNA": -0.6})
    close(res.daily["net"], [0, -0.0005, 0, -0.3 / 0.9995, 0], tol=1e-9)
    trade = res.trades.iloc[0]
    assert (trade["exit_reason"], trade["exit_date"]) == ("delisted", "2020-01-06")
    assert trade["ret"] == pytest.approx(-0.6 - 0.001)
    assert res.diagnostics["n_delistings"] == 1


def test_same_path_as_the_weights_engine_for_positions_never_rebalanced():
    rng = np.random.default_rng(1)
    closes = 50 * np.exp(np.cumsum(rng.normal(0, 0.02, (40, 2)), axis=0))
    mk = market({"SYNA": closes[:, 0], "SYNB": closes[:, 1]})
    costs = Costs(0.0, borrow_bps=300.0, financing_spread=0.03)
    ev = run(mk, [order(1, weight=1.2, entry=1, exit=30),
                  order(2, "SYNB", side="short", weight=0.5, entry=1, exit=30)],
             costs, max_gross=2.0)
    weights = pd.DataFrame([[1.2, -0.5], [0.0, 0.0]], index=CAL[[0, 29]],
                           columns=["SYNA", "SYNB"])
    wt = run_weights(mk[0], weights, costs, cash="zero", info=None, lag=1)
    for column in ("net", "exposure", "borrow", "financing"):
        close(ev.daily[column], wt.daily[column])
    close(ev.contributions, wt.contributions)


def random_case(rng):
    n = 60
    c = 40 * np.exp(np.cumsum(rng.normal(0, 0.02, (n, 3)), axis=0))
    o = c * np.exp(rng.normal(0, 0.005, (n, 3)))
    names = ["SYNA", "SYNB", "SYNC"]
    rows = []
    for k in range(40):
        signal = int(rng.integers(0, n - 2))
        rows.append(order(k, names[int(rng.integers(3))], side=("long", "short")[k % 2],
                          weight=float(rng.uniform(0.1, 0.6)), priority=float(rng.random()),
                          signal=signal, entry=signal + 1, at=("open", "close")[k % 3 % 2],
                          hold_days=int(rng.integers(1, 8)), exit_at=("open", "close")[k % 5 % 2]))
    return (dict(zip(names, c.T, strict=True)), dict(zip(names, o.T, strict=True))), rows


def test_identities_and_no_dependence_on_later_prices():
    rng = np.random.default_rng(2)
    (c, o), rows = random_case(rng)
    costs = Costs(15.0, borrow_bps=100.0)
    base = run(market(c, o, rf=1e-4), rows, costs, cash="tbill", max_gross=1.5, max_positions=4)
    d = base.daily
    close(d["net"], (1 + d["pre"]) * (1 - d["cost"]) - 1)
    close(d["pre"], d["gross"] - d["financing"] - d["borrow"])
    close(base.contributions.sum() + d["cash_income"].sum() - d["financing"].sum(), d["net"].sum())
    close(base.at_cost(2), d["net_2x"])
    assert {"max_gross", "max_positions"} <= set(reasons(base).values())
    assert len(base.trades) + len(base.rejected) == len(rows)
    for t in (5, 20, 41):
        c2 = {k: np.r_[v[: t + 1], v[t + 1:] * 1.07] for k, v in c.items()}
        o2 = {k: np.r_[v[: t + 1], v[t + 1:] * 0.95] for k, v in o.items()}
        other = run(market(c2, o2, rf=1e-4), rows, costs, cash="tbill", max_gross=1.5,
                    max_positions=4)
        pd.testing.assert_frame_equal(other.daily.iloc[: t + 1], d.iloc[: t + 1],
                                      check_exact=True)


def test_warm_up_and_ruin():
    closes = {"SYNA": [100, 100, 110, 121]}
    mk = market(closes, eval_start=CAL[2])
    res = run(mk, [order(1, exit=3), order(2, exit=1, at="open", priority=0)])
    assert list(res.daily.index) == list(CAL[2:4])
    assert list(res.trades["id"]) == [1]  # the other was over before the first reported day
    assert res.daily["exposure"].iloc[0] == pytest.approx(0.5)
    with pytest.raises(Ruin, match="2020-01-03"):
        run(market({"SYNA": [100, 100, 300]}), [order(1, side="short", weight=0.8)])


def test_bars_must_be_on_the_panels_basis():
    panel, ohlc = market({"SYNA": [100, 101, 102]})
    with pytest.raises(ValueError, match="adjustment basis"):
        run((panel, {**ohlc, "close": ohlc["close"] * 1.01}), [order(1)])
    longer = {**ohlc, "open": pd.concat([ohlc["open"], frame({"SYNA": [1] * 5}).iloc[3:]])}
    with pytest.raises(ValueError, match="calendar"):
        run((panel, longer), [order(1)])
    with pytest.raises(ValueError, match="'low' is missing"):
        run((panel, {k: v for k, v in ohlc.items() if k != "low"}), [order(1)])


def test_registry_and_probe(monkeypatch):
    written = []
    monkeypatch.setattr(events_mod, "register_run", lambda *a: written.append(a))
    synthetic, ohlc = market({"SYNA": [100, 101, 102]})
    with pytest.raises(ValueError, match="probe"):
        run((synthetic.with_prices(synthetic.prices), ohlc), [order(1)])
    p = synthetic.prices
    panel = Panel(prices=p, rf=pd.Series(0.0, p.index), dataset="toy", kind="dev",
                  candidate="cand", eval_start=p.index[0], eval_end=p.index[-1],
                  token=panel_mod._TOKEN)
    info = RunInfo("t", "cand", "h", "dev", {})
    with pytest.raises(ValueError, match="register=False"):
        run_events(panel, pd.DataFrame([order(1)]), FREE, cash="zero", info=info, ohlc=ohlc,
                   register=False)
    res = run_events(panel, pd.DataFrame([order(1)]), FREE, cash="zero", info=info, ohlc=ohlc)
    (got, dataset, window, excess, ppy), = written
    assert (got, dataset, len(window), ppy) == (info, "toy", 3, 252)
    close(excess, res.daily["excess"])
