"""Toy-data tests of stockbond_flow. Nothing here reads a price; one test reads SPY's date column.

    <python> -m pytest -q scripts/nl/tests_stockbond_flow
"""

from __future__ import annotations

import sys
from datetime import date
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT / "scripts" / "nl"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, futures, probes  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_stockbond_flow import (  # noqa: E402
    data,
    futures_account,
    probe,
    report,
    rule,
    synthetic,
)


def day(text):
    return pd.Timestamp(text)


def drift(w, rs, rb=0.0):
    return w * (1 + rs) / (w * (1 + rs) + (1 - w) * (1 + rb))


# ------------------------------------------------------------------------------ recursions
def test_threshold_zero_is_the_one_day_relative_return():
    rs, rb = np.array([0.0, 0.10, 0.02, -0.03]), np.array([0.0, 0.0, -0.01, 0.01])
    thr, sig = rule.threshold_signal(rs, rb, np.array([0.0]))
    assert np.isnan(thr[0])
    for i in range(1, 4):  # w is reset to 0.6 every day
        assert thr[i] == pytest.approx(drift(0.6, rs[i], rb[i]) - 0.6, abs=1e-15)
    assert thr[1] == pytest.approx(0.66 / 1.06 - 0.6, abs=1e-15)


def test_threshold_with_a_band_resets_on_yesterdays_weight():
    rs = np.array([0.0, 0.1, 0.1, 0.1, 0.0, 0.1])
    thr, _ = rule.threshold_signal(rs, np.zeros(6), np.array([0.025]))
    w1 = 0.66 / 1.06                        # 0.62264: |w0 - 0.6| = 0, no reset
    w2 = drift(w1, 0.1)                     # 0.64476: |w1 - 0.6| = 0.0226 < 0.025, no reset
    expected = [w1 - 0.6, w2 - 0.6,
                drift(w2, 0.1) - 0.6,       # signal from w2; |w2 - 0.6| >= 0.025: w3 = 0.6
                0.0,                        # from 0.6, no return
                w1 - 0.6]                   # |w4 - 0.6| = 0, drifts again
    assert thr[1:] == pytest.approx(expected, abs=1e-14)


def test_threshold_average_matches_the_text_written_out():
    rng = np.random.default_rng(0)
    rs, rb = rng.normal(0, 0.02, 300), rng.normal(0, 0.008, 300)
    total = np.zeros(300)
    for step in range(26):
        d, w = step / 1000, 0.6
        for i in range(1, 300):
            signal = drift(w, rs[i], rb[i]) - 0.6
            total[i] += signal
            w = 0.6 if abs(w - 0.6) >= d else drift(w, rs[i], rb[i])
    thr, sig = rule.threshold_signal(rs, rb)
    assert sig.shape == (300, 26) and len(rule.D_GRID) == 26 and rule.D_GRID[-1] == 0.025
    assert thr[1:] == pytest.approx(total[1:] / 26, abs=1e-14)


def test_calendar_recursion_resets_the_day_after_a_month_end():
    dates = pd.DatetimeIndex(["2023-01-30", "2023-01-31", "2023-02-01", "2023-02-02"])
    cal = rule.calendar_signal(np.array([0.0, 0.1, 0.1, 0.1]), np.zeros(4), rule.month_ids(dates))
    w1 = drift(0.6, 0.1)
    assert cal[1] == pytest.approx(w1 - 0.6, abs=1e-15)
    assert cal[2] == pytest.approx(drift(w1, 0.1) - 0.6, abs=1e-15)  # still January's weight
    assert cal[3] == pytest.approx(drift(0.6, 0.1) - 0.6, abs=1e-15)  # w(1 February) = 0.6


