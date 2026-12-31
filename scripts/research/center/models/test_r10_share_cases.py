"""Offering and breakouts on made-up data only; no store is read."""

import numpy as np
import pandas as pd
import pytest
import r10_share_cases as k
import r10_shares as s

BILL = 5e-5


class Small(s.Data):
    """A panel where `behind` larger companies are not on file, so that ranks start there."""

    behind = 1000

    def rank(self, t, cols):
        return super().rank(t, cols) + self.behind


def make(days, ret, price=10.0, usd=1e6, cls=Small, **kw):
    T, n = ret.shape
    row = np.ones((T, n), bool)
    P = s.fake_panel(
        days,
        row,
        np.array(ret, np.float32),
        np.full((T, n), price, np.float32),
        np.full((T, n), usd, np.float32),
    )
    end = {"ended": np.zeros(n, bool), "last": np.full(n, T - 1), "paid": np.full(n, np.nan)}
    return cls(P, **(end | kw))


def bills(D):
    return np.full(len(D.P.days), BILL)


# ---------------------------------------------------------------- one sale
def test_costs_bill_and_loan_of_one_sale_by_hand():
    days = pd.DatetimeIndex(pd.bdate_range("2015-01-01", periods=90))
    ret = np.zeros((90, 1))
    ret[71, 0] = 0.10
    D = make(days, ret, usd=5e6)
    iwm = np.zeros(90)
    iwm[71] = 0.02
    one = k.leg(D, 0, 70, 72, "plan", iwm, bills(D), 0.057)
    side = 0.0011  # 2015, beyond rank 1000, from 2 million dollars a day of 2021
    gap = [(days[71] - days[70]).days, (days[72] - days[71]).days]
    loan = 0.057 / 365 * (gap[0] * 1.0 + gap[1] * 1.1)
    assert one["gross"].sum() == pytest.approx(0.02 - 0.10 - BILL * (1 + 1.02) - loan, abs=1e-7)
    assert one["cost"][0] == pytest.approx(side + 1.3e-4)
    assert one["cost"][-1] == pytest.approx(side * 1.1 + 1.3e-4 * 1.02, abs=1e-7)


def test_exits_stop_ending_and_over_the_counter():
    days = pd.bdate_range("2015-01-01", periods=200)
    ret = np.zeros((200, 3))
    ret[80, 0] = 1.0  # doubled at the close of 80, out at 81
    D = make(days, ret, ended=[False, True, False], last=[199, 90, 199], paid=[0, -0.55, 0])
    D.P.row[91:, 1] = False
    D.P.exch[100:, 2] = 3
    assert k.exit_of(D, 0, 70, 120, 2.0) == (81, "stop")
    assert k.exit_of(D, 0, 70, 10) == (80, "plan")
    assert k.exit_of(D, 0, 80, 120, 2.0) == (199, "open")  # the jump was before the fill
    assert k.exit_of(D, 1, 70, 120) == (91, "paid")
    assert k.exit_of(D, 2, 70, 120) == (100, "otc")
    one = k.leg(D, 1, 70, 91, "paid", np.zeros(200), bills(D), 0.0)
    assert one["gross"].sum() == pytest.approx(0.55 - BILL * 21, abs=1e-6)
    assert one["cost"][-1] == pytest.approx(1.3e-4)  # only the fund is traded


def test_places_are_one_in_a_hundred_each_and_fifty():
    days = pd.bdate_range("2015-01-01", periods=100)
    ret = np.zeros((100, 60))
    ret[72] = -0.10
    D = make(days, ret)
    acc = k.account(D, [(70, j, 71) for j in range(60)], np.zeros(100), np.zeros(100), 10, 0.0)
    assert len(acc["placed"]) == 50 and acc["held"].max() == 50
    assert acc["gross"].sum() == pytest.approx(50 * 0.01 * 0.10)
    assert acc["gains"][0] == pytest.approx(0.10 - acc["cost"].sum() / 0.5)


# ---------------------------------------------------------------- offering
def offering_data(effect: float, seed: int = 3):
    """150 companies; every other week one of them gives the notice and falls 10%, and two without
    a notice fall 10% the same day. With an effect only the first drifts down afterwards."""
    days = pd.bdate_range("2004-01-01", "2010-12-31")
    rng = np.random.default_rng(seed)
    n = 150
    ret = rng.normal(0, 0.012, (len(days), n))
    items = []
    start = days.searchsorted(pd.Timestamp("2004-10-01"))
    cases = []
    for i, t in enumerate(range(start, len(days) - 140, 10)):
        j = i % n
        twins = [(j + 70) % n, (j + 71) % n]
        ret[t, [j, *twins]] = -0.10
        ret[t + 2 : t + 122, j] -= effect
        at = (days[t] + pd.Timedelta(hours=12)).tz_localize("America/New_York").tz_convert("UTC")
        for code in ("1.01", "8.01"):
            items.append((str(j), f"a{i}", code, at, False))
        cases.append((t, j))
    cols = ["cik", "accession_no", "item_code", "accepted_at", "is_amendment"]
    D = make(days, ret, cik=np.arange(n))
    items = pd.DataFrame(items, columns=cols)
    return D, items, ret.mean(axis=1), cases


