"""The frozen rule on toy data; every expected date and number is worked out by hand."""

from datetime import date

import numpy as np
import pandas as pd
import pytest
from bench import engine, guard, probes
from bench.engine import Costs, RunInfo

from quantdesk.feeds import calendar as exchange
from tests_tsy_eom import PARAMS, replication, rule, run_probe

from .conftest import PREREG, levels, sessions, toy_fetch, toy_panel, toy_returns

COSTS = Costs(bps={"IEF": 5, "TLT": 2})
INFO = RunInfo(team="T1", candidate="tsy_eom", hypothesis_id="H1", purpose="dev", params={})
D = pd.Timestamp

# (buy row, sale row) by hand for October 2010 to January 2011.
# Sessions at the month ends (Thanksgiving 25 Nov, Christmas observed 24 Dec, MLK 17 Jan):
#   Oct  21 22 25 26 27 28 29          tau = 29
#   Nov  19 22 23 24 26 29 30          tau = 30
#   Dec  22 23 27 28 29 30 31          tau = 31
#   Jan  21 24 25 26 27 28 31          tau = 31
ROWS = {
    2: [("2010-10-26", "2010-10-28"), ("2010-11-24", "2010-11-29"),
        ("2010-12-28", "2010-12-30"), ("2011-01-26", "2011-01-28")],
    3: [("2010-10-25", "2010-10-28"), ("2010-11-23", "2010-11-29"),
        ("2010-12-27", "2010-12-30"), ("2011-01-25", "2011-01-28")],
    4: [("2010-10-22", "2010-10-28"), ("2010-11-22", "2010-11-29"),
        ("2010-12-23", "2010-12-30"), ("2011-01-24", "2011-01-28")],
    5: [("2010-10-21", "2010-10-28"), ("2010-11-19", "2010-11-29"),
        ("2010-12-22", "2010-12-30"), ("2011-01-21", "2011-01-28")],
}


def check_rows(panel, k, etf, weight):
    book = rule.signal(panel, k, etf)
    assert list(book.columns) == ["IEF", "TLT"]
    want = [D(x) for pair in ROWS[k] for x in pair]
    assert list(book.index) == want
    other = "TLT" if etf == "IEF" else "IEF"
    assert (book[other] == 0).all()
    assert list(book[etf]) == [weight, 0.0] * 4


@pytest.mark.parametrize("k", [2, 3, 4, 5])
@pytest.mark.parametrize(("etf", "weight"), [("IEF", 1.0), ("TLT", 0.5)])
def test_rows_are_dated_one_session_before_the_fills(k, etf, weight):
    check_rows(toy_panel("2010-10-01", "2011-01-31"), k, etf, weight)


EARNED = {  # the k sessions whose return the cell earns, by hand
    (2, "2010-11"): ["2010-11-29", "2010-11-30"],
    (3, "2010-11"): ["2010-11-26", "2010-11-29", "2010-11-30"],
    (5, "2010-12"): ["2010-12-27", "2010-12-28", "2010-12-29", "2010-12-30", "2010-12-31"],
    (4, "2011-01"): ["2011-01-26", "2011-01-27", "2011-01-28", "2011-01-31"],
}


def check_earned(k, month):
    panel = toy_panel("2010-10-01", "2011-01-31")
    result = engine.run_weights(panel, rule.signal(panel, k, "IEF"), COSTS, cash="tbill",
                                info=INFO)
    held = result.held["IEF"]
    days = held[(held.index.strftime("%Y-%m") == month) & (held > 0)].index
    assert list(days) == [D(x) for x in EARNED[(k, month)]]


@pytest.mark.parametrize(("k", "month"), sorted(EARNED))
def test_exactly_k_daily_returns_are_earned(k, month):
    check_earned(k, month)


