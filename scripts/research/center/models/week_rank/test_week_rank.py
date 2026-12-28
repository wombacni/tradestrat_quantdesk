"""Tests of ml_coin_week_rank on made-up markets only; the real store is never opened.

    python -m pytest -q scripts/research/center/models/week_rank

Hand-made markets of two or three coins first (every figure worked out in the comment), then a
made-up store in the form of the real one, then one whole run. About two minutes.
"""

from __future__ import annotations

import copy
import functools
import itertools
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wr_engine as we  # noqa: E402
import wr_figures as wf  # noqa: E402
import wr_inputs as wi  # noqa: E402
import wr_madeup as mu  # noqa: E402
import wr_run as wr  # noqa: E402
import wr_settings as st  # noqa: E402
import wr_sister as ws  # noqa: E402
from crypto_base import tables  # noqa: E402

CFG = st.config()
A, B, C = 0, 1, 2
ONE = {"parts": 1, "hold": 24, "fee": 0.001}


# ----------------------------------------------------------------------------- markets by hand
def tiny(hours=60, coins=3, price=10.0) -> we.Market:
    """Nothing moves; every hour trades; no spread, no funding. Tests change what they need."""
    def full(x):
        return np.full((hours, coins), x, dtype=float)
    times = pd.date_range("2022-01-01 01:00", periods=hours, freq="h")
    return we.Market(times, list("ABC")[:coins], full(price), full(price), full(price), full(price),
                     full(1) > 0, full(0.0), full(0.0))


def level(m, coin, row, price):
    """The coin trades at ``price`` from the open of ``row`` on."""
    for x in (m.open, m.high, m.low, m.mark):
        x[row:, coin] = price


def silent(m, coin, a, z):
    """No trade in the rows a to z - 1; the mark stays at the last close."""
    m.traded[a:z, coin] = False
    m.mark[a:z, coin] = m.mark[a - 1, coin]
    for x in (m.open, m.high, m.low):
        x[a:z, coin] = np.nan


def order(row, long, short):
    return we.Order(row, np.array(long, int), np.array(short, int))


def end(m, orders, **rules):
    b = we.run(m, orders, we.Rules(**(ONE | rules)))
    return b, b.equity[-1]


def test_gain_turnover_and_cost_of_one_part():
    # decision at the close of row 2, fill at the open of row 4: 0.1 of A bought, 0.1 of B sold
    # A goes to 11, B to 8: +0.1 +0.2. Costs 15 bp (fee 10, half-spread 5) on 1 + 1 and 1.1 + 0.8
    m = tiny()
    m.hs[:] = 0.0005
    level(m, A, 10, 11.0)
    level(m, B, 12, 8.0)
    b, e = end(m, [order(2, [A], [B])])
    assert e == pytest.approx(1 + 0.3 - 0.0015 * 3.9, abs=1e-12)
    assert b.traded.sum() == pytest.approx(3.9, abs=1e-12)
    assert b.deals[["entry", "exit"]].drop_duplicates().to_numpy().tolist() == [[4, 28]]
    # before the fill nothing is held: a jump between decision and fill is not earned
    m = tiny()
    level(m, A, 3, 20.0)
    assert end(m, [order(2, [A], [B])], fee=0.0)[1] == 1.0
    # and the size comes from the fill price: 1 / 20 units of A earn 0.5 when it goes to 30
    level(m, A, 9, 30.0)
    assert end(m, [order(2, [A], [B])], fee=0.0)[1] == pytest.approx(1.5, abs=1e-12)


def test_the_half_spread_is_the_last_one_before_the_fill_and_20_bp_where_none_is_known():
    m = tiny()
    m.hs[3] = 0.0007                                          # row before the fill at row 4
    m.hs[4:] = 0.5
    m.hs[27] = np.nan                                         # row before the exit at row 28
    _, e = end(m, [order(2, [A], [B])])
    assert e == pytest.approx(1 - 2 * 0.0017 - 2 * 0.0030, abs=1e-12)


def test_netting_trades_only_the_change():
    # two parts of a half each; the second is the opposite of the first: both sides go to zero
    m = tiny()
    b, e = end(m, [order(2, [A], [B]), order(6, [B], [A])], parts=2)
    # fill 1: 0.5 + 0.5 traded; fill 2: money 0.4995 back; then net -0.0005 of each until row 28,
    # when part one goes (0.5 each) and row 32, when part two goes (0.4995 each)
    assert b.traded.sum() == pytest.approx(2 * (0.5 + 0.4995 + 0.5 + 0.4995), abs=1e-12)
    assert e == pytest.approx(1 - 0.001 * b.traded.sum(), abs=1e-12)
    # the same coins again at the same price and equity: nothing is traded at the change of parts
    m = tiny(hours=20)
    b, _ = end(m, [order(2, [A], [B]), order(6, [A], [B]), order(10, [A], [B])], hold=4, fee=0.0)
    assert b.traded.sum() == pytest.approx(2.0 + 2.0, abs=1e-12)      # in once, out once