def offering_run(effect):
    D, items, iwm, _ = offering_data(effect)
    return k.offering_look(D, items, bills(D), iwm, "2005-01-01", ("2005-01-01", "2010-12-31"))


def test_offering_finds_a_planted_effect_and_not_an_empty_one():
    good = offering_run(0.004)
    assert good["tested"]["passed"] and good["tested"]["hurts"] > 0.2
    assert good["beside"]["cases_placed"] > 100 and good["beside"]["comparison_cases"] >= 200
    empty = offering_run(0.0)
    assert not empty["tested"]["passed"]
    double = good["beside"]["double_cost"]["lead_a_year"]
    assert double < good["tested"]["lead_a_year"]


def test_offering_looks_at_nothing_after_the_decision():
    D, items, _, planted = offering_data(0.002)
    notices, every = k.notice_sets(D.P.days, items)
    cases, _ = k.offering_cases(D, notices, "2005-01-01")
    comps, _ = k.offering_comparisons(D, cases, every)
    cut = planted[40][0]
    D2, _, _, _ = offering_data(0.002)
    D2.P.ret[cut + 1 :] = 0.3
    D2.P.price[cut + 1 :] = 0.1
    D2.P.usd[cut + 1 :] = 9e9
    later = items.assign(accepted_at=items.accepted_at.max(), accession_no="z")
    mixed = pd.concat([items[items.accepted_at <= D.P.days[cut].tz_localize("UTC")], later])
    n2, e2 = k.notice_sets(D2.P.days, mixed)
    c2, _ = k.offering_cases(D2, n2, "2005-01-01")
    m2, _ = k.offering_comparisons(D2, [x for x in c2 if x[0] < cut], e2)
    upto = [x for x in cases if x[0] < cut]
    assert upto and [x for x in c2 if x[0] < cut] == upto
    assert m2 == [x for x in comps if x[0] < cut]
    one = k.account(D, upto[:1], bills(D), np.zeros(len(D.P.days)), 120, 0.0)
    D.P.ret[upto[0][2], upto[0][1]] = 0.9
    two = k.account(D, upto[:1], bills(D), np.zeros(len(D.P.days)), 120, 0.0)
    assert np.array_equal(one["gross"], two["gross"])


def test_offering_notice_rules():
    days = pd.bdate_range("2015-01-05", periods=20)
    utc = lambda text: pd.Timestamp(text, tz="America/New_York").tz_convert("UTC")  # noqa: E731
    cols = ["cik", "accession_no", "item_code", "accepted_at", "is_amendment"]
    rows = [
        ("1", "a", "1.01", utc("2015-01-06 15:49"), False),
        ("1", "a", "8.01", utc("2015-01-06 15:49"), False),
        ("2", "b", "1.01", utc("2015-01-06 15:50"), False),
        ("2", "b", "8.01", utc("2015-01-06 15:50"), False),
        ("3", "c", "1.01", utc("2015-01-06 10:00"), False),
        ("3", "c", "8.01", utc("2015-01-06 10:00"), False),
        ("3", "c", "2.02", utc("2015-01-06 10:00"), False),
        ("4", "d", "1.01", utc("2015-01-06 10:00"), True),
        ("4", "d", "8.01", utc("2015-01-06 10:00"), True),
    ]
    notices, every = k.notice_sets(days, pd.DataFrame(rows, columns=cols))
    assert notices.values.tolist() == [[1, 1], [2, 2]]
    assert set(every) == {1, 2, 3, 4}


def test_offering_one_case_a_company_in_252_sessions():
    days = pd.bdate_range("2004-01-01", "2007-12-31")
    ret = np.zeros((len(days), 3))
    t = [300, 400, 560]
    ret[t, 0] = -0.2
    D = make(days, ret, cik=np.arange(3))
    notices = pd.DataFrame({"cik": 0, "t": t})
    cases, why = k.offering_cases(D, notices, "2004-01-01")
    assert [x[0] for x in cases] == [300, 560] and why["silenced"] == 1
    D.P.member[:, 0] = True
    D.__dict__.pop("_offer")
    assert not k.offering_cases(D, notices, "2004-01-01")[0]


# ---------------------------------------------------------------- breakouts
CYCLE = 110