@pytest.mark.parametrize("shift", [-1, 1])
def test_mutation_a_window_shifted_by_one_day_fails(monkeypatch, shift):
    original = rule.order_positions
    monkeypatch.setattr(rule, "order_positions",
                        lambda tau, k: tuple(p + shift for p in original(tau, k)))
    panel = toy_panel("2010-10-01", "2011-01-31")
    with pytest.raises(AssertionError):
        check_rows(panel, 3, "IEF", 1.0)
    with pytest.raises(AssertionError):
        check_earned(3, "2010-11")


def test_ief_cell_by_hand_two_costs_and_bills_outside():
    """k=2, December 2010: buy at the close of the 29th, sell at the close of the 31st.
    Returns of the 30th and 31st are 30 and 31 bp; 5 bp a side on weight 1; rf 1 bp a session."""
    panel = toy_panel("2010-10-01", "2010-12-31")
    result = engine.run_weights(panel, rule.signal(panel, 2, "IEF"), COSTS, cash="tbill",
                                info=INFO)
    net = result.daily["net"]
    rf = 0.0001
    assert net["2010-12-28"] == pytest.approx(rf, abs=1e-15)
    assert net["2010-12-29"] == pytest.approx((1 + rf) * (1 - 0.0005) - 1, abs=1e-15)
    assert net["2010-12-30"] == pytest.approx(0.0030, abs=1e-12)
    assert net["2010-12-31"] == pytest.approx(1.0031 * (1 - 0.0005) - 1, abs=1e-12)
    # 3 windows (Oct, Nov, Dec), 2 sides each, weight 1
    assert result.daily["turnover"].sum() == pytest.approx(6.0, abs=1e-12)
    assert result.daily["cost"].sum() == pytest.approx(6 * 0.0005, abs=1e-12)
    assert result.daily["financing"].abs().max() == 0


def test_tlt_cell_by_hand_half_in_bills():
    """k=2, December 2010, TLT at weight 0.5 and 2 bp: the other half earns rf, the weight drifts
    and is not rebalanced, the sale trades the drifted weight."""
    panel = toy_panel("2010-10-01", "2010-12-31")
    result = engine.run_weights(panel, rule.signal(panel, 2, "TLT"), COSTS, cash="tbill",
                                info=INFO)
    net, rf = result.daily["net"], 0.0001
    r30, r31 = -30 / 20_000 + 0.0001, -31 / 20_000 + 0.0001
    assert net["2010-12-29"] == pytest.approx((1 + rf) * (1 - 0.5 * 0.0002) - 1, abs=1e-15)
    pre30 = 0.5 * r30 + 0.5 * rf
    assert net["2010-12-30"] == pytest.approx(pre30, abs=1e-12)
    w31 = 0.5 * (1 + r30) / (1 + pre30)
    pre31 = w31 * r31 + (1 - w31) * rf
    sold = w31 * (1 + r31) / (1 + pre31)
    assert net["2010-12-31"] == pytest.approx((1 + pre31) * (1 - sold * 0.0002) - 1, abs=1e-12)
    outside = result.held["TLT"].loc["2010-11-10":"2010-11-18"]
    assert (outside == 0).all()
    assert net.loc["2010-11-10":"2010-11-18"].to_numpy() == pytest.approx(rf, abs=1e-15)


def month_rows(panel, k, month):
    book = rule.signal(panel, k, "IEF")
    return [str(x.date()) for x in book.index[book.index.strftime("%Y-%m") == month]]


def test_memorial_day_good_friday_and_christmas():
    may = toy_panel("2010-04-01", "2010-06-30")
    # May 2010 ends 20 21 24 25 26 27 28 (31 is Memorial Day): tau = 28, tau-3 = 25
    assert month_rows(may, 2, "2010-05") == ["2010-05-25", "2010-05-27"]
    assert month_rows(may, 5, "2010-05") == ["2010-05-20", "2010-05-27"]
    march = toy_panel("2013-02-01", "2013-04-30")
    # March 2013 ends 20 21 22 25 26 27 28 (29 is Good Friday): tau = 28
    assert month_rows(march, 2, "2013-03") == ["2013-03-25", "2013-03-27"]
    december = toy_panel("2010-10-01", "2010-12-31")
    # tau-5 lies before the Christmas holiday of 24 December
    assert month_rows(december, 5, "2010-12") == ["2010-12-22", "2010-12-30"]