def test_funding_longs_pay_a_positive_rate_and_shorts_receive_it():
    m = tiny()
    level(m, A, 8, 20.0)
    m.funding[3] = 0.5                       # before the fill: nobody holds
    m.funding[8, A] = 0.001                  # 0.1 units x 20 x 0.001 paid
    m.funding[27, B] = 0.002                 # the last stamp up to the exit hour: 0.1 x 10 x 0.002
    m.funding[28] = 0.5                      # stamp at the end of the bar that opens with the exit
    b, e = end(m, [order(2, [A], [B])], fee=0.0)
    assert e == pytest.approx(1 + 1.0 - 0.002 + 0.002, abs=1e-12)
    assert b.funding.sum(axis=(0, 2)) == pytest.approx([-0.002, 0.002], abs=1e-12)


def test_a_coin_that_dies_is_closed_at_its_last_close_for_three_times_the_cost():
    m = tiny()
    m.hs[:] = 0.0005
    level(m, A, 9, 9.0)
    silent(m, A, 11, 60)                                      # last trade in row 10 at 9
    b, e = end(m, [order(2, [A], [B])])
    assert b.counts["ended"] == 1
    assert e == pytest.approx(1 - 0.1 - 0.0015 * (1 + 1 + 1) - 3 * 0.0015 * 0.9, abs=1e-12)
    assert b.deals.loc[b.deals["coin"] == A, ["exit", "exit_price", "why"]].to_numpy().tolist() == [
        [11, 9.0, "ended"]]


def test_a_pause_marks_at_the_last_price_and_the_exit_waits_for_the_next_trade():
    m = tiny()
    level(m, A, 40, 12.0)
    silent(m, A, 26, 31)                                      # due at row 28, trades again at 31
    b, e = end(m, [order(2, [A], [B])], fee=0.0)
    assert b.counts["closed late"] == 1 and e == pytest.approx(1.0, abs=1e-12)
    late = b.deals[b.deals["coin"] == A].iloc[0]
    assert (late["exit"], late["exit_price"], late["why"]) == (31, 10.0, "late")
    # a jump during the pause is earned at the first trade
    level(m, A, 31, 12.0)
    assert end(m, [order(2, [A], [B])], fee=0.0)[1] == pytest.approx(1.2, abs=1e-12)


def test_no_trade_at_the_fill_leaves_the_money_idle_and_the_other_side_as_it_is():
    m = tiny()
    silent(m, A, 4, 5)
    level(m, A, 20, 99.0)
    level(m, C, 10, 12.0)
    b, e = end(m, [order(2, [A, C], [B])], fee=0.0)            # half the money on C: 0.05 x 2
    assert b.counts["no trade at the fill"] == 1
    assert e == pytest.approx(1.1, abs=1e-12)
    assert b.traded[0] == pytest.approx(1.5, abs=1e-12)


def test_a_missing_or_empty_decision_leaves_its_part_empty_for_its_time():
    m = tiny()
    level(m, A, 10, 11.0)
    b, e = end(m, [order(2, [], []), order(6, [A], [B])], fee=0.0, parts=2)
    assert b.counts["empty"] == 1 and e == pytest.approx(1.05, abs=1e-12)
    assert end(m, [order(2, [], [])])[1] == 1.0                # nothing but empty parts


# ------------------------------------------------------------------------------- the safe form
def test_the_cap_cuts_the_short_and_as_much_of_the_long():
    # half of the equity a side, one short coin: 0.04 may be sold, the two longs get 0.02 each
    m = tiny()
    b, _ = end(m, [order(2, [A, C], [B]), order(6, [A, C], [B])], parts=2, cap=0.04, fee=0.0)
    first = b.deals[b.deals["part"] == 0].set_index("coin")["units"]
    assert first[[A, B, C]].tolist() == pytest.approx([0.002, -0.004, 0.002], abs=1e-15)
    assert 1 not in set(b.deals["part"])                       # no room left: the part stays empty
    # longs of other parts are taken off: part one holds 0.04 of B (its short in A is capped too),
    # so part two may sell 0.04 + 0.04
    b, _ = end(m, [order(2, [B], [A]), order(6, [A, C], [B])], parts=2, cap=0.04, fee=0.0)
    second = b.deals[b.deals["part"] == 1].set_index("coin")["units"]
    assert second[B] == pytest.approx(-0.008, abs=1e-15)
    # the part that is due at this fill no longer counts
    b, _ = end(m, [order(2, [A], [B]), order(26, [A], [B])], cap=0.04, fee=0.0)
    assert b.deals.loc[b.deals["coin"] == B, "units"].tolist() == pytest.approx([-0.004, -0.004])


