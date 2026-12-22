"""The book row by row, computed by hand (see hand.py for the made-up sleeves)."""

import numpy as np
import pandas as pd
import pytest
from bench import engine

from tests_multi_premium import rule

from .hand import (
    DAYS,
    DECIDED,
    FIRST_FILL,
    constant,
    panel,
    roster_inputs,
    row,
    rows,
    sleeve,
    zigzag,
)

BASE = {"SYNA": 0.4, "SYNB": 0.4, "SYNC": 0.2}
NEXT = pd.Timestamp("2009-01-15")
T = pd.Timestamp("2009-01-14")


def check(got: dict, want: dict) -> None:
    assert set(got) == set(want)
    for name, value in want.items():
        assert got[name] == pytest.approx(value, abs=1e-12), name


def held_from(day, before: dict, after: dict) -> pd.DataFrame:
    """Weights after each close: ``before``, and ``after`` from ``day`` on."""
    names = list(dict.fromkeys([*before, *after]))
    out = constant({n: before.get(n, 0.0) for n in names})
    out.loc[pd.Timestamp(day):] = [after.get(n, 0.0) for n in names]
    return out


def run(p, weights, bps=10.0, **more):
    costs = engine.Costs(bps=bps, borrow_bps=0.0, financing_spread=0.025)
    return engine.run_weights(p, weights, costs, cash="tbill", info=None, register=False, **more)


def signal(built: dict, rf: float = 0.0, **kw) -> pd.DataFrame:
    return rule.signal(panel(built, rf), **kw)


def test_the_first_order_is_decided_at_the_close_before_the_first_fill():
    out = signal(roster_inputs())
    assert list(out.index) == [DECIDED]  # equal returns: no drift, no other reset
    check(row(out, DECIDED), BASE)


def test_the_first_row_takes_the_current_weights_of_sleeves_and_overlays():
    switched = sleeve(held_from("2008-12-16", {"SYNB": 1.0}, {"SYNE": 1.0}), zigzag(0.01),
                      rows({"2008-12-15": {"SYNE": 1.0}, "2008-12-29": {"SYNE": 1.0}}))
    overlay = sleeve(held_from("2008-11-17", {"SYNO": 0.0}, {"SYNO": 0.4}), zigzag(0.01),
                     rows({"2008-11-14": {"SYNO": 0.4}}))
    out = signal(roster_inputs(xa_trend=switched, tsy_eom=overlay))
    assert list(out.index) == [DECIDED]  # their earlier orders write no row
    check(row(out, DECIDED), {"SYNA": 0.4, "SYNE": 0.4, "SYNC": 0.2, "SYNO": 0.2})
    check(row(signal(roster_inputs(tsy_eom=overlay), overlays="without"), DECIDED), BASE)


def test_the_first_fill_of_the_engine_is_the_first_fill_day():
    p = panel(roster_inputs())
    held = run(p, rule.signal(p)).held
    assert (held.loc[:FIRST_FILL] == 0).all().all()  # start-of-day: nothing through 01-02
    np.testing.assert_allclose(held.loc["2009-01-05", ["SYNA", "SYNB", "SYNC"]], [0.4, 0.4, 0.2])


@pytest.mark.parametrize(("month_end", "too_late"),
                         [("2009-03-31", False), ("2009-04-30", True)])
def test_a_late_sleeve_enters_at_the_first_month_end_with_252_returns(month_end, too_late):
    start = DAYS[DAYS.get_loc(pd.Timestamp("2009-03-31")) - 251 + int(too_late)]
    crypto = sleeve(constant({"SYND": 1.0}, DAYS[DAYS >= "2008-03-03"]),
                    zigzag(0.01).loc[start:])
    out = signal(roster_inputs(crypto_trend=crypto))
    assert list(out.index) == [DECIDED, pd.Timestamp(month_end)]
    check(row(out, DECIDED), BASE)
    # budgets 1, 1, 0.5, 0.25 over 2.75; K4 capped at 5%, the surplus to K1
    check(row(out, month_end), {"SYNA": 1 / 2.75 + (0.25 / 2.75 - 0.05), "SYNB": 1 / 2.75,
                                "SYNC": 0.5 / 2.75, "SYND": 0.05})