def test_file_that_ends_mid_month_does_not_sell_at_its_end():
    early = toy_panel("2010-10-01", "2010-12-17")
    for k in (2, 3, 4, 5):
        assert month_rows(early, k, "2010-12") == []  # tau is 31 December, not the 17th
    late = toy_panel("2010-10-01", "2010-12-27")
    assert month_rows(late, 2, "2010-12") == []                     # buy row is the 28th
    assert month_rows(late, 3, "2010-12") == ["2010-12-27"]          # buy row on the last day
    assert month_rows(late, 5, "2010-12") == ["2010-12-22"]          # no sale row
    result = engine.run_weights(late, rule.signal(late, 5, "IEF"), COSTS, cash="tbill", info=INFO)
    assert result.held["IEF"]["2010-12-27"] == pytest.approx(1.0)
    assert result.daily["turnover"]["2010-12-27"] == 0
    unfilled = engine.run_weights(late, rule.signal(late, 3, "IEF"), COSTS, cash="tbill",
                                  info=INFO)
    assert unfilled.diagnostics["n_unfilled"] == 1


def test_locked_end_2026_12_18_knows_that_december_ends_on_the_31st():
    days = sessions("2026-09-01", "2026-12-18")
    for k in (2, 3, 4, 5):
        rows = rule.order_rows(days, k)
        dates = [days[p] for p, _ in rows]
        assert not [d for d in dates if d.month == 12]
        # November 2026 ends 19 20 23 24 25 27 30 (26 is Thanksgiving)
        buy_row = {2: "2026-11-24", 3: "2026-11-23", 4: "2026-11-20", 5: "2026-11-19"}[k]
        assert dates[-2:] == [D(buy_row), D("2026-11-27")]
    december = [w for w in rule.fills(days, 2) if w[0] == "2026-12"][0]
    opened = rule.open_sessions(days)
    assert opened[december[2]] == D("2026-12-31") and opened[december[1]] == D("2026-12-29")


def test_data_that_start_inside_a_window_skip_the_whole_month():
    with_row = sessions("2010-10-26", "2010-11-30")  # the buy row of k=2 is the first day
    assert [str(with_row[p].date()) for p, _ in rule.order_rows(with_row, 2)][:2] == [
        "2010-10-26", "2010-10-28"]
    without = sessions("2010-10-27", "2010-11-30")  # no buy row: no sale row either
    assert str(without[rule.order_rows(without, 2)[0][0]].date()) == "2010-11-24"


def test_calendar_must_be_the_spy_sessions():
    days = sessions("2010-10-01", "2010-12-31")
    prices = levels(toy_returns(days)).drop(pd.Timestamp("2010-11-10"))
    panel = guard.dev_panel("tsy_eom", toy_fetch(prices, spy_days=days))
    with pytest.raises(ValueError, match="not the SPY sessions"):
        rule.signal(panel, 2, "IEF")


def test_window_days_and_labels():
    days = sessions("2010-12-01", "2010-12-31")
    inside = rule.window_days(days, 2)
    assert list(days[inside]) == [D("2010-12-30"), D("2010-12-31")]
    labels = rule.window_labels(days, 2, days[0], days[-1])
    assert list(labels.dropna().index) == [D("2010-12-29"), D("2010-12-30"), D("2010-12-31")]
    # a window that is not wholly inside first..last gets no label
    assert rule.window_labels(days, 2, D("2010-12-30"), days[-1]).isna().all()