def test_a_short_that_triples():
    m = tiny()
    level(m, B, 10, 30.0)
    assert end(m, [order(2, [A], [B])], cap=0.04, fee=0.0)[1] == pytest.approx(0.92, abs=1e-12)
    # with a margin of 40% of the position at entry: that is all that is lost, and no further fee
    b, e = end(m, [order(2, [A], [B])], cap=0.04, margin=0.4)
    assert e == pytest.approx(1 - 0.4 * 0.04 - 0.001 * (0.04 + 0.04 + 0.04), abs=1e-12)
    assert b.counts["forced"] == 1 and b.forced[0][:2] == (10, B)


def test_forced_closing_at_36_per_cent_of_the_mean_entry_price():
    m = tiny()
    m.high[10, B] = 13.59
    assert end(m, [order(2, [A], [B])], margin=0.4)[0].counts["forced"] == 0
    m.high[10, B] = 13.60
    b, e = end(m, [order(2, [A], [B])], margin=0.4, fee=0.0)
    assert b.counts["forced"] == 1 and e == pytest.approx(0.6, abs=1e-12)
    m = tiny()
    m.low[10, A] = 6.40                                       # a long
    assert end(m, [order(2, [A], [B])], margin=0.4, fee=0.0)[1] == pytest.approx(0.6, abs=1e-12)
    # the hour that opens with the fill counts, the hour before it does not
    m = tiny()
    m.high[3, B] = 99
    assert end(m, [order(2, [A], [B])], margin=0.4)[0].counts["forced"] == 0
    m.high[4, B] = 99
    assert end(m, [order(2, [A], [B])], margin=0.4)[0].counts["forced"] == 1


def test_a_closing_owed_to_an_old_entry_price_is_named():
    # short at 10, renewed at 13 after a day: the mean entry stays 10, so 13.60 closes it; from 13
    # it would have taken 17.68
    m = tiny()
    level(m, B, 20, 13.0)
    m.high[40, B] = 13.60
    b, _ = end(m, [order(2, [A], [B]), order(26, [A], [B])], margin=0.4, fee=0.0)
    assert [(x[0], x[1], x[3]) for x in b.forced] == [(40, B, False)]
    m.high[40, B] = 17.68
    b, _ = end(m, [order(2, [A], [B]), order(26, [A], [B])], margin=0.4, fee=0.0)
    assert [x[3] for x in b.forced] == [True]


def test_after_a_forced_closing_all_living_parts_lose_the_coin_and_later_ones_may_take_it():
    m = tiny()
    m.high[11, B] = 20
    orders = [order(2, [A], [B]), order(6, [A], [B]), order(10, [A], [B]), order(14, [A], [B])]
    b, _ = end(m, orders, parts=4, margin=0.4, fee=0.0)
    of = b.deals[b.deals["coin"] == B].set_index("part")["why"].to_dict()
    # part 2 was decided at row 10 and not yet filled: decided before the closing, so not entered
    assert of == {0: "forced", 1: "forced", 3: "due"} and b.counts["dropped before the fill"] == 1
    # both parts together lost 40% of what they had at the mean entry price
    assert b.price[0, 1, B] == pytest.approx(-0.4 * 0.5, abs=1e-12)


def test_mean_entry_price():
    def go(old, new, entry, price):
        return float(we.entry_price(*(np.array([x], float) for x in (old, new, entry, price)))[0])
    assert go(0, 2, 0, 10) == 10                               # a start
    assert go(2, 3, 10, 16) == 12                              # one more at 16
    assert go(-2, -3, 10, 16) == 12                            # the same for a short
    assert go(3, 1, 12, 99) == 12                              # less: it stays
    assert go(3, -1, 12, 20) == 20                             # the other side: the fill price
    assert go(3, 0, 12, 20) == 0


def test_free_cash_scales_the_new_part_on_both_sides():
    # one part of the whole equity each side needs 0.8 of margin; two of them would need 1.6
    m = tiny()
    b, _ = end(m, [order(2, [A], [B]), order(6, [A], [B])], parts=1, margin=0.4, free=0.9, fee=0.0)
    u = b.deals.set_index(["part", "coin"])["units"]
    assert u[1, A] == pytest.approx(0.0125, abs=1e-9)          # 0.1 left of 0.8: an eighth
    assert u[1, B] == pytest.approx(-0.0125, abs=1e-9)
    assert len(b.scaled) == 1 and b.margins[:, 1].max() == pytest.approx(0.9, abs=1e-9)
    # it does nothing where there is room
    assert end(m, [order(2, [A], [B])], margin=0.4, free=0.9)[0].scaled == []