# ------------------------------------------------------------------------------------ legs
def test_calendar_leg_window_first_session_and_lag():
    cal = np.array([np.nan, .01, -.02, .03, -.04, .05, -.06, .07, .08, .09])
    after = np.array([9, 5, 4, 3, 2, 1, 0, 20, 19, 18])
    first = np.zeros(10, dtype=bool)
    first[7] = True
    got = rule.leg_b(cal, after, first, lag=1)
    #                  -      5 after  window: -sign(Cal(F-1))  first: sign(Cal(F-4)) = cal[4]
    assert got.tolist() == [0, 0, 1, -1, 1, -1, 1, -1, 0, 0]
    assert rule.leg_b(cal, after, first, lag=0)[7] == 1.0   # F = 7, Cal(F-4) = cal[3]
    early = np.zeros(10, dtype=bool)
    early[2] = True                                          # F-4 before the recursion: 0
    assert rule.leg_b(cal, np.full(10, 9), early, lag=1).tolist() == [0.0] * 10
    assert rule.leg_b(np.array([np.nan, 0.0]), np.array([0, 0]), first[:2], 1).tolist() == [0, 0]


def test_legs_clip_before_they_are_combined():
    a = rule.leg_a(np.array([np.nan, 0.03, -0.0075, -0.06, 0.015]))
    assert a.tolist() == pytest.approx([0.0, -1.0, 0.5, 1.0, -1.0])
    b = np.array([1.0, 1.0, -1.0, 0.0, 0.0])
    assert rule.cell_weight("threshold", a, b).tolist() == a.tolist()
    assert rule.cell_weight("calendar", a, b).tolist() == b.tolist()
    assert rule.cell_weight("both", a, b).tolist() == pytest.approx([0.5, 0.0, -0.25, 0.5, -0.5])
    with pytest.raises(ValueError):
        rule.cell_weight("other", a, b)


# ------------------------------------------------------------------------------------ band
def test_band_zero_target_and_bond_ratio():
    target = np.array([0.04, 0.06, 0.06, 0.06, 0.0, 0.0])
    r = np.zeros((6, 2))
    r[3] = [0.1, 0.0]
    o = rule.band_orders(target, 1.0, r, lag=1)
    assert o.ordered.tolist() == [False, True, False, False, True, False]
    assert o.book[2] == pytest.approx([0.06, -0.06])
    assert o.book[3] == pytest.approx([0.066 / 1.006, -0.06 / 1.006])
    assert o.target[4].tolist() == [0.0, 0.0]
    tlt = rule.band_orders(target, rule.BOND_RATIO["TLT"], r, lag=1)
    assert tlt.target[1] == pytest.approx([0.06, -0.03])
    # a holding smaller than the band is still closed when the target is 0
    small = rule.band_orders(np.array([0.06, 0.02, 0.02, 0.0]), 1.0, np.zeros((4, 2)), lag=1)
    assert small.ordered.tolist() == [True, False, False, True]


def test_band_timing_worked_example():
    r = np.array([[0.0, 0.0], [0.2, -0.1], [0.01, -0.005], [0.3, 0.3]])
    for new, ordered in ((0.45, False), (0.46, True)):
        o = rule.band_orders(np.array([0.40, 0.40, new, new]), 1.0, r, lag=1)
        assert o.ordered[0] and not o.ordered[1]
        assert o.book[1].tolist() == [0.4, -0.4]   # day 1's return came before the fill
        assert o.book[2] == pytest.approx([0.404 / 1.006, -0.4 * 0.995 / 1.006], abs=1e-15)
        assert bool(o.ordered[2]) is ordered
    # lag 0 (upper bound): the order fills at its own close and drifts from the next day
    o = rule.band_orders(np.array([0.40, 0.40]), 1.0, r[:2], lag=0)
    assert o.book[1] == pytest.approx(rule.drift_book(np.array([0.4, -0.4]), r[1]))


# -------------------------------------------------------------------------------- calendar
def test_planned_calendar_known_days():
    s = data.planned_sessions(1993, 2027)
    for closed in ("1998-01-19", "2012-01-02", "2021-12-24", "2022-06-20", "2022-12-26",
                   "2023-04-07", "2024-03-29", "2026-07-03", "2026-12-25"):
        assert day(closed) not in s, closed
    for open_ in ("1997-01-20", "2004-12-31", "2010-12-31", "2021-06-18", "2021-12-31",
                  "2026-12-24", "2026-12-31", "2018-12-05"):
        assert day(open_) in s, open_
    assert len(s[(s.year == 2022)]) == 251 and len(s[(s.year == 2024)]) == 252
    assert data._easter(2024) == date(2024, 3, 31) and data._easter(2038) == date(2038, 4, 25)


