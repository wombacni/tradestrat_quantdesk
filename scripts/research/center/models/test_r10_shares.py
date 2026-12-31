"""Thin, industry, cheap and the shared parts on made-up data only; no store is read."""

import numpy as np
import pandas as pd
import pytest
import r10_shares as s

BILL = 5e-5


def make(days, ret, usd=5e5, price=10.0, **kw):
    """A panel where every line has a price on every day."""
    T, n = ret.shape
    row = np.ones((T, n), bool)
    ret = np.array(ret, np.float32)
    P = s.fake_panel(
        days,
        row,
        ret,
        np.full((T, n), price, np.float32),
        np.broadcast_to(np.asarray(usd, np.float32), (T, n)).copy(),
    )
    end = {
        "ended": np.zeros(n, bool),
        "last": np.full(n, T - 1),
        "paid": np.full(n, np.nan),
    }
    return s.Data(P, **(end | kw))


def bills(days):
    return np.full(len(days), BILL)


# ---------------------------------------------------------------- the book
def test_book_costs_and_bill_by_hand():
    days = pd.bdate_range("2012-01-02", periods=80)
    ret = np.zeros((80, 2))
    ret[72, 0] = 0.10
    D = make(days, ret, usd=1e9)
    # ranks 1 and 1 (a tie), 2012, large: 3 bp a side
    a = s.simulate(D, [s.rebalance(70, [0, 1], 0.5)])
    assert a["cost"][71] == pytest.approx(1.0 * 3e-4)
    assert a["gain"][72] == pytest.approx(0.05)
    assert a["long"][72] == pytest.approx(1.0) and a["long"][73] == pytest.approx(1.05)
    assert a["cost"][-1] == pytest.approx(1.05 * 3e-4)
    lead = a["gain"] - bills(days) * a["long"]
    assert lead.sum() == pytest.approx(0.05 - BILL * (1.0 + 1.05 * 7), abs=1e-7)


def test_renewal_trades_only_the_difference_and_new_shares_get_the_mean():
    days = pd.bdate_range("2012-01-02", periods=90)
    ret = np.zeros((90, 3))
    ret[72, 0] = 0.20
    D = make(days, ret, usd=1e9)
    a = s.simulate(D, [s.rebalance(70, [0, 1], 0.5), s.rebalance(75, [0, 2])])
    # kept share 0.6 stays, share 1 (0.5) goes, share 2 comes in at the mean of the kept: 0.6
    assert a["cost"][76] == pytest.approx((0.5 + 0.6) * 3e-4)
    assert a["long"][77] == pytest.approx(1.2)
    b = s.simulate(D, [s.rebalance(70, [0, 1], 0.5), s.rebalance(75, [0, 1], 0.5)])
    assert b["cost"][76] == pytest.approx((0.1 + 0.0) * 3e-4, rel=1e-4)


def test_ending_is_paid_without_cost_and_over_the_counter_is_sold():
    days = pd.bdate_range("2012-01-02", periods=90)
    ret = np.zeros((90, 2))
    D = make(days, ret, usd=1e9, ended=[True, False], last=[72, 89], paid=[-0.55, np.nan])
    D.P.row[73:, 0] = False
    D.P.exch[74:, 1] = 3
    a = s.simulate(D, [s.rebalance(70, [0, 1], 0.5)])
    assert a["gain"][73] == pytest.approx(-0.275)
    assert a["cost"][73] == 0 and a["count"][73] == 1
    assert a["cost"][74] > 0 and a["count"][74] == 0
    assert a["cost"][-1] == 0


def test_a_marked_purchase_moves_on_and_is_dropped_after_three_days():
    days = pd.bdate_range("2012-01-02", periods=90)
    D = make(days, np.zeros((90, 2)), usd=1e9)
    D.P.mark[71:73, 0] = s.w.JUMP
    D.P.mark[71:75, 1] = s.w.HUGE
    a = s.simulate(D, [s.rebalance(70, [0, 1], 0.5)])
    assert a["count"][72] == 0 and a["count"][73] == 1 and a["dropped"] == 1