# ------------------------------------------------------------------------- a market with accidents
def wild(seed=0, hours=24 * 60, coins=12):
    """Random prices with jumps, pauses, deaths, funding and spreads, and random orders."""
    rng = np.random.default_rng(seed)
    r = rng.normal(0, 0.02, (hours, coins)) + (rng.random((hours, coins)) < 0.002) * rng.choice(
        [-0.6, 0.8], (hours, coins))
    close = 10 * np.exp(np.cumsum(r, axis=0))
    open_ = np.vstack([close[:1], close[:-1]]) * np.exp(rng.normal(0, 0.002, close.shape))
    m = we.Market(pd.date_range("2022-01-01 01:00", periods=hours, freq="h"), list(range(coins)),
                  open_, np.maximum(open_, close) * 1.004, np.minimum(open_, close) * 0.996, close,
                  rng.random(close.shape) > 0.03, rng.uniform(1e-4, 9e-4, close.shape),
                  np.where(np.arange(hours)[:, None] % 8 == 7, rng.normal(0, 3e-4, close.shape), 0))
    m.traded[700:, 3] = False
    m.traded[900:, 7] = False
    m.traded[-1] = True
    m.traded[-1, [3, 7]] = False
    m.hs[rng.random(close.shape) < 0.05] = np.nan
    m.mark = pd.DataFrame(np.where(m.traded, close, np.nan)).ffill().bfill().to_numpy()
    orders = []
    for row in range(3, hours - 4, 4):
        c = rng.permutation(coins)
        orders.append(order(row, c[:3], c[3:6]))
    return m, orders


RULES = {"main": {}, "safe": {"cap": 0.04, "margin": 0.4, "free": 0.9},
         "closing": {"margin": 0.4}, "cap": {"cap": 0.04}, "late": {"wait": 26}}


@pytest.mark.parametrize("name", RULES)
def test_identities(name):
    m, orders = wild()
    b = we.run(m, orders, we.Rules(parts=42, **RULES[name]))
    f = b.frame()
    # equity change = gains + funding - costs, every day
    np.testing.assert_allclose(np.diff(b.equity), b.price.sum((1, 2)) + b.funding.sum((1, 2))
                               - b.cost.sum(1), atol=1e-9)
    np.testing.assert_allclose(f["net"], f["price"] + f["funding"] - f["cost"], atol=1e-9)
    np.testing.assert_allclose(b.by_coin().sum(1), f["net"], atol=1e-9)
    # the parts, reckoned a second time from their own prices and stamps, add up to the net book,
    # coin by coin and side by side
    g = we.gains_of_deals(m, b.deals)
    long = (b.deals["units"] > 0).to_numpy()
    for side, own in ((0, long), (1, ~long)):
        for what, table in (("price", b.price), ("funding", b.funding)):
            got = np.bincount(b.deals["coin"][own].astype(int), g[what][own], len(m.names))
            np.testing.assert_allclose(got, table[:, side].sum(0), atol=1e-9)
    assert b.counts["ended"] >= 1 and b.counts["closed late"] > 0
    assert (b.counts["forced"] > 0) == ("margin" in RULES[name])
    if name == "safe":
        assert b.scaled == [] or b.margins[:, 1].max() > 0.85


def test_the_engine_does_not_see_the_future():
    m, orders = wild(1)
    cut = 24 * 30 + 10                                        # rows from here on are others
    e = copy.deepcopy(m)
    rng = np.random.default_rng(9)
    for x in (e.open, e.high, e.low, e.mark, e.hs):
        x[cut:] *= np.exp(rng.normal(0, 0.3, x[cut:].shape))
    e.funding[cut:] = 0.01
    # the one thing the plan's step 12 takes from later rows: that a silent coin never trades again.
    # It moves the moment of a cost, so the coin that is dead by then stays dead here
    e.traded[cut:-1] = (rng.random(e.traded[cut:-1].shape) > 0.2) & (m.last >= cut)
    for name in ("main", "safe"):
        a, b = (we.run(x, orders, we.Rules(parts=42, **RULES[name])) for x in (m, e))
        np.testing.assert_array_equal(a.equity[:31], b.equity[:31])
        assert not np.allclose(a.equity[31:], b.equity[31:])
        early = [i for i, o in enumerate(orders) if o.row < cut]
        assert [a.money[i] for i in early] == [b.money[i] for i in early]


# ------------------------------------------------------------------- a store in the real form
@pytest.fixture(scope="module")
def made(tmp_path_factory):
    before = os.environ.get("QUANTDESK_STORE")
    where = tmp_path_factory.mktemp("week_rank") / "store"
    truth = mu.write(where, edge=0.004, seed=1)
    um = wi.filled(CFG)
    with np.errstate(all="ignore"):
        s = wi.steps(CFG, um)
        final = s.score(s.mix("yearly"))
        yield {"where": where, "truth": truth, "um": um, "s": s, "final": final,
               "m": wi.market(um, "2021-12-31 01:00")}
    if before is None:
        os.environ.pop("QUANTDESK_STORE", None)
    else:
        os.environ["QUANTDESK_STORE"] = before