def test_positions_do_not_depend_on_where_the_data_ends():
    days = data.planned_sessions(2026, 2026)
    held = days[(days >= "2026-11-02") & (days <= "2026-12-18")]
    after, first = data.nyse_positions(held, lag=1)
    at = dict(zip(held, range(len(held)), strict=True))
    assert after[at[day("2026-12-18")]] == 7          # the last day of the data is no month end
    assert first[at[day("2026-11-30")]] and first.sum() == 1
    longer = days[(days >= "2026-11-02")]
    assert data.nyse_positions(longer, 1)[0][: len(held)].tolist() == after.tolist()
    # tau of December 2026 is the 31st: F = 24 December is tau-4
    a2, _ = data.nyse_positions(longer, lag=1)
    pos = dict(zip(longer, a2, strict=True))
    assert pos[day("2026-12-23")] == 4 and pos[day("2026-12-22")] == 5
    assert pos[day("2026-12-31")] > 4  # F = first session of 2027
    # an unplanned closure is ignored: F after 26 October 2012 is the planned 29th (tau-2)
    a3, _ = data.nyse_positions(pd.DatetimeIndex(["2012-10-26"]), lag=1)
    assert a3[0] == 2
    a0, f0 = data.nyse_positions(pd.DatetimeIndex(["2006-12-29", "2007-01-03"]), lag=0)
    assert bool(f0[1]) and a0[0] == 0


def test_futures_calendar_never_ends_the_month_with_the_data():
    days = pd.bdate_range("2024-01-02", "2024-03-14")
    after, first = data.futures_positions(days, lag=1)
    assert after[-1] == 10                             # weekdays of March after the 15th
    full = pd.bdate_range("2024-01-02", "2024-03-29")
    after, first = data.futures_positions(full, lag=1)
    assert bool(first[-1]) and after[-2] == 0


def test_planned_calendar_against_every_spy_date():
    path = data.common.dataset_dir("etf_daily") / "clean" / "daily.parquet"
    if not path.exists():
        pytest.skip("no local data")
    check = probe.calendar_check(data.spy_session_dates())  # reads the date column only
    assert check["ok"], check
    assert check["planned_without_bar"] == [str(d.date()) for d in data.UNPLANNED_CLOSURES]


# --------------------------------------------------------------------------- the signal
def toy_panel(start="2002-07-30", end="2005-03-18", seed=3):
    days = data.planned_sessions(2002, 2005)
    days = days[(days >= start) & (days <= end)]
    rng = np.random.default_rng(seed)
    spy = rng.normal(0.0, 0.012, len(days))
    ief = rng.normal(0.0, 0.005, len(days)) - 0.1 * spy
    tlt = 1.8 * ief + rng.normal(0.0, 0.003, len(days))
    prices = pd.DataFrame({"SYNSPY": 100 * np.cumprod(1 + spy), "SYNIEF": 100 * np.cumprod(1 + ief),
                           "SYNTLT": 100 * np.cumprod(1 + tlt)}, index=days)
    return synthetic_panel(prices, pd.Series(0.00005, index=days))


