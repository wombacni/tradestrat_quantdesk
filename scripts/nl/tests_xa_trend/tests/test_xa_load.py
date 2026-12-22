"""Futures plumbing on toy files: off-calendar days, rolls, the engine's hole logic and costs."""

import numpy as np
import pandas as pd
import pytest
from bench import futures
from bench.panel import synthetic_panel
from made_up import REAL
from tests_xa_trend import load

A, B, C = "A", "B", "C"


def source(rows: dict) -> pd.DataFrame:
    """rows: date -> (price, price_contract, forward, forward_contract)."""
    frame = pd.DataFrame.from_dict(
        rows, orient="index", columns=["price", "price_contract", "forward", "forward_contract"])
    frame.index = pd.DatetimeIndex(frame.index)
    return frame.assign(carry=np.nan, carry_contract=None)


def test_a_move_outside_the_calendar_is_booked_on_the_next_day_with_a_price():
    frame = source({
        "2020-01-06": (100.0, A, 101.0, B), "2020-01-07": (101.0, A, 102.0, B),
        "2020-01-11": (103.0, A, 104.0, B),                    # Saturday: not in the calendar
        "2020-01-13": (104.0, A, 105.0, B), "2020-01-15": (104.0, A, 105.0, B),
        "2020-01-18": (106.0, A, 107.0, B),                    # Saturday
        "2020-01-21": (108.0, A, 109.0, B)})
    calendar = pd.DatetimeIndex(["2020-01-06", "2020-01-07", "2020-01-08", "2020-01-13",
                                 "2020-01-14", "2020-01-15", "2020-01-20", "2020-01-21"])
    level, unlinked = load.signal_level(frame, calendar)
    returns = (level / level.shift(1) - 1).to_numpy()[1:]
    # 7th: 1 percent; 8th: no price, 0; 13th: 104/101 - 1 (holds the Saturday's move); 14th: 0;
    # 15th: 0; 20th: no price, 0 (the Saturday of the 18th waits); 21st: 108/104 - 1
    assert returns == pytest.approx([0.01, 0, 104 / 101 - 1, 0, 0, 0, 108 / 104 - 1])
    assert not len(unlinked)


def test_a_roll_uses_the_forward_price_and_an_unlinkable_one_returns_zero():
    frame = source({
        "2020-01-06": (100.0, A, 110.0, B), "2020-01-07": (112.0, B, 120.0, C),
        "2020-01-08": (113.0, B, 121.0, C), "2020-01-09": (130.0, "D", 140.0, "E")})
    calendar = frame.index
    level, unlinked = load.signal_level(frame, calendar)
    returns = (level / level.shift(1) - 1).to_numpy()[1:]
    assert returns == pytest.approx([112 / 110 - 1, 113 / 112 - 1, 0.0])
    assert list(unlinked) == [pd.Timestamp("2020-01-09")]
    rolls = load.unlinked_rolls(["SYN"], calendar, lambda market: frame)
    assert rolls == [{"market": "SYN", "date": "2020-01-09"}]


def test_the_file_is_cut_to_the_calendar_before_held_is_derived():
    # the source switches to B after the close of Monday, on a row the calendar does not hold
    frame = source({
        "2020-01-02": (10.0, A, 11.0, B), "2020-01-03": (10.5, A, 11.5, B),
        "2020-01-04": (10.6, A, 11.6, B),                      # Saturday
        "2020-01-06": (12.0, B, 13.0, C), "2020-01-07": (12.5, B, 13.5, C)})
    calendar = load.reference_calendar(frame)
    contracts, held = load.contract_frames(["SYN"], calendar, lambda market: frame)
    assert held["SYN"].tolist() == [A, B, B, B]                # switch at Friday's close
    assert contracts["SYN"].loc["2020-01-03", B] == 11.5       # where B has a price
    assert np.isnan(contracts["SYN"].loc["2020-01-06", A])


def holes(prices_a, prices_b, held):
    days = pd.bdate_range("2020-01-06", periods=len(held))
    contracts = pd.DataFrame({A: prices_a, B: prices_b}, index=days, dtype=float)
    return days, contracts, pd.Series(held, index=days)


def test_roll_walk_finds_postponed_and_stale_rolls():
    nan = np.nan
    #           d0   d1 (B missing: postponed)  d2 (A missing: stale)  d3
    days, contracts, held = holes([10, 10, nan, nan], [nan, nan, 11, 11], [A, B, B, B])
    walk = load.roll_walk(contracts, held, days)
    assert walk["postponed"] == [str(days[1].date())]
    assert walk["rolls"] == walk["stale"] == [str(days[2].date())]
    assert walk["no_price"] == [str(days[2].date())]


