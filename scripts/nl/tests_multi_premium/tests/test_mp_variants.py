"""The extras: variants of the roster, K4's cost, the double-cost path, the benchmarks."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from bench import engine, prereg, series, shares

from tests_multi_premium import books, double_cost, inputs, rule, toy, variants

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

ENTRY = pd.Timestamp("2009-03-31")  # K4's 252nd return: its share goes from 0 to 5%
ZERO = engine.Costs(bps=0.0, borrow_bps=0.0, financing_spread=0.0)


def first_row(chosen, built=None) -> dict:
    return row(rule.book_rows(panel(built or roster_inputs()), chosen), DECIDED)


def check(got: dict, want: dict) -> None:
    assert set(got) == set(want)
    for name, value in want.items():
        assert got[name] == pytest.approx(value, abs=1e-12), name


@pytest.mark.parametrize(("name", "want"), [
    ("xa_trend", {"SYNA": 0.8, "SYNC": 0.2}),                  # budget 1 + 1 against 0.5
    ("mom_div", {"SYNA": 0.6, "SYNB": 0.4}),                   # 1.5 against 1
    ("crypto_trend", {"SYNA": 1.25 / 2.75, "SYNB": 1 / 2.75, "SYNC": 0.5 / 2.75}),
    ("rb_core", {"SYNB": 1 / 1.5, "SYNC": 0.2}),               # absent: the surplus is cash
])
def test_leaving_a_sleeve_out_gives_its_budget_to_k1(name, want):
    check(first_row(variants.without(name)), want)


def test_leaving_an_overlay_out():
    overlay = sleeve(constant({"SYNO": 0.4}), zigzag(0.01))
    built = roster_inputs(tsy_eom=overlay)
    assert "SYNO" in first_row(rule.all_in(), built)
    assert "SYNO" not in first_row(variants.without("tsy_eom"), built)
    assert list(variants.leave_one_out()) == [
        "without_rb_core", "without_xa_trend", "without_mom_div", "without_crypto_trend",
        "without_tsy_eom", "without_muni_cef_january"]


def test_without_gold_takes_the_other_k1_book_and_holds_k2s_gold_in_cash():
    trend = sleeve(constant({"SYNB": 0.5, "SYNGLD": 0.5}), zigzag(0.01),
                   rows({"2009-01-14": {"SYNB": 0.3, "SYNGLD": 0.7}}))
    built = roster_inputs(xa_trend=trend, rb_core_no_gold=sleeve(constant({"SYNQ": 1.0}),
                                                                 zigzag(0.01)))
    chosen = variants.without_gold(instruments=("SYNGLD",))
    out = rule.book_rows(panel(built), chosen)
    check(row(out, DECIDED), {"SYNQ": 0.4, "SYNB": 0.2, "SYNC": 0.2})
    check(row(out, "2009-01-14"), {"SYNQ": 0.4, "SYNB": 0.4 * 0.3, "SYNC": 0.2})
    assert variants.without_gold().zeroed == {"xa_trend": ("GLD",)}


def test_passed_only():
    check(first_row(variants.passed_only({"mom_div"})), {"SYNC": 0.5 / 2.75})  # K1 slot: cash
    check(first_row(variants.passed_only({"mom_div"}, core_anyway=True)),
          {"SYNA": 2.25 / 2.75, "SYNC": 0.5 / 2.75})
    check(first_row(variants.passed_only({"rb_core"})), {"SYNA": 1.0})
    chosen = variants.passed_only({"mom_div", "tsy_eom"})
    assert set(chosen.overlays) == {"tsy_eom"} and chosen.slots["rb_core"].budget == 2.25
    assert chosen.slots["rb_core"].holds is None
    nothing = rule.book_rows(panel(roster_inputs()), variants.passed_only(set()))
    assert nothing.shape[1] == 0  # no instrument at all: the line is T-bills
    with pytest.raises(ValueError, match="not in the roster"):
        variants.passed_only({"gold"})


def test_the_cash_slot_drifts_with_the_t_bill():
    p = panel(roster_inputs(), rf=1e-4)
    path = rule.shares_of(p, variants.passed_only({"mom_div"}), "sd_252")
    c, z = np.array([2.25, 0.5]) / 2.75, zigzag(0.01).loc["2009-01-05"]
    got = path.after.loc["2009-01-05", ["rb_core", "mom_div"]]
    np.testing.assert_allclose(got, c * [1 + 1e-4, 1 + z] / (1 + c @ [1e-4, z]), rtol=1e-14)


def test_another_input_in_a_slot():
    built = roster_inputs(mom_div_n30=sleeve(constant({"SYNM": 1.0}), zigzag(0.01)))
    check(first_row(variants.replaced("mom_div", "mom_div_n30"), built),
          {"SYNA": 0.4, "SYNB": 0.4, "SYNM": 0.2})


def with_crypto():
    """K4 gets its 252nd return at the end of March."""
    start = DAYS[DAYS.get_loc(ENTRY) - 251]
    net = zigzag(0.01).loc[start:]
    days = DAYS[DAYS.get_loc(start) - 1 :]
    level = series.levels(net.reindex(days)).rename("SYND").to_frame()
    twice = net - 0.001  # K4's own cost, once more
    none = pd.DataFrame(index=pd.DatetimeIndex([]))
    held = [constant({"SYND": 1.0}, days)]
    return panel(roster_inputs(crypto_trend=inputs.SleeveInput([none], held, net, twice, level)))


def grid_of(p, costs=ZERO):
    pre = prereg.load("multi_premium")
    return engine.run_grid(p, variants.signal_of(rule.all_in()), pre.grid, costs, cash="tbill",
                           info=None, missing="hold")


def test_the_k4_share_cost_is_charged_on_the_change_of_its_share_only():
    p = with_crypto()
    grid = grid_of(p)
    more = variants.k4_share_cost(p, grid, rule.all_in(), info=None)
    fill = pd.Timestamp("2009-04-01")
    for before, after in zip(grid.results, more.results, strict=True):
        extra = after.daily["cost"] - before.daily["cost"]
        assert extra.loc[fill] == pytest.approx(27.5e-4 * 0.05, abs=1e-12)
        assert np.abs(extra.drop(fill)).max() == 0
        np.testing.assert_allclose(after.daily["pre"], before.daily["pre"])
        assert after.daily["net"].loc[fill] == pytest.approx(
            (1 + before.daily["pre"].loc[fill]) * (1 - 27.5e-4 * 0.05) - 1, abs=1e-15)
    free = variants.k4_share_cost(p, grid, variants.without("crypto_trend"), info=None)
    np.testing.assert_allclose(free.average.daily["cost"], grid.average.daily["cost"])


def test_the_double_cost_path_doubles_k4s_own_cost_too():
    p = with_crypto()
    grid = grid_of(p)
    got = double_cost.with_true_double_cost(p, grid, variants.signal_of(rule.all_in()),
                                            sleeve="crypto_trend", instrument="SYND")
    day = "2009-04-02"  # first day after the fill: 5% in K4 in both runs
    for before, after in zip(grid.results, got.results, strict=True):
        np.testing.assert_array_equal(before.daily["net_2x"], before.daily["net"])  # the engine
        np.testing.assert_array_equal(after.daily["net"], before.daily["net"])
        gap = after.daily["net_2x"].loc[day] - before.daily["net"].loc[day]
        assert gap == pytest.approx(-0.05 * 0.001, abs=1e-9)
        assert (after.daily["excess_2x"] == after.daily["net_2x"] - after.daily["rf"]).all()
    assert got.average.daily["net_2x"].sum() < grid.average.daily["net_2x"].sum()


def test_sixty_forty_and_spy_are_dated_like_the_book():
    p = panel(roster_inputs())
    out = books.sixty_forty(p, {"SYNA": 0.6, "SYNB": 0.4})
    assert [str(d.date()) for d in out.index] == [
        "2008-12-31", "2009-01-30", "2009-02-27", "2009-03-31", "2009-04-30", "2009-05-29",
        "2009-06-30"]
    assert (out["SYNA"] == 0.6).all() and (out["SYNB"] == 0.4).all()
    assert list(books.spy_alone(p, "SYNA").index) == [DECIDED]
    assert books.PARAMS["benchmarks"] == {"sixty_forty": {"SPY": 0.6, "IEF": 0.4}, "spy": "SPY"}
    held = engine.run_weights(p, out, engine.Costs(bps=2.0), cash="tbill", info=None,
                              register=False).held
    assert held.loc[FIRST_FILL].abs().sum() == 0
    np.testing.assert_allclose(held.loc["2009-01-05", ["SYNA", "SYNB"]], [0.6, 0.4])


def test_k1_alone_is_its_own_saved_path():
    data = toy.market(1)
    p = toy.panel_of(toy.inputs_of(data), data.rf)
    out = books.sleeve_alone(p, "rb_core")
    assert out.index.equals(p.prices.index[p.prices.index >= p.eval_start])
    np.testing.assert_array_equal(out["net"], p.extra["net"]["rb_core"].loc[out.index])
    np.testing.assert_allclose(out["excess"], out["net"] - data.rf.loc[out.index])
    with pytest.raises(ValueError, match="no return on every"):
        books.sleeve_alone(p, "crypto_trend")


def test_the_average_book_of_the_cells():
    p = panel(roster_inputs())
    a = rows({"2008-12-31": {"SYNA": 1.0}, "2009-01-14": {"SYNC": 1.0}})
    b = rows({"2008-12-31": {"SYNB": 0.5}})
    out = books.average_book(p, [a, b], ZERO)
    assert list(out.index) == [DECIDED, pd.Timestamp("2009-01-14")]
    check(row(out, DECIDED), {"SYNA": 0.5, "SYNB": 0.25})
    check(row(out, "2009-01-14"), {"SYNC": 0.5, "SYNB": 0.25})  # the other cell keeps SYNB
    same = books.average_book(p, [a, a], ZERO)
    pd.testing.assert_frame_equal(same, a.reindex(columns=p.prices.columns, fill_value=0.0))


def test_orders_a_month_counts_changed_positions_only():
    days = pd.DatetimeIndex(["2009-01-30", "2009-02-02", "2009-02-03", "2009-02-04"])
    units = pd.DataFrame({"SYNA": [10.0, 10, 20, 25], "SYNB": [0.0, 3, 3, 0]}, index=days)
    close = pd.DataFrame(1.0, index=days, columns=units.columns)
    close.loc["2009-02-04", "SYNB"] = np.nan  # delisted: gone without an order
    splits = pd.DataFrame(1.0, index=days, columns=units.columns)
    splits.loc["2009-02-03", "SYNA"] = 2.0  # 10 become 20 without an order
    assert books.orders_per_month(units, close, splits) == 2 / 2  # SYNB 02-02, SYNA 02-04
    assert books.orders_per_month(units, close) == 3 / 2


def test_whole_share_inputs_take_crypto_in_fractions():
    data = toy.market(1)
    p = toy.panel_of(toy.inputs_of(data), data.rf)
    close, dividends, splits = books.whole_share_inputs(p, fractional=[toy.CRYPTO])
    assert close[toy.CRYPTO].max() < 1e-3 < close["SYNSPY"].min()
    np.testing.assert_allclose(close[toy.CRYPTO] * 1e6, p.prices[toy.CRYPTO])
    np.testing.assert_array_equal(close["SYNSPY"], p.prices["SYNSPY"])
    assert (dividends.fillna(0) == 0).all().all() and (splits.fillna(1) == 1).all().all()
    with pytest.raises(ValueError, match="no prices as traded"):
        books.whole_share_inputs(panel(roster_inputs()))


def test_fractional_units_scale_the_dividend_with_the_price():
    """Found on the development run: only the price was scaled, so a dividend was paid a million
    times over. The account of finely divisible units must follow the fractional weights."""
    days = pd.bdate_range("2009-01-02", periods=300)
    level = pd.Series(np.linspace(50.0, 60.0, 300), index=days, name="SYNA")
    paid = pd.Series(0.0, index=days, name="SYNA")
    paid.iloc[[60, 120, 180]] = 0.5
    p = SimpleNamespace(prices=level.to_frame(), extra={
        "close": level.to_frame(), "dividend": paid.to_frame(),
        "split": pd.DataFrame(1.0, index=days, columns=["SYNA"])})
    close, dividends, splits = books.whole_share_inputs(p, fractional=["SYNA"])
    np.testing.assert_allclose(dividends / close, p.extra["dividend"] / p.extra["close"])
    book = pd.DataFrame({"SYNA": [1.0]}, index=days[:1])
    out = shares.run_shares(close, book, engine.Costs(bps=5.0), rf=pd.Series(0.0, index=days),
                            cash="tbill", dividends=dividends, splits=splits)
    np.testing.assert_allclose(out.daily["net"], out.fractional["net"], atol=2e-4)