def by_hand(panel, leg, bond):
    """The whole cell from the text with plain loops (lag 1)."""
    px = panel.prices[["SYNSPY", f"SYN{bond}"]]
    dates = px.index
    r = px.pct_change().fillna(0.0).to_numpy()
    planned = data.planned_sessions(dates[0].year, dates[-1].year + 1)
    ratio = 1.0 if bond == "IEF" else 0.5
    n = len(dates)
    thr, cal = [None] * n, [None] * n
    w_d = [0.6] * 26
    w_c = 0.6
    for i in range(1, n):
        total = 0.0
        for k in range(26):
            total += drift(w_d[k], *r[i]) - 0.6
            w_d[k] = 0.6 if abs(w_d[k] - 0.6) >= k / 1000 else drift(w_d[k], *r[i])
        thr[i] = total / 26
        cal[i] = drift(w_c, *r[i]) - 0.6
        w_c = 0.6 if dates[i - 1].month != dates[i].month else drift(w_c, *r[i])
    rows, held, pending = {}, np.zeros(2), None
    for i in range(n):
        if i:
            held = held * (1 + r[i]) / (1 + held @ r[i])
        if pending is not None:
            held, pending = pending, None
        fill = planned[planned > dates[i]][0]
        month = planned[(planned.year == fill.year) & (planned.month == fill.month)]
        a = 0.0 if thr[i] is None else min(1.0, max(-1.0, -thr[i] / 0.015))
        b = 0.0
        if fill in month[-5:]:
            b = 0.0 if cal[i] is None else -float(np.sign(cal[i]))
        elif fill == month[0] and i - 3 >= 1:
            b = float(np.sign(cal[i - 3]))
        w = {"threshold": a, "calendar": b, "both": (a + b) / 2}[leg]
        if abs(w - held[0]) > 0.05 or (w == 0 and (held != 0).any()):
            pending = np.array([w, -ratio * w])
            rows[dates[i]] = pending
    return pd.DataFrame(rows, index=["SYNSPY", f"SYN{bond}"]).T


@pytest.mark.parametrize("bond", ["IEF", "TLT"])
@pytest.mark.parametrize("leg", ["threshold", "calendar", "both"])
def test_signal_equals_the_loops(leg, bond):
    panel = toy_panel()
    got, want = rule.signal(panel, leg, bond), by_hand(panel, leg, bond)
    assert got.columns.tolist() == ["SYNSPY", f"SYN{bond}"] and len(got) > 100
    assert got.index.equals(want.index)
    assert got.to_numpy() == pytest.approx(want.to_numpy(), abs=1e-12)
    ratio = rule.BOND_RATIO[bond]
    assert np.allclose(got.iloc[:, 1], -ratio * got.iloc[:, 0])
    assert got.iloc[:, 0].abs().max() <= 1.0 and got.index[0] >= day("2002-07-31")


def test_first_decisions_of_the_recursion():
    panel = toy_panel()
    parts = rule.etf_parts(panel, "IEF")
    assert parts.dates[0] == day("2002-07-30") and parts.a[0] == 0 and parts.b[0] == 0
    assert parts.b[1] == 0  # F = 1 August: Cal(F-4) lies before the recursion
    rs, rb = parts.returns[1]
    assert parts.a[1] == pytest.approx(np.clip(-(drift(0.6, rs, rb) - 0.6) / 0.015, -1, 1))


def test_bench_probe_and_truncation_probe_pass_on_toy_data():
    panel = toy_panel()
    for lag in (1, 0):
        res = probes.lookahead(partial(rule.signal, lag=lag), panel, {"leg": "both",
                                                                      "bond": "TLT"})
        assert res.ok and not res.warnings, res.message()
    cells = [{"leg": leg, "bond": "IEF"} for leg in rule.LEGS]
    mid = [d for d in panel.prices.index if 8 <= d.day <= 12][::7]
    ends = [day(t) for t in ("2003-01-30", "2003-01-31", "2003-02-03", "2003-02-24")]
    out = probe.truncation(panel, cells, cuts=mid + ends)
    assert out["ok"] and out["mid_month_checks"] > 0, out


def test_a_probe_would_see_a_month_end_taken_from_the_data():
    """The same comparison catches a signal that counts sessions back from the end of its data."""
    panel = toy_panel()

    def leaky(p):
        month = p.prices.index.to_period("M")
        last = pd.Series(1.0, index=p.prices.index).groupby(month).cumcount(ascending=False)
        return pd.DataFrame({"SYNSPY": (last <= 4).astype(float)}, index=p.prices.index)

    assert not probes.lookahead(leaky, panel, {}).warnings == []