def test_hedge_comes_off_every_month_with_a_position():
    days = pd.bdate_range("2012-01-02", "2012-12-31")
    zero = np.zeros(len(days))
    held = (days >= "2012-02-01").astype(float)
    span = ("2012-01-01", "2012-12-31")
    out = s.summary(
        days, zero, zero, zero, held, span, kind="L", marked=False, hurts=0.0, hedge=s.HEDGE
    )
    assert sum(out["beside"]["lead_by_year"].values()) == pytest.approx(-11 * 1.3e-4)
    assert out["beside"]["double_cost"]["lead_a_year"] == pytest.approx(-22 * 1.3e-4)


def test_a_renewal_belongs_to_the_year_it_begins():
    days = pd.bdate_range("2012-12-28", "2014-03-31")
    fills = [days.get_loc("2013-01-02"), days.get_loc("2014-01-02")]
    one = np.zeros(len(days))
    sim = {"gain": one.copy(), "long": one.copy(), "cost": one.copy()}
    sim["gain"][fills[1]] = 0.10  # the last day of the first holding
    sim["cost"][fills] = 0.01, 0.02
    sim["cost"][-1] = 0.005
    D = make(days, np.zeros((len(days), 1)))
    y = s.yearly(D, sim, np.zeros(len(days)), fills)
    assert y.tolist() == pytest.approx([0.09, -0.025])
    assert y.index.year.tolist() == [2013, 2014]


# ---------------------------------------------------------------- thin
def thin_data(effect: float, seed: int = 4):
    days = pd.bdate_range("2008-01-01", "2013-06-28")
    rng = np.random.default_rng(seed)
    n = 96
    drift = np.linspace(-1, 1, n) * effect
    ret = drift + rng.normal(0, 0.015, (len(days), n))
    iwm = ret.mean(axis=1)
    return make(days, ret), iwm


THIN_SPAN = ("2012-01-01", "2013-06-28")


def thin_run(D, iwm):
    return s.thin_look(D, bills(D.P.days), iwm, "2011-12-01", "2013-05-31", THIN_SPAN)


def test_thin_finds_a_planted_effect_and_not_an_empty_one():
    good = thin_run(*thin_data(0.0025))
    assert good["tested"]["passed"] and good["tested"]["lead_a_year"] > 0.1
    empty = thin_run(*thin_data(0.0))
    assert not empty["tested"]["passed"]
    assert good["beside"]["double_cost"]["lead_a_year"] < good["tested"]["lead_a_year"]


def test_thin_looks_at_nothing_after_the_decision():
    D, _ = thin_data(0.001)
    ts = s.decisions(D, "2011-12-01", "2012-08-31")
    book, whole, _ = s.thin_select(D, ts)
    later, _ = thin_data(0.001, seed=9)
    cut = ts[-1] + 1
    D.P.ret[cut:] = later.P.ret[cut:]
    D.P.usd[cut:] = 9e9
    D.P.price[cut:] = 0.5
    again, other, _ = s.thin_select(D, ts)
    for a, b in zip(book + whole, again + other, strict=True):
        assert a["f"] == b["f"] and np.array_equal(a["names"], b["names"])


def test_thin_jump_on_the_fill_day_earns_nothing_and_january_evens_out():
    D, _ = thin_data(0.001)
    ts = s.decisions(D, "2011-12-01", "2013-01-31")
    book, _, _ = s.thin_select(D, ts)
    D.P.ret[book[0]["f"]] = 2.0
    a = s.simulate(D, book)
    assert a["gain"][book[0]["f"]] == 0
    assert book[0]["w"] == pytest.approx(1 / len(book[0]["names"]))
    assert [r["w"] is not None for r in book] == [True] + [False] * 11 + [True, False]
    n = [len(r["names"]) for r in book]
    assert min(n) >= 16 and len(set(book[0]["names"]) - set(book[1]["names"])) < 16


# ---------------------------------------------------------------- industry
CODES = sorted(s.FRENCH.values())


def industry_data(effect: float, seed: int = 2):
    days = pd.bdate_range("2011-01-03", "2014-12-31")
    rng = np.random.default_rng(seed)
    drift = np.where(np.arange(48) < 5, effect, 0.0)
    months = pd.period_range("2010-01", "2014-12", freq="M")
    F = pd.DataFrame(
        drift * 21 + rng.normal(0, 0.01 if effect else 0.05, (len(months), 48)),
        months,
        CODES,
    )
    industry = np.repeat(CODES, 4).astype(object)
    ret = np.repeat(drift, 4) + rng.normal(0, 0.012, (len(days), 192))
    usd = np.tile([4e8, 3e8, 2e8, 1e8], 48)
    return make(days, ret, usd=usd, industry=industry), F, ret.mean(axis=1)


