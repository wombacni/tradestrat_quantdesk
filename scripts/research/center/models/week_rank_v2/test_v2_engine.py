"""Tests of the engine with fixed stakes, on made-up markets only.

    python -m pytest -q scripts/research/center/models/week_rank_v2

Markets of two or three coins by hand (every figure worked out in the comment), then random markets
with jumps, pauses and deaths. The small markets are those of the parent's tests.
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "week_rank")]
import v2_engine as ve  # noqa: E402
import wr_engine as we  # noqa: E402
from test_week_rank import level, order, silent, tiny, wild  # noqa: E402

A, B, C = 0, 1, 2
HALF = {"parts": 2, "hold": 24, "fee": 0.0}      # half of the money long, half short: all of it


def end(m, orders, **rules):
    b = ve.run(m, orders, ve.Rules(**(HALF | rules)))
    assert b.gap < 1e-9 and b.least_free >= -1e-12 and not b.uncovered
    return b, b.equity[-1]


# --------------------------------------------------------------------------------- lost stakes
def test_a_short_is_closed_at_1905_times_its_entry():
    # 0.05 units sold at 10, stake 0.5. 0.5 + 0.05 (10 - X) = 0.05 x 0.05 X at X = 20 / 1.05
    m = tiny()
    m.high[10, B] = 19.04
    b, e = end(m, [order(2, [A], [B])])
    assert b.counts["forced"] == 0 and e == 1.0
    m.high[10, B] = 19.05
    b, e = end(m, [order(2, [A], [B])])
    assert b.counts["forced"] == 1 and e == pytest.approx(0.5, abs=1e-12)
    assert b.forced == [(10, B, pytest.approx(0.5), True, pytest.approx(-0.05))]
    # with twice the maintenance margin at 20 / 1.10 = 18.18
    m.high[10, B] = 18.19
    assert end(m, [order(2, [A], [B])], maintenance=0.10)[1] == pytest.approx(0.5, abs=1e-12)
    # the price comes back: the stake does not
    m.high[10, B] = 25.0
    level(m, B, 12, 5.0)
    assert end(m, [order(2, [A], [B])])[1] == pytest.approx(0.5, abs=1e-12)


@pytest.mark.parametrize("rate, open_, closed", [(-0.01, 18.95, 18.96), (0.01, 19.14, 19.15)])
def test_funding_moves_the_point_and_is_lost_with_the_stake(rate, open_, closed):
    # 0.05 x 10 x 1% = 0.005, a hundredth of the stake: f = -0.01 (paid) gives 19.9 / 1.05 = 18.952,
    # f = +0.01 (received) 20.1 / 1.05 = 19.143. Lost is the stake of 0.5, in both cases exactly
    m = tiny()
    m.funding[8, B] = rate
    m.high[10, B] = open_
    b, e = end(m, [order(2, [A], [B])])
    assert b.counts["forced"] == 0 and e == pytest.approx(1 + rate / 2, abs=1e-12)
    m.high[10, B] = closed
    b, e = end(m, [order(2, [A], [B])])
    assert b.counts["forced"] == 1 and e == pytest.approx(0.5, abs=1e-12)
    assert b.funding.sum() == pytest.approx(rate / 2, abs=1e-12)
    assert b.price.sum() == pytest.approx(-0.5 - rate / 2, abs=1e-12)


def test_the_funding_of_the_hour_comes_after_the_test():
    # this stamp would move the point below the high of its own hour; it is not counted yet
    m = tiny()
    m.funding[10, B] = -0.02
    m.high[10, B] = 19.0
    assert end(m, [order(2, [A], [B])])[0].counts["forced"] == 0


@pytest.mark.parametrize("pause", [0, 3])
@pytest.mark.parametrize("rate", [-0.01, 0.0, 0.01])
def test_a_jump_to_five_times_the_price_costs_the_stake_and_no_more(pause, rate):
    m = tiny()
    m.funding[8, B] = rate
    level(m, B, 12 + pause, 50.0)
    if pause:
        silent(m, B, 12, 12 + pause)
    b, e = end(m, [order(2, [A], [B])])
    assert b.counts["forced"] == b.counts["forced at an open"] == 1
    assert e == pytest.approx(0.5, abs=1e-12)


@pytest.mark.parametrize("last, back", [(28, 28), (26, 31)])
def test_a_part_due_at_an_open_far_above_the_limit_after_a_pause(last, back):
    # due at row 28. Paid back "in proportion" at 24 it would cost 0.05 x 14 = 0.7, more than its
    # stake of 0.5
    m = tiny()
    level(m, B, back, 24.0)
    if back > last:
        silent(m, B, last, back)
    b, e = end(m, [order(2, [A], [B])])
    assert b.counts["forced at an open"] == 1 and e == pytest.approx(0.5, abs=1e-12)
    assert set(b.deals.loc[b.deals["coin"] == B, "why"]) == {"lost"}


def test_a_long_loses_its_stake_only_through_funding_paid():
    m = tiny()
    level(m, A, 10, 0.01)                                     # nearly nothing left, but its own
    b, e = end(m, [order(2, [A], [B])])
    assert b.counts["forced"] == 0 and e == pytest.approx(1 - 0.05 * 9.99, abs=1e-12)
    m = tiny()                                      # paid 0.05: f = -0.1, 1 / 0.95 = 1.0526
    m.funding[8, A] = 0.1
    m.low[10, A] = 1.06
    assert end(m, [order(2, [A], [B])])[0].counts["forced"] == 0
    m.low[10, A] = 1.05
    b, e = end(m, [order(2, [A], [B])])
    assert b.counts["forced"] == 1 and e == pytest.approx(0.5, abs=1e-12)


def test_leverage_with_its_own_margin():
    # 0.05 units sold at 10 on a stake of 0.25: closed at 15 / 1.05 = 14.286
    own = {"parts": 2, "backing": 0.5}
    for high, forced, left in ((14.28, 0, 1.0), (14.29, 1, 0.75)):
        m = tiny()
        m.high[10, B] = high
        b, e = end(m, [order(2, [A], [B])], **own)
        assert b.counts["forced"] == forced and e == pytest.approx(left, abs=1e-12)
        assert b.margins[0, 1] == pytest.approx(0.5)          # half of what stands in the market
    # the long at 5 / 0.95 = 5.263
    for low, forced, left in ((5.27, 0, 1.0), (5.26, 1, 0.75)):
        m = tiny()
        m.low[10, A] = low
        b, e = end(m, [order(2, [A], [B])], **own)
        assert b.counts["forced"] == forced and e == pytest.approx(left, abs=1e-12)
    # funding of 1% of the value at entry, paid: 14.9 / 1.05 = 14.190 and 5.1 / 0.95 = 5.368
    for coin, rate, name, ends in ((B, -0.01, "high", (14.19, 14.20)), (A, 0.01, "low",
                                                                       (5.37, 5.36))):
        for price, forced in zip(ends, (0, 1), strict=True):
            m = tiny()
            m.funding[8, coin] = rate
            getattr(m, name)[10, coin] = price
            b, e = end(m, [order(2, [A], [B])], **own)
            assert b.counts["forced"] == forced
            assert e == pytest.approx(0.75 if forced else 0.995, abs=1e-12)


def test_shared_margin_says_how_near_the_account_came_to_its_limit():
    # long A 1, short B 1 on an equity of 1; within one hour B is at 14 and A at 9:
    # 1 - 0.4 - 0.1 = 0.5 left on positions of 1.4 + 0.9
    m = tiny()
    m.high[10, B], m.low[10, A] = 14.0, 9.0
    b = ve.run(m, [order(2, [A], [B])], ve.Rules(parts=1, hold=24, fee=0.0, maintenance=None,
                                                 limited=False))
    assert b.cover == pytest.approx(0.5 / 2.3) and b.cover_at == m.times[10]
    assert b.equity[-1] == 1.0


def test_who_loses_the_coin_and_who_may_take_it_again():
    m = tiny()
    m.high[11, B] = 30
    orders = [order(2, [A], [B]), order(6, [A], [B]), order(10, [A], [B]), order(14, [A], [B])]
    b, _ = end(m, orders, parts=8)
    of = b.deals[b.deals["coin"] == B].set_index("part")["why"].to_dict()
    assert of == {0: "lost", 1: "lost", 3: "due"} and b.counts["dropped before the fill"] == 1
    assert b.price[0, 1, B] == pytest.approx(-0.25, abs=1e-12)
    # the dearer way: each stake stands alone, the part decided before is entered
    b, _ = end(m, orders, parts=8, netting=False)
    of = b.deals[b.deals["coin"] == B].set_index("part")["why"].to_dict()
    assert of == {0: "lost", 1: "lost", 2: "due", 3: "due"}


def test_a_loss_owed_to_an_old_entry_price_is_named():
    m = tiny()                                                # renewed at 15 after a day
    level(m, B, 20, 15.0)
    m.high[40, B] = 19.1                                      # 1.905 x 10, but not 1.905 x 15
    b, _ = end(m, [order(2, [A], [B]), order(26, [A], [B])], parts=4)
    assert [x[3] for x in b.forced] == [False]


# --------------------------------------------------------------------------------- the ledger
def ledger(free, units, entry, booked=0.0):
    x = ve.Ledger(1, 2)
    x.free = free
    x.units[0, 0], x.entry[0, 0], x.booked[0, 0] = units, entry, booked
    return x


def to(units, other=0.0):
    return np.array([[units, other]])


NONE, P12 = np.zeros(2), np.array([12.0, 10.0])


def test_increase_decrease_and_change_of_side():
    # short 0.025 at 10 (stake 0.25), funding received 0.01; 0.0208333 more at 12 lays down 0.25
    x = ledger(1.0, -0.025, 10.0, 0.01)
    x.go(to(-0.025 - 0.25 / 12), P12, NONE)
    assert x.free == pytest.approx(0.75) and x.stake[0, 0] == pytest.approx(0.5)
    assert x.entry[0, 0] == pytest.approx(0.5 / (0.025 + 0.25 / 12)) and x.booked[0, 0] == 0.01
    # the first 0.025 go out at 12: 6/11 of stake 0.5, gain -0.05 and funding 0.01 come back
    before = x.equity(P12)
    x.go(to(-0.25 / 12), P12, NONE)
    assert x.free == pytest.approx(0.75 + 6 / 11 * 0.46)
    assert x.entry[0, 0] == pytest.approx(0.5 / (0.025 + 0.25 / 12))
    assert x.booked[0, 0] == pytest.approx(0.01 * 5 / 11)
    assert x.equity(P12) == pytest.approx(before, abs=1e-15)
    # short 0.025 at 10 becomes long 0.01 at 12: 0.25 - 0.05 + 0.01 come back, 0.12 is laid down
    x = ledger(1.0, -0.025, 10.0, 0.01)
    cost = x.go(to(0.01), P12, np.full(2, 0.001))
    assert cost[0] == pytest.approx(0.001 * 12 * 0.035)
    assert x.free == pytest.approx(1 + 0.21 - 0.12 - cost[0])
    assert (x.entry[0, 0], x.booked[0, 0]) == (12.0, 0.0)


def test_a_part_is_scaled_when_the_free_money_is_short():
    # one part of the whole money a side: 2 are asked, 1 is there, 10 bp of it are costs
    m = tiny()
    b, _ = end(m, [order(2, [A], [B])], parts=1, fee=0.001)
    assert b.shares == [pytest.approx(1 / 2.002)] and b.scaled == [b.days[0]]
    units = b.deals.groupby("coin")["units"].first()
    assert units[A] == pytest.approx(0.1 / 2.002) and units[B] == pytest.approx(-0.1 / 2.002)
    # with a second part nothing is left, and it stays out
    b, _ = end(m, [order(2, [A], [B]), order(6, [A], [B])], parts=1, fee=0.001)
    assert b.deals["part"].unique().tolist() == [0]


def test_scaling_with_an_opposite_old_position():
    # long 0.03 at 10, free money 0.05. A new short of 0.08 first frees 0.3, then lays down more:
    # 0.35 = 0.8 s - 0.3 at s = 0.8125
    at = np.array([10.0, 10.0])
    x = ledger(0.05, 0.03, 10.0)
    s = ve.share_that_fits(x, x.units.copy(), to(-0.08), at, NONE)
    assert s == pytest.approx(0.8125, abs=1e-12)
    x.go(x.units + s * to(-0.08), at, NONE)
    assert 0 <= x.free < 1e-12 and x.units[0, 0] == pytest.approx(-0.035)
    # with a long of 0.05 in another coin and nothing free, no share near 0 fits, but a larger one
    # does: -0.001 + 0.3 = 0.5 s + (0.8 s - 0.3)
    x = ledger(-0.001, 0.03, 10.0)
    s = ve.share_that_fits(x, x.units.copy(), to(-0.08, 0.05), at, NONE)
    assert s == pytest.approx(0.599 / 1.3, abs=1e-12)


def test_a_leaving_part_can_lay_bare_the_other_side():
    # part 0: 0.5 long A, 0.5 short B; part 1: 0.5 long C, 0.5 short A, so A is flat and all the
    # money is in B and C. B goes to 19: 0.05 of its 0.5 is left. At row 28 part 0 leaves: that 0.05
    # comes back, the short of A needs 0.5. The exception of step 8: 0.45 below zero, and named
    m = tiny()
    level(m, B, 12, 19.0)
    b = ve.run(m, [order(2, [A], [B]), order(6, [C], [A])], ve.Rules(**HALF))
    assert b.gap < 1e-9 and b.equity[-1] == pytest.approx(0.55)
    assert b.uncovered == [(b.days[1], pytest.approx(-0.45 / 0.55), "other side laid bare")]
    assert b.shares == []


def test_what_goes_out_can_be_worth_less_than_its_costs():
    # a short of 0.05 at 10 stands at 19 when it leaves: 0.05 comes back, a half-spread of 10% of
    # 0.95 is asked, and the other half of the money is in A, which does not trade
    m = tiny()
    level(m, B, 12, 19.0)
    m.hs[27, B] = 0.10
    silent(m, A, 28, 30)
    b = ve.run(m, [order(2, [A], [B])], ve.Rules(**HALF))
    assert b.uncovered == [(b.days[1], pytest.approx((0.05 - 0.095) / 0.55), "costs")]
    assert b.gap < 1e-9 and b.equity[-1] == pytest.approx(0.55 - 0.095)


# --------------------------------------------------------------------- what the parent does too
def test_gain_cost_and_a_dead_coin():
    m = tiny()                      # short 0.05 at 10; last trade in row 10 at 9: +0.05
    m.hs[:] = 0.0005
    level(m, B, 9, 9.0)
    silent(m, B, 11, 60)
    b, e = end(m, [order(2, [A], [B])], fee=0.001, parts=4)
    assert b.counts["ended"] == 1
    assert e == pytest.approx(1 + 0.025 - 0.0015 * 0.75 - 3 * 0.0015 * 0.225, abs=1e-12)


def test_the_dearer_way_pays_for_every_part():
    # the same coins three times at the same price: with netting in once and out once; the dearer
    # way pays each part in and out
    m = tiny(hours=20)
    orders = [order(2, [A], [B]), order(6, [A], [B]), order(10, [A], [B])]
    a, _ = end(m, orders, hold=4)
    b, _ = end(m, orders, hold=4, netting=False)
    assert a.traded.sum() == pytest.approx(2.0) and b.traded.sum() == pytest.approx(6.0)
    # opposite parts: nothing is left with netting, two stakes each without
    m = tiny()
    orders = [order(2, [A], [B]), order(6, [B], [A])]
    a, _ = end(m, orders, parts=4)
    b, _ = end(m, orders, parts=4, netting=False)
    assert a.margins[0, 1] == pytest.approx(0.5) and b.margins[0, 1] == pytest.approx(1.0)


def test_the_cap_counts_four_per_cent_of_the_equity():
    b, _ = end(tiny(), [order(2, [A, C], [B])], cap=0.04)
    units = b.deals.set_index("coin")["units"]
    assert units[[A, B, C]].tolist() == pytest.approx([0.002, -0.004, 0.002], abs=1e-15)


# ------------------------------------------------------------------------------ random markets
def stubborn(seed):
    """The same market with a ranking that turns only every five days, so that net positions grow as
    large as the money allows."""
    m, orders = rough(seed)
    rng = np.random.default_rng(seed)
    for i, o in enumerate(orders):
        if i % 30 == 0:
            c = rng.permutation(12)
        o.long, o.short = c[:3], c[3:6]
    m.funding *= 4
    return m, orders


def rough(seed):
    """The parent's random market with prices that go to five times, half of them inside an hour and
    half between two, and with five times the funding."""
    m, orders = wild(seed)
    m.mark = m.mark.copy()
    rng = np.random.default_rng(100 + seed)
    for i, (k, c) in enumerate(zip(rng.integers(100, len(m.times) - 50, 12),
                                   rng.integers(0, 12, 12), strict=True)):
        m.open[k + i % 2:, c] *= 5
        m.low[k + i % 2:, c] *= 5
        m.high[k:, c] *= 5
        m.mark[k:, c] *= 5
    m.funding *= 5
    return m, orders


@pytest.mark.parametrize("seed", range(4))
def test_without_closing_and_limit_it_is_the_parent_s_book(seed):
    m, orders = wild(seed)
    own = ve.run(m, orders, ve.Rules(parts=42, maintenance=None, limited=False))
    old = we.run(m, orders, we.Rules(parts=42))
    np.testing.assert_allclose(own.frame()[["net", "price", "funding", "cost", "turn"]],
                               old.frame()[["net", "price", "funding", "cost", "turn"]], atol=1e-9)
    assert own.gap < 1e-9 and old.counts["ended"] > 0 and old.counts["closed late"] > 0
    capped = [f(m, orders, r).equity for f, r in (
        (ve.run, ve.Rules(parts=42, maintenance=None, limited=False, cap=0.04)),
        (we.run, we.Rules(parts=42, cap=0.04)))]
    np.testing.assert_allclose(*capped, atol=1e-9)


FORMS = {"stakes": {}, "stress": {"maintenance": 0.10}, "cap": {"cap": 0.04},
         "dearer way": {"netting": False}, "leverage": {"parts": 42, "backing": 0.5}}


def adds_up(m, b, single):
    f = b.frame()
    assert b.gap < 1e-9                                       # every hour
    assert (b.least_free >= -1e-12 or b.uncovered) and b.largest_loss <= 1 + 1e-12
    np.testing.assert_allclose(f["net"], f["price"] + f["funding"] - f["cost"], atol=1e-9)
    np.testing.assert_allclose(b.by_coin().sum(1), f["net"], atol=1e-9)
    # every piece reckoned again from its own prices and stamps gives the tables, side by side
    g = we.gains_of_deals(m, b.deals)
    if b.counts["funding beyond the stake"]:
        return
    long = (b.deals["units"] > 0).to_numpy()
    for side, own in ((0, long), (1, ~long)):
        for what, table in (("price", b.price), ("funding", b.funding)):
            got = np.bincount(b.deals["coin"][own].astype(int), g[what][own], len(m.names))
            np.testing.assert_allclose(got, table[:, side].sum(0), atol=1e-9)
    if single:                                                # a piece is a position: its own stake
        stake = (b.deals["units"].abs() * b.deals["entry_price"]).to_numpy(float)
        gain, lost = g.sum(axis=1).to_numpy(float), (b.deals["why"] == "lost").to_numpy()
        assert (gain >= -stake * (1 + 1e-12)).all()
        np.testing.assert_allclose(gain[lost], -stake[lost], atol=1e-12)


@pytest.mark.parametrize("name", FORMS)
@pytest.mark.parametrize("seed", range(3))
def test_the_ledger_adds_up_and_nothing_goes_below_zero(name, seed):
    m, orders = rough(seed)
    b = ve.run(m, orders, ve.Rules(**FORMS[name]))
    adds_up(m, b, name == "dearer way")
    assert b.counts["forced"] > 0 and b.counts["ended"] > 0 and b.counts["closed late"] > 0


@pytest.mark.parametrize("seed", range(3))
def test_the_ledger_when_money_is_always_short(seed):
    m, orders = stubborn(seed)
    for rules in ({}, {"parts": 40}, {"parts": 40, "netting": False}, {"maintenance": 0.001}):
        b = ve.run(m, orders, ve.Rules(**rules))
        adds_up(m, b, not rules.get("netting", True))
        assert b.scaled and b.least_free < 1e-6
        # a new part never takes it below zero: only what leaves can
        assert not b.uncovered or min(x for _, x, _ in b.uncovered) > -0.5
    b = ve.run(m, orders, ve.Rules(parts=40))
    assert b.margins[:, 1].max() > 1                          # after losses stakes exceed equity


def test_a_path_with_no_closing_at_all_and_one_with_many():
    m, orders = wild(0)
    calm = copy.deepcopy(m)
    for x in (calm.open, calm.high, calm.low, calm.mark):
        x[:] = 10 * (x / 10) ** 0.02
    b = ve.run(calm, orders, ve.Rules())
    assert b.counts["forced"] == 0 and b.gap < 1e-9
    m, orders = rough(0)
    b = ve.run(m, orders, ve.Rules(maintenance=0.6))          # closes a quarter above the entry
    assert b.counts["forced"] >= 20 and b.gap < 1e-9 and b.least_free >= -1e-12


def test_the_engine_does_not_see_the_future():
    m, orders = wild(1)
    cut, rng = 24 * 30 + 10, np.random.default_rng(9)
    e = copy.deepcopy(m)
    for x in (e.open, e.high, e.low, e.mark, e.hs):
        x[cut:] *= np.exp(rng.normal(0, 0.3, x[cut:].shape))
    e.funding[cut:] = 0.01
    # as with the parent: that a silent coin never trades again is taken from later rows (step 12)
    e.traded[cut:-1] = (rng.random(e.traded[cut:-1].shape) > 0.2) & (m.last >= cut)
    for rules in FORMS.values():
        a, b = (ve.run(x, orders, ve.Rules(**rules)) for x in (m, e))
        np.testing.assert_array_equal(a.equity[:31], b.equity[:31])
        assert not np.allclose(a.equity[31:], b.equity[31:])
        early = [i for i, o in enumerate(orders) if o.row < cut]
        assert [a.money[i] for i in early] == [b.money[i] for i in early]