def moved(name_net: pd.Series, day: str, value: float) -> pd.Series:
    out = name_net.copy()
    out.loc[day] = value
    return out


def test_one_sleeve_orders_while_the_others_have_drifted():
    z = zigzag(0.01).loc["2009-01-07"]
    drifting = sleeve(held_from("2009-01-07", {"SYNB": 1.0}, {"SYNB": 0.9, "SYNA": 0.05}),
                      moved(zigzag(0.01), "2009-01-07", 0.03))
    ordering = sleeve(held_from("2009-01-15", {"SYNC": 1.0}, {"SYNE": 1.0}), zigzag(0.01),
                      rows({"2009-01-14": {"SYNE": 1.0}}))
    out = signal(roster_inputs(xa_trend=drifting, mom_div=ordering))
    assert list(out.index) == [DECIDED, T]  # xa_trend's weights changed without an order
    growth = 1 + 0.4 * z + 0.4 * 0.03 + 0.2 * z
    share = {"a": 0.4 * (1 + z) / growth, "b": 0.4 * 1.03 / growth, "c": 0.2 * (1 + z) / growth}
    check(row(out, T), {"SYNA": share["a"] + share["b"] * 0.05, "SYNB": share["b"] * 0.9,
                        "SYNE": share["c"]})
    assert share["b"] > 0.4 and share["c"] < 0.2


def crossing(buys: str) -> dict:
    """K1 sells its SYNA on 01-14 while K2, in cash before, buys ``buys``."""
    sells = sleeve(held_from(NEXT, {"SYNA": 1.0}, {"SYNA": 0.0}), zigzag(0.01),
                   rows({"2009-01-14": {"SYNA": 0.0}}))
    takes = sleeve(held_from(NEXT, {buys: 0.0}, {buys: 1.0}), zigzag(0.01),
                   rows({"2009-01-14": {buys: 1.0}}))
    return roster_inputs(rb_core=sells, xa_trend=takes)


@pytest.mark.parametrize(("buys", "traded"), [("SYNA", 0.0), ("SYNE", 0.8)])
def test_costs_fall_on_the_net_trade_of_the_book(buys, traded):
    p = panel(crossing(buys))
    daily = run(p, rule.signal(p), bps=10.0).daily
    assert daily.loc[NEXT, "turnover"] == pytest.approx(traded, abs=1e-12)
    assert daily.loc[NEXT, "cost"] == pytest.approx(traded * 10e-4, abs=1e-15)
    assert daily.loc[FIRST_FILL, "cost"] == pytest.approx(0.6 * 10e-4, abs=1e-15)  # K1 and K3


def with_short_leg() -> dict:
    fund = sleeve(held_from("2009-01-15", {"SYNP": 0.0}, {"SYNP": 1.0, "SYNA": -1.0}),
                  zigzag(0.01), rows({"2009-01-14": {"SYNP": 1.0, "SYNA": -1.0}}))
    bond = sleeve(held_from("2009-01-22", {"SYNA": 0.0}, {"SYNA": -3.0}), zigzag(0.01),
                  rows({"2009-01-21": {"SYNA": -3.0}}))
    return roster_inputs(muni_cef_january=fund, tsy_eom=bond)


def test_overlay_orders_write_rows_and_the_cap_scales_only_the_overlays():
    out = signal(with_short_leg())
    assert list(out.index) == [DECIDED, T, pd.Timestamp("2009-01-21")]
    # 0.3 x (1, -1): SYNA 0.4 - 0.3, gross 1.0, nothing scaled
    check(row(out, T), {"SYNA": 0.1, "SYNB": 0.4, "SYNC": 0.2, "SYNP": 0.3})
    # overlays {SYNA -1.8, SYNP 0.3}: gross(f) = 0.2 + 2.1 f above the sign change of SYNA
    f = (1.3 - 0.2) / 2.1
    got = row(out, "2009-01-21")
    check(got, {"SYNA": 0.4 - 1.8 * f, "SYNB": 0.4, "SYNC": 0.2, "SYNP": 0.3 * f})
    assert got["SYNA"] < 0
    assert sum(abs(w) for w in got.values()) == pytest.approx(1.3, abs=1e-12)