def test_roll_walk_agrees_with_the_engine():
    nan = np.nan
    #           bought on d1 (A); d2: B missing, postponed; d3: A missing, closed at its last
    days, contracts, held = holes([10, 10, 10, nan, nan], [nan, nan, nan, 11, 11],
                                  [A, A, B, B, B])
    targets = pd.DataFrame({"SYN": 1.0}, index=days[:1])
    spec = {"multiplier": 1.0, "tick_size": 0.0, "ticks_per_side": 1.0, "fee": 0.0}
    panel = synthetic_panel(pd.DataFrame({"SYN": 1.0}, index=days))
    result = futures.run_futures(
        {"SYN": contracts}, {"SYN": held}, targets, {"SYN": spec}, rf=panel.rf, cash="zero",
        capital=100.0, whole=False, info=None, lag=1, missing="hold", panel=panel)
    walk = load.roll_walk(contracts, held, days)
    diag = result.diagnostics
    assert walk["postponed"] == [str(days[2].date())] and walk["stale"] == [str(days[3].date())]
    assert [r["date"] for r in diag["rolls"]] == walk["rolls"]
    assert [r["date"] for r in diag["rolls"] if r["stale_close"]] == walk["stale"]
    assert [r["date"] for r in diag["postponed_rolls"]] == walk["postponed"]


def config(folder, percentage: float = 0.0):
    folder.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"Instrument": ["SYN"], "SpreadCost": [0.2]}).to_csv(
        folder / "spreadcosts.csv", index=False)
    pd.DataFrame({"Instrument": ["SYN"], "Pointsize": [10.0], "PerBlock": [0.5],
                  "Percentage": [percentage], "PerTrade": [0.0]}).to_csv(
        folder / "instrumentconfig.csv", index=False)
    return folder


def test_costs_are_one_tick_cost_plus_the_fee_per_contract(tmp_path):
    spec = load.futures_specs(["SYN"], config(tmp_path / "c"), REAL.ticks_per_side)["SYN"]
    assert (spec.multiplier, spec.tick_size, spec.fee) == (10.0, 0.2, 0.5)
    assert spec.side_cost == pytest.approx(1 * 0.2 * 10 + 0.5)
    days = pd.bdate_range("2020-01-06", periods=3)
    contracts = pd.DataFrame({A: [100.0, 100.0, 100.0]}, index=days)
    panel = synthetic_panel(pd.DataFrame({"SYN": 1.0}, index=days))
    result = futures.run_futures(
        {"SYN": contracts}, {"SYN": pd.Series(A, index=days)},
        pd.DataFrame({"SYN": 0.5}, index=days[:1]), {"SYN": spec}, rf=panel.rf, cash="zero",
        capital=1000.0, whole=False, info=None, lag=1, missing="hold", panel=panel)
    # 0.5 * 1000 / (100 * 10) = 0.5 contracts, 2.5 a contract: 1.25 on 1000
    assert result.daily["cost"].iloc[1] == pytest.approx(0.00125)


def test_a_percentage_fee_in_the_config_is_refused(tmp_path):
    with pytest.raises(ValueError, match="percentage"):
        load.futures_specs(["SYN"], config(tmp_path / "c", percentage=1e-4), 1.0)


def test_the_store_rates_are_continued_from_the_second_copy_which_must_agree():
    days = pd.bdate_range("2020-01-06", periods=4)
    stored = pd.Series([1.0, 1.1], index=days[:2])
    newer = pd.Series([1.0, 1.1, 1.2, 1.3], index=days)
    assert load.merge_rates(stored, newer).tolist() == [1.0, 1.1, 1.2, 1.3]
    with pytest.raises(ValueError, match="differ on 1 date"):
        load.merge_rates(stored, newer.replace(1.1, 1.15))
    with pytest.raises(ValueError, match="no common date"):
        load.merge_rates(stored, newer.iloc[2:])


def test_a_market_that_ends_before_the_period_is_refused():
    frame = source({"2020-01-06": (100.0, A, 101.0, B), "2020-01-07": (101.0, A, 102.0, B)})
    calendar = pd.bdate_range("2020-01-06", "2020-02-07")
    with pytest.raises(ValueError, match="the file ends 2020-01-07"):
        load.contract_frames(["SYN"], calendar, lambda market: frame)


def test_etf_data_with_a_gap_or_a_stale_t_bill_is_refused():
    days = pd.bdate_range("2020-01-06", periods=30)
    prices = pd.DataFrame({"SYN": 1.0}, index=days)
    prices.iloc[5] = np.nan
    with pytest.raises(ValueError, match="no price on 1 day"):
        load.check_no_gaps(prices)
    with pytest.raises(ValueError, match="ends"):
        load.check_rates(pd.Series([1.0, 1.0], index=days[:2] - pd.Timedelta(days=7)), days)