def test_constants_in_the_yaml_are_the_frozen_text():
    from bench import prereg

    pre, _ = prereg.require_frozen("tsy_eom")
    body = " ".join((PREREG / "tsy_eom.md").read_text().split())
    assert "IEF cells 1.00" in pre.sizing and "TLT cells 0.50" in pre.sizing
    assert "Weight at entry 1.00 (IEF) or 0.50 (TLT" in body
    assert PARAMS["weights"] == {"IEF": 1.00, "TLT": 0.50} == rule.WEIGHT
    assert pre.grid == {"k": [2, 3, 4, 5], "etf": ["IEF", "TLT"]}
    rep = PARAMS["replication"]
    assert rep["k"] == pre.grid["k"] and "k = 2, 3, 4, 5 averaged" in body
    assert "weight 0.10 / (`sd_252` x sqrt(252))" in body
    assert (rep["target_vol"], rep["vol_days"], rep["year_days"]) == (0.10, 252, 252)
    assert "gap above 5 calendar days" in body and rep["max_gap_days"] == 5
    assert "t below 1.5" in pre.falsified_if[0] and rep["falsifier_t"] == 1.5
    assert "2 bp" in body and PARAMS["sensitivity_ief_bps"] == 2
    assert "100,000 USD" in body and PARAMS["whole_shares_capital"] == 100_000
    assert replication.K_VALUES == (2, 3, 4, 5) and replication.FALSIFIER_T == 1.5


# ----------------------------------------------- C8: planned calendar, unplanned closures
SANDY = pd.DatetimeIndex(["2012-10-29", "2012-10-30"])


def sandy_days() -> pd.DatetimeIndex:
    return sessions("2012-08-01", "2012-12-31").difference(SANDY)


def closed_panel(days):
    return guard.dev_panel("tsy_eom", toy_fetch(levels(toy_returns(days))))


def held_days(panel, k, month):
    result = engine.run_weights(panel, rule.signal(panel, k, "IEF"), COSTS, cash="tbill",
                                info=INFO)
    held = result.held["IEF"]
    days = held[(held.index.strftime("%Y-%m") == month) & (held > 0)].index
    return [str(x.date()) for x in days]


# October 2012 by hand. Planned: 22 23 24 25 26 29 30 31, tau = 31. Closed: 29, 30.
SANDY_ROWS = {2: [], 3: ["2012-10-25", "2012-10-26"], 4: ["2012-10-24", "2012-10-26"],
              5: ["2012-10-23", "2012-10-26"]}
SANDY_HELD = {2: [], 3: ["2012-10-31"], 4: ["2012-10-26", "2012-10-31"],
              5: ["2012-10-25", "2012-10-26", "2012-10-31"]}


@pytest.mark.parametrize("k", [2, 3, 4, 5])
def test_october_2012_follows_the_planned_calendar(k):
    panel = closed_panel(sandy_days())
    assert month_rows(panel, k, "2012-10") == SANDY_ROWS[k]
    assert held_days(panel, k, "2012-10") == SANDY_HELD[k]
    inside = rule.window_days(panel.prices.index, k)
    october = inside[inside.index.strftime("%Y-%m") == "2012-10"]
    assert [str(x.date()) for x in october[october].index] == SANDY_HELD[k]
    # the months around it trade as usual
    assert len(month_rows(panel, k, "2012-09")) == 2 == len(month_rows(panel, k, "2012-11"))


def test_union_window_of_october_2012_starts_at_the_first_buy():
    days = sandy_days()
    labels = rule.window_labels(days, 5, days[0], days[-1])
    october = labels[labels == "2012-10"].index
    assert [str(x.date()) for x in october] == ["2012-10-24", "2012-10-25", "2012-10-26",
                                                "2012-10-31"]


def test_a_closed_buy_day_fills_at_the_next_open_close():
    days = sessions("2010-10-01", "2010-12-31").drop(D("2010-11-24"))  # planned tau-3
    panel = closed_panel(days)
    assert month_rows(panel, 3, "2010-11") == ["2010-11-23", "2010-11-29"]  # buys on the 26th
    assert held_days(panel, 3, "2010-11") == ["2010-11-29", "2010-11-30"]