def test_a_hole_is_filled_from_spot_and_nothing_else_changes(made):
    raw, um = wi.unfilled(), made["um"]
    holes = wi.holes(CFG)
    assert [len(h.contracts) for h in holes] == [12, 12]
    touched = np.zeros(raw["close"].shape, dtype=bool)
    spot = {k: wi.table("spot", k) for k in ("open", "close")}
    for h in holes:
        touched[h.contracts, h.rows] = True
        k, a = h.contracts[4], h.rows.start
        ratio = raw["close"][k, a - 1] / spot["close"][h.mates[4], h.shift + a - 1]
        assert ratio == pytest.approx(1000 if k % 9 == 4 else 1, rel=1e-6)
        np.testing.assert_allclose(um["open"][k, a:a + 48], spot["open"][
            h.mates[4], h.shift + a:h.shift + a + 48] * ratio, rtol=1e-6)
        assert (um["trades"][k, h.rows] > 0).all()
        assert (um["hs"][k, h.rows] == raw["hs"][k, a - 1]).all()
    for name in wi.UM:
        same = (um[name] == raw[name]) | (np.isnan(um[name]) & np.isnan(raw[name]))
        assert same[~touched].all()
        assert same[touched].all() == (name in ("quote", "funding"))


def test_steps_by_hand(made):
    s, final = made["s"], made["final"]
    d = int(np.flatnonzero(s.times == "2022-08-03 12:00")[0])
    c = np.flatnonzero(s.use[d])
    # step 2 with pandas, step 3 with least squares
    f = np.load(st.store() / CFG["forecasts"])
    own = f["times"][f["m"]] == np.datetime64("2022-08-03T12:00")
    order_ = np.argsort(f["i"][own])

    def rank(x):
        r = pd.Series(x).rank()
        return (2 * (r - 1) / (len(r) - 1) - 1).to_numpy()
    mix = np.mean([rank(f[f"yearly M{k}"][own][order_, 2]) for k in range(3)], axis=0)
    np.testing.assert_allclose(s.mix("yearly")[d, c], mix, atol=1e-6)
    v, b = rank(s.grid.vol[d, c]), rank(s.grid.beta[d, c])
    x = np.column_stack([np.ones(len(c)), v, v**2, b])
    y = rank(s.mix("yearly")[d, c])
    left = y - x @ np.linalg.lstsq(x, y, rcond=None)[0]
    np.testing.assert_allclose(final[d, c], left, atol=1e-4)     # the drawn order of ties: 1e-5
    # step 4: coin 3 has two live contracts from July 2022: the first counts
    assert s.pick[d, 3] == 3 and (s.pick[d, -2:] == -1).all()
    # step 5
    top, low = wi.fifths(final, s.step4, CFG)
    n = int(s.step4[d].sum())
    best = c[np.argsort(-np.where(s.step4[d, c], final[d, c], -9))][:n // 5]
    assert set(np.flatnonzero(top[d])) <= set(best) | set(c[s.step4[d, c]]) and top[d].sum() in (
        n // 5, n // 5 + 1) and set(best) <= set(np.flatnonzero(top[d]))
    few = int(np.flatnonzero(s.times == mu.FEW)[0])
    assert 0 < s.step4[few].sum() < 20 and not top[few].any() and not low[few].any()
    assert mu.STILL not in s.times and len(s.times) == 6575


def test_the_steps_do_not_see_the_future(made, monkeypatch):
    s, cut = made["s"], pd.Timestamp("2023-05-05 08:00")
    real, rng = wi.table, np.random.default_rng(5)

    def noisy(market, name, mode="r"):
        x = np.array(real(market, name))
        a = int(tables.grid(market, 60).searchsorted(cut, side="right"))
        x[:, a:] *= np.exp(rng.normal(0, 1, x[:, a:].shape)).astype(np.float32)
        return x
    monkeypatch.setattr(wi, "table", noisy)
    e = wi.steps(CFG, wi.filled(CFG), until=cut)
    n = int(s.times.searchsorted(cut, side="right"))
    for name in ("pick", "step4", "volume"):
        np.testing.assert_array_equal(getattr(s, name)[:n], getattr(e, name)[:n])
    np.testing.assert_array_equal(s.grid.vol[:n], e.grid.vol[:n])
    np.testing.assert_array_equal(s.grid.beta[:n], e.grid.beta[:n])
    assert not np.array_equal(s.volume[n:], e.volume[n:], equal_nan=True)
    np.testing.assert_array_equal(made["final"][:n], e.score(e.mix("yearly"))[:n])


def test_her_signals_belong_to_the_hour_of_the_decision(made, tmp_path):
    s, um = made["s"], made["um"]
    panels = ws.Panels(um, tmp_path / "work")
    got = ws.eight(panels, s, [8])
    panels.close()
    assert list(got) == ["funding", "mom", "lowvol", "max", "crowd", "top", "oi", "flow"]
    paid = np.cumsum(np.nan_to_num(um["funding"]), axis=1, dtype=float)
    close = np.asarray(um["close"])
    at = s.times.hour == 8
    for d in np.flatnonzero(at)[[40, 400, 900]]:
        j = np.flatnonzero(s.step4[d])[2]
        k, r = s.pick[d, j], s.rows[d]
        assert got["funding"][d, j] == pytest.approx(-(paid[k, r] - paid[k, r - 168]) / 7, rel=1e-4)
        days = close[k, r - 24 * 28:r + 1:24]
        assert got["max"][d, j] == pytest.approx(-(days[1:] / days[:-1] - 1).max(), rel=1e-4)
    assert all(np.isnan(x[~at]).all() for x in got.values())
    assert ws.cs.U["top"] == 60                                # her filter is closed again


def test_her_books_marked_hourly_are_her_daily_books(made, tmp_path):
    panels = ws.Panels(made["um"], tmp_path / "work")
    daily, own = ws.two_books(panels, made["um"])
    panels.close()
    for (name, hour), (her, path) in own.items():
        t = path.copy()
        # an hour belongs to the decision before whose next fill it ends
        t.index = (t.index - pd.Timedelta(hours=hour + 2)).normalize()
        t["cost"] = path["cost"].shift(1).to_numpy()          # paid at the end of the fill hour
        t = t.groupby(level=0).sum().reindex(her.index)
        x = her.loc["2021-06-01":"2024-12-28"]
        for k in ("price", "funding", "cost"):
            np.testing.assert_allclose(t.loc[x.index, k], x[k], atol=2e-6, err_msg=f"{name} {hour}")
    assert daily.index[0] == pd.Timestamp("2022-01-01") and not daily.isna().any().any()


def book_of(made, cfg=CFG, **rules):
    s, m = made["s"], made["m"]
    top, low = wi.fifths(made["final"], s.step4, cfg)
    return we.run(m, wi.orders(s, top, low, m, cfg["hours"]), wr.rules(cfg, **rules))


def planted(b: we.Book, drift: np.ndarray, m: we.Market) -> float:
    """What the held units earn on average by construction, a year, on the equity of the day."""
    shift = len(drift) - len(m.times)
    d = np.vstack([np.zeros((1, drift.shape[1])), np.cumsum(drift[shift:] / 24, axis=0)])
    x = b.deals
    c, a, z = (x[k].to_numpy(int) for k in ("coin", "entry", "exit"))
    money = x["units"].to_numpy(float) * x["entry_price"].to_numpy(float)
    e = b.equity[((m.times[a] - pd.Timedelta(hours=1)).normalize() - b.days[0]).days]
    return float((money / e * (d[z, c] - d[a, c])).sum() / len(b.days) * 365)


def test_a_planted_ranking_is_found_at_its_size(made):
    b = book_of(made)
    f = b.frame()
    want, got = planted(b, made["truth"]["drift"], made["m"]), f["price"].mean() * 365
    error = f["price"].std() * 365 / len(f) ** 0.5
    assert want > 10 * error and abs(got - want) < 3 * error


def test_no_effect_gives_nothing_before_costs_and_the_costs_after_them(tmp_path):
    keep = os.environ.get("QUANTDESK_STORE")
    try:
        mu.write(tmp_path / "null", edge=0.0, seed=3)
        with np.errstate(all="ignore"):
            um = wi.filled(CFG)
            s = wi.steps(CFG, um)
            own = {"s": s, "m": wi.market(um, "2021-12-31 01:00"),
                   "final": s.score(s.mix("yearly"))}
            f = book_of(own).frame().loc["2022-01-08":]
    finally:
        os.environ["QUANTDESK_STORE"] = keep or ""
    before = f["price"] + f["funding"]
    assert abs(wf.stats.mean_t(before, 10, 365)["t"]) < 3
    assert f["net"].mean() == pytest.approx(before.mean() - f["cost"].mean(), abs=1e-12)
    # 2 a week in and out on each side at most, at 5 bp and a half-spread of 1 to 6 bp
    assert 0 < f["cost"].mean() < 4 / 7 * 11e-4


# ---------------------------------------------------------------------------- the two refusals
def test_the_real_run_refuses(made, tmp_path, monkeypatch):
    from bench import prereg

    def not_frozen(_):
        raise prereg.PreregError("not frozen")
    monkeypatch.setattr(prereg, "require_frozen", not_frozen)
    with pytest.raises(st.NotFrozen):
        wr.main(["--real"])
    monkeypatch.setattr(mu, "is_made_up", lambda: False)
    with pytest.raises(st.NotFrozen):
        wr.measure(CFG, tmp_path / "work")
    # frozen, but another text of the settings or code
    monkeypatch.setattr(prereg, "require_frozen", lambda _: (None, {"commit": "0" * 40}))
    with pytest.raises(st.NotFrozen):
        wr.main(["--real"])
    # frozen as it stands: the gate opens
    monkeypatch.setattr(prereg, "require_frozen", lambda _: (None, {"commit": "HEAD"}))
    monkeypatch.setattr(st, "own_paths", lambda: ["CLAUDE.md"])
    assert st.require_go() == {"commit": "HEAD"}


def test_no_row_after_2024(made, monkeypatch):
    st.refuse_late(["2025-01-01 00:00"], "the bar that ends the year")
    with pytest.raises(st.LateRow):
        st.refuse_late(["2025-01-01 01:00"], "one hour more")
    real = np.load
    monkeypatch.setattr(np, "load", lambda *a, **k: np.zeros((2, 43849)))
    with pytest.raises(st.LateRow):
        wi.table("um", "close")
    monkeypatch.setattr(np, "load", real)


# --------------------------------------------------------------------- a whole run, both ways
@pytest.fixture(scope="module")
def whole(tmp_path_factory):
    before, where = os.environ.get("QUANTDESK_STORE"), tmp_path_factory.mktemp("whole") / "store"
    own, kept = wr.measure, {}

    def listen(*a):
        res, kept["frames"] = own(*a)
        return res, kept["frames"]
    wr.measure = listen
    try:
        with np.errstate(all="ignore"):
            res = wr.main(["--made-up", str(where), "--edge", "0.004"])
    finally:
        wr.measure = own
        os.environ["QUANTDESK_STORE"] = before or ""
    return res, where, kept["frames"]


def agreeing(res) -> dict:
    """Settings under which the published figures are those of this market."""
    cfg = copy.deepcopy(wr.made_up_config(CFG))
    for k in ("yearly", "monthly"):
        cfg["published_bp_a_week"][k] = res["checks"]["published"][k]["spread"]
    cfg["sister"]["trees_daily"] = res["forms"]["D0 daily"]["sharpe"]
    cfg["sister"]["trees_half_way"] = res["forms"]["D0 half way"]["sharpe"]
    return cfg


def test_the_whole_run_and_its_files(whole):
    res, where, _ = whole
    assert res["verdict"]["verdict"] == "SUSPECT" and res["verdict"]["missed"] == [9]
    assert set(res["forms"]) == {v[0] for k, v in wr.FORMS.items() if k > 2} and len(wr.FORMS) == 28
    kept = json.loads((where / "results" / "result.json").read_text())
    assert kept["hurdles"][8]["met"] is False
    assert len(pd.read_csv(where / "results" / "forms.csv")) == 26
    d = pd.read_parquet(where / "series" / "daily.parquet")
    assert d.groupby("form").size().tolist() == [1089, 1089] and not d.isna().any().any()
    assert not (where / "series" / "work").exists()


def test_the_real_branch_writes_its_rows_and_files_once(whole, tmp_path, monkeypatch):
    """The branch that only the real run takes, with the figures of the made-up run in a root and a
    store of its own."""
    from bench import registry

    res, _, frames = whole
    (tmp_path / "docs/research/next-level").mkdir(parents=True)
    trials, out = tmp_path / "trials.csv", tmp_path / "results"
    trials.write_text(wr.TRIALS.read_text().splitlines()[0] + "\n")
    (tmp_path / "meta").mkdir()
    (tmp_path / "meta" / "rates.csv").write_text("date,dtb3\n2017-01-02,3.0\n")
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    monkeypatch.setattr(st, "require_go", lambda: {"commit": "c" * 40, "sha256": "s" * 64,
                                                   "time": "now"})
    monkeypatch.setattr(wr, "files_read", lambda _: {"tables": "crypto_archive@x"})
    monkeypatch.setattr(wr, "measure", lambda *_: (copy.deepcopy(res), frames))
    monkeypatch.setattr(wr, "OUT", out)
    monkeypatch.setattr(wr, "TRIALS", trials)
    wr.main(["--real"])
    assert registry.count_trials(st.ID) == 28
    t = pd.read_csv(trials)
    assert len(t) == 28 and t["result"].notna().sum() == 26
    assert json.loads((out / "result.json").read_text())["data"].startswith("real")
    with pytest.raises(SystemExit):
        wr.main(["--real"])                                    # it happens once
    wr.main(["--real", "--again", "a fault that was mended"])  # both sets of rows are kept
    t = pd.read_csv(trials)
    assert len(t) == 56 and t["note"].str.contains("a fault that was mended").sum() == 28
    for folder, name in ((out, "result.json"), (tmp_path / CFG["out"], "daily.parquet")):
        assert (folder / name).exists() and (folder / "run_1" / name).exists()


def test_a_real_run_leaves_a_row_before_it_computes(tmp_path, monkeypatch):
    trials = tmp_path / "trials.csv"
    trials.write_text(wr.TRIALS.read_text().splitlines()[0] + "\n")
    monkeypatch.setattr(wr, "TRIALS", trials)
    monkeypatch.setattr(wr, "gate", lambda: {"commit": "c" * 40})

    def dies():
        raise RuntimeError("half way")
    monkeypatch.setattr(wi, "unfilled", dies)
    with pytest.raises(RuntimeError):
        wr.measure(CFG, tmp_path / "work")
    assert len(pd.read_csv(trials)) == 1
    with pytest.raises(SystemExit):                            # not a second time in silence
        wr.measure(CFG, tmp_path / "work")
    with pytest.raises(RuntimeError):
        wr.measure(CFG, tmp_path / "work", again="the reason")
    t = pd.read_csv(trials)
    assert len(t) == 2 and "the reason" in t["note"].iloc[1] and "run 2" in t["note"].iloc[1]


def test_all_nine_met_is_go_and_every_single_miss_is_named(whole):
    res = whole[0]
    cfg = agreeing(res)
    h = wf.hurdles(res, cfg)
    judge = functools.partial(wf.verdict, gate=cfg["gate"])
    assert judge(h) == {"verdict": "GO", "missed": [],
                        "said": "all nine met: the head decides on the read"}
    # one figure at a time goes below its hurdle
    spoil = {
        1: lambda r: r["forms"]["main, 10 bp"].update(sharpe=0.89),
        2: lambda r: r["forms"]["safe form"].update(largest_loss=0.51),
        3: lambda r: r["forms"]["main"].update(sharpe_2024=0.79),
        4: lambda r: r["forms"]["60 largest"].update(sharpe=0.79),
        5: lambda r: r["beyond"].update(t=1.99),
        6: lambda r: r["inside"].update(return_without_ten_best_days=0.0),
        7: lambda r: r["forms"]["16:00 alone"].update(sharpe=0.79),
        8: lambda r: r["ranking_by_year"].update({2023: -0.01}),
        9: lambda r: r["checks"]["parts"].update(gap_bp_a_day=-0.51)}
    for number, change in spoil.items():
        bad = copy.deepcopy(res)
        change(bad)
        v = judge(wf.hurdles(bad, cfg))
        assert v["missed"] == [number]
        word = {9: "SUSPECT", 1: "STOP", 2: "STOP", 5: "STOP", 6: "STOP"}.get(number, "GO")
        assert v["verdict"] == word
        assert word != "GO" or f"warning: hurdle {number} " in v["said"]
    # of 3, 4, 7 and 8 one may be missed, never two
    for a, b in itertools.combinations((3, 4, 7, 8), 2):
        bad = copy.deepcopy(res)
        spoil[a](bad)
        spoil[b](bad)
        v = judge(wf.hurdles(bad, cfg))
        assert v["verdict"] == "STOP" and v["missed"] == [a, b]
    # a loss of 50% passes, less than 15% a year does not
    bad = copy.deepcopy(res)
    bad["forms"]["safe form"].update({"largest_loss": 0.50, "return": 0.15})
    assert judge(wf.hurdles(bad, cfg))["verdict"] == "GO"
    bad["forms"]["safe form"].update({"return": 0.149})
    assert judge(wf.hurdles(bad, cfg))["missed"] == [2]
    with pytest.raises(ValueError):
        wf.verdict(h, {"must": [1, 2, 5, 6], "others": [3, 4, 7, 8], "others_missed_at_most": 1})
    # a figure that is missing is a miss, and 9 comes first
    bad = copy.deepcopy(res)
    bad["ranking_by_year"] = {}
    bad["checks"]["published"]["yearly"]["spread"] = np.nan
    v = judge(wf.hurdles(bad, cfg))
    assert v["verdict"] == "SUSPECT" and v["missed"] == [8, 9]
    # a main form that loses: no share of it counts as met
    bad = copy.deepcopy(res)
    bad["forms"]["main"].update({"return": -0.1, "before_costs": -0.05, "sharpe": -0.5})
    assert {1, 5, 6, 9} <= set(judge(wf.hurdles(bad, cfg))["missed"])
    # condition 3 of hurdle 9 is asked only if C is far above D
    bad = copy.deepcopy(res)
    bad["checks"]["ranking"]["p"] = 0.5
    assert judge(wf.hurdles(bad, cfg))["missed"] == [9]
    bad["ladder"]["steps"]["forecasts (C to D)"] = 0.5
    assert judge(wf.hurdles(bad, cfg))["verdict"] == "GO"


def test_figures_by_hand():
    days, none = pd.date_range("2022-01-08", periods=20), [0.0] * 17
    f = pd.DataFrame({"net": [0.01, -0.02, 0.03, *none], "price": [0.02, -0.02, 0.03, *none],
                      "funding": 0.0, "cost": [0.01, 0, 0, *none], "turn": 0.5}, days)
    got = wf.figures(f, days[0], days[-1])
    assert got["return"] == pytest.approx(0.001 * 365)
    assert got["largest_loss"] == pytest.approx(0.02)
    assert got["before_costs"] == pytest.approx(0.0015 * 365) and got["traded_a_day"] == 0.5
    assert got["sharpe"] == pytest.approx(0.001 / np.std(f["net"], ddof=1) * 365**0.5)
    x = pd.Series(1.0, pd.date_range("2022-01-08", "2022-01-25"))      # a Saturday to a Tuesday
    assert wf.weeks(x).index.strftime("%m-%d").tolist() == ["01-10", "01-17"]