def test_average_book_is_the_mean_of_the_cells():
    panel = toy_panel(end="2003-06-30")
    cells = [{"leg": "calendar", "bond": "IEF"}, {"leg": "threshold", "bond": "TLT"}]
    book = rule.average_book(panel, cells)
    total = pd.DataFrame(0.0, index=panel.prices.index, columns=["SYNSPY", "SYNIEF", "SYNTLT"])
    ordered = pd.Series(False, index=panel.prices.index)
    for cell in cells:
        parts = rule.etf_parts(panel, cell["bond"])
        o = rule.etf_orders(parts, cell["leg"], cell["bond"], 1)
        now = np.where(o.ordered[:, None], o.target, o.book)
        total.loc[parts.dates, ["SYNSPY", f"SYN{cell['bond']}"]] += now / 2
        ordered.loc[parts.dates] |= o.ordered
    pd.testing.assert_frame_equal(book, total[ordered], check_freq=False)


def test_rev5_and_return_split():
    panel = toy_panel(end="2003-06-30")
    f = report.factor_frame(panel)
    r = panel.prices.pct_change()
    spread = r["SYNSPY"] - r["SYNIEF"]
    i = 40
    t = panel.prices.index[i]
    assert f.loc[t, "rev5"] == pytest.approx(
        -np.sign(spread.iloc[i - 6: i - 1].sum()) * spread.iloc[i])
    assert f.loc[t, "SPY"] == pytest.approx(r["SYNSPY"].iloc[i] - 0.00005)
    assert len(f.attrs["rev5_incomplete"]) == 6 and (f["rev5"].iloc[:6] == 0).all()
    costs = engine.Costs(bps={"SYNSPY": 2, "SYNTLT": 2, "SYNIEF": 5}, borrow_bps=50,
                         financing_spread=0.025)
    grid = engine.run_grid(panel, rule.signal, {"leg": ["threshold", "both"], "bond": ["TLT"]},
                           costs, cash="tbill", info=None)
    for result in (*grid.results, grid.average):
        split = report.return_split(result.daily)  # raises if it does not add up
        assert split["trading_cost"] < 0 and split["borrow"] < 0
        assert split["tbill_not_received_on_short_proceeds"] < 0
    stats = report.path_stats(grid.average.daily.loc[f.index], f)
    assert set(stats["alpha"]) == {"SPY", "SPY_IEF", "SPY_IEF_rev5"}
    assert set(stats["alpha"]["SPY_IEF_rev5"]["betas"]) == {"SPY", "IEF", "rev5"}


# --------------------------------------------------------------------------------- futures
def table(rows):
    frame = pd.DataFrame(rows, columns=["date", "price", "price_contract", "forward",
                                        "forward_contract"])
    return frame.assign(date=pd.to_datetime(frame["date"])).set_index("date")


STOCK = table([("2024-01-08", 100, "A", 200, "B"), ("2024-01-09", 102, "A", 202, "B"),
               ("2024-01-10", 103, "A", 203, "B"),    # no bond price: dropped date, roll here
               ("2024-01-11", 206, "B", 300, "C"), ("2024-01-12", 210, "B", 306, "C"),
               ("2024-01-13", 309, "C", 400, "D"),    # a Saturday: dropped
               ("2024-01-15", 312, "C", 410, "D"), ("2024-01-16", 315, "C", 412, "D")])
BOND = table([("2024-01-08", 50.0, "A", 60.0, "B"), ("2024-01-09", 50.5, "A", 60.0, "X"),
              ("2024-01-11", 61.0, "B", 70.0, "C"), ("2024-01-12", 61.5, "B", 70.0, "C"),
              ("2024-01-13", 61.4, "B", 70.0, "C"), ("2024-01-15", 62.0, "B", 70.0, "C"),
              ("2024-01-16", 62.2, "B", 70.0, "C")])