def test_a_closed_month_end_sells_at_the_next_open_close_and_is_listed():
    days = sessions("2010-10-01", "2010-12-31").drop(D("2010-11-30"))
    panel = closed_panel(days)
    assert month_rows(panel, 2, "2010-11") == ["2010-11-24", "2010-11-29"]
    opened = rule.open_sessions(days)
    november = [f for f in rule.fills(days, 2) if f[0] == "2010-11"][0]
    assert opened[november[1]] == D("2010-11-26") and opened[november[2]] == D("2010-12-01")
    assert run_probe.closed_month_ends(days) == ["2010-11-30"]
    assert run_probe.closed_month_ends(sessions("2010-10-01", "2010-12-31")) == []


def test_planned_and_realised_fill_days_differ_in_october_2012_only():
    def row(k, planned, realised):
        return {"month": "2012-10", "k": k, "planned_calendar": planned,
                "realised_sessions": realised}

    got = run_probe.calendar_differences(sandy_days(), [2, 3, 4, 5], "2012-08", "2012-12")
    assert got == [row(2, "no trade", ["2012-10-25", "2012-10-31"]),
                   row(3, ["2012-10-26", "2012-10-31"], ["2012-10-24", "2012-10-31"]),
                   row(4, ["2012-10-25", "2012-10-31"], ["2012-10-23", "2012-10-31"]),
                   row(5, ["2012-10-24", "2012-10-31"], ["2012-10-22", "2012-10-31"])]


def test_rows_from_data_ending_at_t_are_the_full_data_rows():
    """Every order filled by the close of t is the same on every date t. The one row that can
    differ is the order dated on the last open day before an unannounced closure: on 26 October
    2012 nobody could know that the 29th would have no session."""
    out = run_probe.truncation_check(sandy_days(), [2, 3, 4, 5])
    for k in "2345":
        assert out[k] == {"filled_by_t": [], "order_dated_t": ["2012-10-26"]}
    normal = run_probe.truncation_check(sessions("2010-10-01", "2011-01-31"), [2, 3, 4, 5])
    assert all(v == {"filled_by_t": [], "order_dated_t": []} for v in normal.values())


def test_the_june_holiday_before_2022_moves_no_fill(monkeypatch):
    """calendar.py closes the market for 19 June in every year; before 2022 it was open."""
    original = exchange.holidays

    def open_in_june(mic, year):
        june = {exchange._observed(date(year, 6, 19))}
        return original(mic, year) - june if year < 2022 else original(mic, year)

    with monkeypatch.context() as patch:
        patch.setattr(exchange, "holidays", open_in_june)
        real = rule.planned_sessions(D("2001-12-31"), D("2021-12-31"))
        right = {k: run_probe.planned_fills(real, k) for k in (2, 3, 4, 5)}
    as_is = {k: run_probe.planned_fills(real, k) for k in (2, 3, 4, 5)}
    assert len(real.difference(rule.planned_sessions(D("2001-12-31"), D("2021-12-31")))) == 20
    assert right == as_is


def _leaky(panel, k, etf):
    """A deliberately wrong rule: the weight depends on the next day's price."""
    book = rule.signal(panel, k, etf)
    ahead = panel.prices[etf].pct_change(fill_method=None).shift(-1).reindex(book.index)
    return book.mul(np.where(ahead.fillna(0.0) >= 0, 1.0, 0.5), axis=0)


def _random_panel():
    days = sessions("2006-01-02", "2008-12-31")
    rng = np.random.default_rng(1)
    returns = pd.DataFrame(rng.normal(0, 0.005, (len(days), 2)), index=days,
                           columns=["IEF", "TLT"])
    return guard.dev_panel("tsy_eom", toy_fetch(levels(returns)))


def test_probe_passes_the_rule_and_flags_a_leaky_one():
    panel = _random_panel()
    honest = probes.lookahead(rule.signal, panel, {"k": 3, "etf": "TLT"})
    assert honest.passed and not honest.reacts and not honest.errors
    wrong = probes.lookahead(_leaky, panel, {"k": 3, "etf": "TLT"})
    assert not wrong.passed