def industry_run(D, F, spy):
    return s.industry_look(
        D, F, bills(D.P.days), spy, "2011-12-01", "2014-10-31", ("2012-01-01", "2014-12-31")
    )


def test_industry_finds_a_planted_effect_and_not_an_empty_one():
    good = industry_run(*industry_data(0.0012))
    assert good["tested"]["passed"] and good["beside"]["purchases"] >= 15
    assert not industry_run(*industry_data(0.0))["tested"]["passed"]


def test_industry_picks_by_published_months_and_dollars_only():
    D, F, _ = industry_data(0.0012)
    ts = s.decisions(D, "2012-01-01", "2012-06-30")
    book, rival = s.industry_select(D, F, ts)
    assert len(book[0]["names"]) == 15 and len(rival[0]["names"]) == 144
    assert book[0]["w"] == pytest.approx(1 / 15)
    assert not np.isin(np.arange(3, 192, 4), rival[0]["names"]).any()  # the fourth by dollars
    month = D.P.days[ts[-1]].to_period("M")
    F2 = F.copy()
    F2.loc[F2.index > month] = -0.9
    D.P.ret[ts[-1] + 1 :] = 0.5
    D.P.usd[ts[-1] + 1 :] = 1.0
    again, _ = s.industry_select(D, F2, ts)
    assert all(np.array_equal(a["names"], b["names"]) for a, b in zip(book, again, strict=True))


def test_best_industries_by_hand():
    months = pd.period_range("2000-01", "2000-12", freq="M")
    F = pd.DataFrame(0.0, months, list("abcdefg"))
    for i, k in enumerate("edcba"):
        F[k] = 0.01 * (i + 1)
    assert s.best_industries(F, months[-1], 5) == list("abcde")


# ---------------------------------------------------------------- cheap
def cheap_data(effect: float, seed: int = 5):
    days = pd.bdate_range("2011-01-03", "2021-12-31")
    rng = np.random.default_rng(seed)
    n = 120
    good = np.arange(n) < 60
    # a market with good and bad years, so that nine yearly figures can tell its part from the rest
    market = np.array([0.0012, -0.0008, 0.0, 0.001, -0.001])[days.year % 5]
    market = market + rng.normal(0, 0.008, len(days))
    ret = np.where(good, effect, 0.0) + market[:, None] + rng.normal(0, 0.008, (len(days), n))
    D = make(days, ret, usd=1e8, cik=np.arange(n))
    at = [pd.Timestamp(f"{y}-03-01 09:00") for y in range(2011, 2022)]
    annual = pd.DataFrame(
        [
            {"cik": i, "accepted": a, "sales": 1e9, "eps": 2.0 if good[i] else 1.0, "before": 1.5}
            for a in at
            for i in range(n)
        ]
    )
    shares = annual[["cik", "accepted"]].assign(shares=1e8)
    return D, annual, shares, ret.mean(axis=1)


def ones(pairs):
    return np.ones(len(pairs))


def cheap_run(D, annual, shares, spy):
    return s.cheap_look(D, annual, shares, ones, bills(D.P.days), spy)


def test_cheap_finds_a_planted_effect_and_not_an_empty_one():
    good = cheap_run(*cheap_data(0.001))
    assert good["tested"]["periods"] == 9 and good["tested"]["passed"]
    assert good["tested"]["years"] == 9 and len(good["beside"]["lead_by_year"]) == 9
    assert not cheap_run(*cheap_data(0.0))["tested"]["passed"]


def test_cheap_uses_only_what_was_accepted_before_the_close():
    D, annual, shares, _ = cheap_data(0.001)
    ts = s.year_ends(D, "2012-12-01", "2013-12-31")
    assert [D.P.days[t].month for t in ts] == [12, 12]
    book, whole, _ = s.cheap_select(D, annual, shares, ones, ts)
    assert 0 < len(book[0]["names"]) <= 50 and set(book[0]["names"]) <= set(range(60))
    late = D.P.days[ts[-1]] + pd.Timedelta(hours=16)
    new = annual[annual.accepted.dt.year == 2013].assign(accepted=late, eps=9.0, sales=1e12)
    more = pd.concat([annual, new])
    D.P.ret[ts[-1] + 1 :] = 0.05
    D.P.price[ts[-1] + 1 :] = 1.0
    again, other, _ = s.cheap_select(D, more, shares, ones, ts)
    for a, b in zip(book + whole, again + other, strict=True):
        assert np.array_equal(a["names"], b["names"])
    a = s.simulate(D, book[:1])
    D.P.ret[book[0]["f"]] = 3.0
    assert s.simulate(D, book[:1])["gain"][book[0]["f"]] == 0 and a["entries"] > 0