def test_futures_alignment_dropped_dates_and_rolls():
    days = data.common_weekdays(STOCK, BOND)
    assert [d.day for d in days] == [8, 9, 11, 12, 15, 16]
    s = data.market_table(STOCK, days)
    want = [0.0, 102 / 100 - 1, (103 / 102) * (206 / 203) - 1, 210 / 206 - 1,
            (309 / 306) * (312 / 309) - 1, 315 / 312 - 1]
    assert s["r"].tolist() == pytest.approx(want, abs=1e-15)
    assert s["price"].tolist() == [100, 102, 206, 210, 312, 315]
    assert s["gap_rolls"].tolist() == [0, 0, 1, 0, 0, 0]      # rolled on the dropped 10th
    assert s["roll_to"].dropna().to_dict() == {day("2024-01-12"): 306}
    assert s["unlinkable"].sum() == 0
    b = data.market_table(BOND, days)
    assert b["unlinkable"].tolist() == [0, 0, 1, 0, 0, 0] and b["r"].iloc[2] == 0.0
    assert b["roll_to"].dropna().to_dict() == {day("2024-01-09"): 61.0}  # cost price only
    assert b["r"].iloc[4] == pytest.approx(62.0 / 61.5 - 1, abs=1e-15)


def test_futures_costs_of_orders_and_rolls():
    days = data.common_weekdays(STOCK, BOND)
    tables = [data.market_table(f, days).assign(r=0.0) for f in (STOCK, BOND)]
    specs = [{"multiplier": 10.0, "tick_size": 0.5, "fee": 1.0}] * 2
    assert futures_account.side_cost_points(specs[0]) == pytest.approx(0.6)
    target = np.tile([0.5, -0.5], (6, 1))
    ordered = np.array([True, False, False, False, False, False])
    orders = rule.Orders(ordered, target, np.zeros((6, 2)))
    a = futures_account.country_account(days, np.zeros((6, 2)), tables, specs, orders)
    # day 9: the order fills; the bond also rolls at that close, so the target is the new one
    c1 = 0.5 * 0.6 / 102 + 0.5 * 0.6 / 61.0
    assert a["cost"].iloc[0] == 0 and a["cost"].iloc[1] == pytest.approx(c1, abs=1e-15)
    stock, bond = 0.5 / (1 - c1), -0.5 / (1 - c1)
    c2 = 2 * stock * 0.6 / 206                               # the stock's roll on the dropped day
    assert a["cost"].iloc[2] == pytest.approx(c2, abs=1e-15)
    stock, bond = stock / (1 - c2), bond / (1 - c2)
    c3 = (stock / 210 + stock * (306 / 210) / 306) * 0.6     # roll at the close: same contracts
    assert a["cost"].iloc[3] == pytest.approx(c3, abs=1e-15)
    assert a["stock"].iloc[4] == pytest.approx(stock * 306 / 210 / (1 - c3), abs=1e-12)
    assert np.allclose(a["net"], -a["cost"]) and np.allclose(a["net_2x"], -2 * a["cost"])


def test_account_equals_the_bench_futures_engine():
    files = {m: synthetic.futures_table(m, holidays=0.0).iloc[:700]
             for m in ("FTSE100", "GILT")}
    days = data.common_weekdays(files["FTSE100"], files["GILT"])
    assert len(days) == 700
    tables = [data.market_table(files[m], days) for m in ("FTSE100", "GILT")]
    r = np.column_stack([t["r"].to_numpy() for t in tables])
    assert all(t["gap_rolls"].sum() == 0 and t["roll_to"].notna().sum() > 5 for t in tables)
    wave = np.round(np.sin(np.arange(700) / 17.0), 1)
    orders = rule.band_orders(wave * 1.5, 1.0, r, lag=1)
    assert orders.ordered.sum() > 50
    specs = [{"multiplier": 10.0, "tick_size": 0.5, "fee": 1.7},
             {"multiplier": 1000.0, "tick_size": 0.01, "fee": 2.0}]
    mine = futures_account.country_account(days, r, tables, specs, orders)
    names = ["SYN_S", "SYN_B"]
    contracts, held = {}, {}
    for name, m in zip(names, ("FTSE100", "GILT"), strict=True):
        frame = files[m].assign(carry=np.nan, carry_contract=None)
        contracts[name], held[name] = futures.contracts_from_multiple(frame)
    targets = pd.DataFrame(orders.target[orders.ordered], index=days[orders.ordered],
                           columns=names)
    bench = futures.run_futures(
        contracts, held, targets,
        {n: futures.Spec(s["multiplier"], s["tick_size"], 1, s["fee"])
         for n, s in zip(names, specs, strict=True)},
        rf=pd.Series(0.0, index=days), cash="zero", capital=1e9, whole=False, info=None, lag=1,
        missing="hold")
    for column in ("pre", "cost", "net", "net_2x"):
        assert np.allclose(mine[column], bench.daily[column], atol=1e-12, rtol=0), column