def test_the_overlays_are_not_scaled_by_shares():
    one = sleeve(constant({"SYNO": 0.4}), zigzag(0.01), rows({"2009-01-14": {"SYNO": 0.4}}))
    out = signal(roster_inputs(tsy_eom=one, muni_cef_january=sleeve(
        constant({"SYNP": 0.2}), zigzag(0.01))))
    check(row(out, T), BASE | {"SYNO": 0.5 * 0.4, "SYNP": 0.3 * 0.2})  # gross 1.26


@pytest.mark.parametrize("longs", [True, False])
def test_financing_at_the_tbill_plus_two_and_a_half_percent_and_tbill_on_idle_cash(longs):
    rf = 1e-4
    if longs:  # overlay 0.5 x 0.4 on top of 1.0 of sleeves: 1.2 long
        built = roster_inputs(tsy_eom=sleeve(constant({"SYNO": 0.4}), zigzag(0.01)))
    else:  # K3 holds nothing: its 20% is idle
        built = roster_inputs(mom_div=sleeve(constant({"SYNC": 0.0}), zigzag(0.01)))
    p = panel(built, rf)
    daily = run(p, rule.signal(p), bps=0.0).daily
    day = daily.loc["2009-01-05"]
    if longs:
        assert day["pre"] == pytest.approx(-0.2 * (rf + 0.025 / 252), abs=1e-15)
    else:
        assert day["pre"] == pytest.approx(0.2 * rf, abs=1e-15)


def four_cells(order_day: str) -> list:
    """Four cells: cell 0 orders SYNE at ``order_day``, cell 2 orders cash, cells 1 and 3 hold."""
    held = [held_from("2009-01-15", {"SYNC": 1.0}, {"SYNE": 1.0}), constant({"SYNC": 0.8}),
            held_from("2009-01-15", {"SYNC": 0.6}, {"SYNC": 0.0}), constant({"SYNF": 0.4})]
    none = pd.DataFrame(index=pd.DatetimeIndex([]))
    orders = [rows({order_day: {"SYNE": 1.0}}), none, rows({order_day: {"SYNC": 0.0}}), none]
    return [sleeve(held, zigzag(0.01), orders)]


def test_the_average_of_four_cells():
    built = roster_inputs(mom_div=four_cells("2009-01-14")[0])
    out = signal(built)
    check(row(out, DECIDED), {"SYNA": 0.4, "SYNB": 0.4, "SYNC": 0.2 * (1.0 + 0.8 + 0.6) / 4,
                              "SYNF": 0.2 * 0.4 / 4})
    # the order rows of cells 0 and 2 (SYNE 1, nothing), the weights of cells 1 and 3 after T
    check(row(out, T), {"SYNA": 0.4, "SYNB": 0.4, "SYNC": 0.2 * 0.8 / 4, "SYNE": 0.2 * 1.0 / 4,
                        "SYNF": 0.2 * 0.4 / 4})


def test_a_sleeve_without_a_share_writes_no_row():
    days = DAYS[DAYS >= "2008-12-01"]
    young = sleeve(constant({"SYND": 1.0}, days), zigzag(0.01, days),
                   rows({"2009-01-14": {"SYND": 1.0}}))
    assert list(signal(roster_inputs(crypto_trend=young)).index) == [DECIDED]


def cut(built: dict, end: str) -> dict:
    return {name: sleeve(one.held[0].loc[:end], one.net.loc[:end]) for name, one in built.items()}


def test_data_that_ends_before_the_first_decision_gives_no_row():
    built = {k: v for k, v in roster_inputs().items() if k != "crypto_trend"}
    built["crypto_trend"] = sleeve(constant({"SYND": 1.0}), zigzag(0.01).loc["2008-12-01":])
    assert len(signal(cut(built, "2008-12-31"))) == 1
    assert len(signal(cut(built, "2008-12-30"))) == 0


def test_only_the_grid_parameters_are_accepted():
    p = panel(roster_inputs())
    with pytest.raises(ValueError, match="roster all_in only"):
        rule.signal(p, roster="other")
    with pytest.raises(ValueError, match="overlays is"):
        rule.signal(p, overlays="both")