def test_cheap_value_is_shares_moved_over_the_split_times_price():
    D, annual, shares, _ = cheap_data(0.001)
    ts = s.year_ends(D, "2012-12-01", "2012-12-31")
    few = shares.assign(shares=1e7)  # 100 million: under the line

    def split(pairs):
        return np.where(pairs.day.dt.year == 2012, 1.0, 1.0)

    assert not len(s.cheap_select(D, annual, few, split, ts)[1][0]["names"])

    def two_for_one(pairs):  # two for one between the filing and the day
        return np.where(pairs.day.dt.month == 3, 2.0, 1.0)

    assert len(s.cheap_select(D, annual, few, two_for_one, ts)[1][0]["names"])


def test_split_factor_takes_the_last_row_to_the_day(monkeypatch):
    rows = pd.DataFrame(
        {
            "ticker": ["X", "X", "Y"],
            "date": pd.to_datetime(["2012-03-01", "2012-06-01", "2012-06-04"]),
            "close": [10.0, 10.0, 5.0],
            "closeunadj": [20.0, 10.0, 15.0],
        }
    )
    monkeypatch.setattr(s, "stock_rows", lambda *a: [rows])
    D = make(pd.bdate_range("2012-01-02", periods=5), np.zeros((5, 2)), symbol=["X", "Y"])
    pairs = pd.DataFrame(
        {"col": [0, 0, 1], "day": pd.to_datetime(["2012-03-05", "2012-06-01", "2012-06-01"])}
    )
    assert s.split_factors(D, pairs) == pytest.approx([2.0, 1.0, 3.0])


def test_both_years_of_earnings_come_from_one_filing():
    def line(acc, form, end, kind, eps, at):
        return {
            "cik": "0000000007",
            "accession_number": acc,
            "period_end": pd.Timestamp(end),
            "period_kind": kind,
            "form": form,
            "accepted_at": pd.Timestamp(at, tz="UTC"),
            "currency": "USD",
            "revenue": 100.0,
            "eps_basic": eps + 1,
            "eps_diluted": eps,
        }

    rows = pd.DataFrame(
        [
            line("a", "10-K", "2012-12-31", "year", 2.0, "2013-02-01 21:05"),
            line("a", "10-K", "2011-12-31", "year", 1.0, "2013-02-01 21:05"),
            line("a", "10-K", "2010-12-31", "year", 9.0, "2013-02-01 21:05"),
            line("b", "10-K/A", "2012-12-31", "year", 5.0, "2013-05-01 12:00"),
            line("c", "10-Q", "2013-03-31", "quarter", 5.0, "2013-05-01 12:00"),
        ]
    )
    x = s.annual_figures(rows)
    assert x[["cik", "eps", "before", "sales"]].values.tolist() == [[7, 2.0, 1.0, 100.0]]
    assert x.accepted.iloc[0] == pd.Timestamp("2013-02-01 16:05")
    f = rows.iloc[:2].assign(
        shares_outstanding=[5.0, 6.0], shares_outstanding_quality=["ok", "invalid"]
    )
    assert s.share_figures(f).shares.tolist() == [5.0]


# ---------------------------------------------------------------- counts and the command line
def test_counts_hold_no_return():
    D, iwm = thin_data(0.001)
    out = s.thin_count(D, "2011-12-01", "2013-05-31", THIN_SPAN)
    assert out["months_with_position"] == 18 and out["renewals"] == 18
    D, F, _ = industry_data(0.001)
    out = s.industry_count(D, F, "2011-12-01", "2012-10-31", ("2012-01-01", "2012-11-30"))
    assert out["months_with_position"] == 11 and out["picks_without_fill"] == 0
    D, annual, shares, _ = cheap_data(0.001)
    out = s.cheap_count(D, annual, shares, ones)
    assert out["years_with_position"] == 9