def test_multiplier_and_first_fill():
    n = 400
    r = np.zeros((n, 2))
    r[1:, 0] = 0.01 * (-1.0) ** np.arange(n - 1)
    m = rule.multiplier(r)
    assert np.isnan(m[251]) and np.isfinite(m[252])      # 252 returns: days 1 .. 252
    assert m[252] == pytest.approx(0.10 / (np.sqrt(252) * 0.01 * np.sqrt(252 / 251)))
    days = pd.bdate_range("2000-01-03", periods=n)
    prices = pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=days, columns=["a", "b"])
    parts = rule.futures_parts(prices)
    assert rule.first_fill(parts) == days[253]
    for leg in rule.LEGS:
        o = rule.futures_orders(parts, leg)
        assert not o.ordered[:252].any()
        rows = o.target[o.ordered]
        assert np.allclose(rows[:, 1], -rows[:, 0])


def test_pool_counts_started_countries_only():
    cal = pd.bdate_range("2020-01-06", periods=5)

    def account(days, pre, cost):
        net = (1 + pre) * (1 - cost) - 1
        return pd.DataFrame({"pre": pre, "cost": cost, "net": net,
                             "net_2x": (1 + pre) * (1 - 2 * cost) - 1, "turnover": 1.0,
                             "exposure": 2.0}, index=days)

    a, b = account(cal[:4], 0.01, 0.001), account(cal[2:4], -0.02, 0.0)
    out = futures_account.pool({"A": a, "B": b}, {"A": cal[1], "B": cal[3]}, cal)
    na, nb = 1.01 * 0.999 - 1, -0.02
    assert out["countries"].tolist() == [0, 1, 1, 2, 2]
    assert out["net"].tolist() == pytest.approx([0, na, na, (na + nb) / 2, 0])
    assert ((1 + out["pre"]) * (1 - out["cost"]) - 1 - out["net"]).abs().max() < 1e-15
    double = (a["net_2x"].iloc[3] + b["net_2x"].iloc[1]) / 2
    assert out["net_2x"].iloc[3] == pytest.approx(double, abs=1e-15)
    assert (out["cost"] >= 0).all()


def test_futures_sets_through_the_fetch_and_the_probe():
    with synthetic.sandbox():
        for name, countries in data.SETS.items():
            got = data.fetch_futures(name)(None, day("2024-03-28"))
            markets = [m for pair in countries.values() for m in pair]
            assert got["prices"].columns.tolist() == markets
            days = got["prices"].index
            panel = synthetic_panel(got["prices"].add_prefix("SYN"),
                                    got["rf"], extra=got["extra"])
            assert days.max() <= day("2024-03-28") and (days.day_of_week < 5).all()
            for stock, bond in countries.values():
                px = rule.country_prices(panel, f"SYN{stock}", f"SYN{bond}")
                assert len(px) == len(px.dropna())
            cut = data.fetch_futures(name)(None, day("2015-06-30"))
            assert cut["prices"].index.max() <= day("2015-06-30")
            assert all(t.index.max() <= day("2015-06-30") for t in cut["extra"].values())