def saw_tooth(days: int, n: int, effect: float, seed: int = 7):
    """`n` shares that swing under one level and break out every 110 sessions, then fall by `effect`
    a day for the holding time; 20 more that only wander."""
    rng = np.random.default_rng(seed)
    close = np.zeros((days, n + 20))
    volume = np.full((days, n + 20), 1e6)
    for j in range(n + 20):
        shift = (7 * j) % CYCLE
        base = 100 * np.cumprod(1 + rng.normal(0, 0.0005, days))
        for d in range(days):
            p = (d + shift) % CYCLE
            swing = 100 + 4 * np.sin(2 * np.pi * p / 12)
            if j >= n:
                close[d, j] = base[d]
            elif p < 70:
                close[d, j] = swing
            elif p == 70:
                close[d, j] = 108.0
                volume[d, j] = 4e6
            elif p < 90:
                steps = min(max(p - 71, 0), 11)
                drop = (1 - effect) ** steps
                close[d, j] = 108.0 * drop * (1 + rng.normal(0, 0.004))
            else:
                last = 108.0 * (1 - effect) ** 11
                close[d, j] = last + (100 - last) * (p - 89) / (CYCLE - 89)
    opened = np.vstack([close[:1], close[:-1]])
    high = np.maximum(opened, close) * 1.004
    low = np.minimum(opened, close) * 0.996
    return [opened, high, low, close, volume]


def breakout_data(effect: float):
    days = pd.bdate_range("2000-01-03", "2003-12-31")
    bars = saw_tooth(len(days), 40, effect)
    close = bars[3]
    ret = np.vstack([np.zeros((1, close.shape[1])), close[1:] / close[:-1] - 1])
    D = make(days, ret, price=50.0)
    D.behind = 600
    cls = k.class_matrix(D)
    signal, crossed = k.breakout_flags(D, cls, lambda cols: [x[:, cols] for x in bars], block=25)
    iwm = np.random.default_rng(1).normal(0, 0.002, len(days))
    return D, bars, cls, signal, crossed, iwm


def breakout_run(effect):
    D, _, cls, signal, crossed, iwm = breakout_data(effect)
    span = ("2000-06-01", "2003-12-31")
    return k.breakouts_look(D, cls, signal, crossed, bills(D), iwm, span=span)


def test_breakouts_find_a_planted_effect_and_not_an_empty_one():
    good = breakout_run(0.01)
    assert good["tested"]["passed"] and good["beside"]["cases_placed"] > 100
    assert good["tested"]["hurts"] > 0.03
    assert not breakout_run(0.0)["tested"]["passed"]


def test_breakouts_look_at_nothing_after_the_decision():
    D, bars, cls, signal, crossed, _ = breakout_data(0.01)
    assert signal.sum() > 100 and not (signal & ~cls).any()
    cut = 600
    changed = [x.copy() for x in bars]
    for x in changed:
        x[cut + 1 :] = x[cut + 1 :][::-1] * 1.7
    again, other = k.breakout_flags(D, cls, lambda cols: [x[:, cols] for x in changed])
    assert np.array_equal(again[: cut + 1], signal[: cut + 1])
    assert np.array_equal(other[: cut + 1], crossed[: cut + 1])
    cases, _ = k.breakout_cases(D, signal, last="2003-12-31")
    comps, _ = k.breakout_comparisons(D, cases, cls, signal, crossed)
    assert comps and all(not crossed[t, j] and not signal[t, j] for t, j, _ in comps)
    t, j, f = cases[0]
    one = k.account(D, cases[:1], bills(D), np.zeros(len(D.P.days)), 10, 0.0029)
    D.P.ret[f, j] = -0.9
    two = k.account(D, cases[:1], bills(D), np.zeros(len(D.P.days)), 10, 0.0029)
    assert np.array_equal(one["gross"], two["gross"])


def test_breakouts_are_silent_for_ten_sessions_and_stay_inside_the_data():
    D, _, _, signal, _, _ = breakout_data(0.01)
    for j in range(signal.shape[1]):
        at = np.flatnonzero(signal[:, j])
        assert not len(at) or len(at) == 1 or np.diff(at).min() > 10
    last = np.zeros_like(signal)
    last[-5, 0] = True
    cases, why = k.breakout_cases(D, last, last="2003-12-31")
    assert not cases and why["exit_after_the_last_day"] == 1


def test_counts_of_the_cases_hold_no_return():
    D, items, _, _ = offering_data(0.002)
    out = k.offering_count(D, items, "2005-01-01", ("2005-01-01", "2010-12-31"))
    assert out["months_with_position"] > 60 and not set(out) & {"gains", "mean_case"}
    D, _, cls, signal, crossed, _ = breakout_data(0.01)
    out = k.breakouts_count(D, cls, signal, crossed, span=("2000-06-01", "2003-12-31"))
    assert out["months_with_position"] > 30 and out["comparison_cases"] > 100
