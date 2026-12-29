"""Tests of `ma_gmx_follow` on made-up rows only: ``python -m pytest -q test_follow.py``.

How often the whole program says which word, over many worlds: ``python words.py``. The commands
with their locks, on files in a small copy of the repository: ``python run.py dress <folder>``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

os.environ["QUANTDESK_STORE"] = "/nonexistent"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import book as bk  # noqa: E402
import follow as fo  # noqa: E402
import load  # noqa: E402
import lock  # noqa: E402
import report  # noqa: E402
import rules  # noqa: E402
import slow  # noqa: E402
import study  # noqa: E402
import world  # noqa: E402
from rules import DAY, STEP, ZERO, Calendar  # noqa: E402

LIST = rules.markets()
FIRST = {c: LIST.market[LIST.contract == c].iloc[0] for c in set(LIST.contract)}
COIN = np.array([world.NAMES.index(c) for c in LIST.contract])
AUTUMN = Calendar(pd.Timestamp("2023-12-31"))
WINTER = Calendar(pd.Timestamp("2024-03-31"))


def at(text: str) -> int:
    return int(pd.Timestamp(text).timestamp())


def bar(text: str) -> int:
    return (at(text) - ZERO) // STEP


def rows(*moves) -> load.Changes:
    """(account, contract, long, 'in' or 'out', dollars, time) in the order of the chain."""
    t = pd.DataFrame(
        [
            {
                "account": a,
                "block": at(time) * 4 + n % 1,
                "timestamp": at(time),
                "market": FIRST.get(c, c),
                "isLong": long,
                "type": "increase" if kind == "in" else "decrease",
                "sizeDeltaUsd": float(usd),
            }
            for n, (a, c, long, kind, usd, time) in enumerate(moves)
        ]
    )
    return load.changes_from([t])


def market(cal=AUTUMN, prices=None, funding=None, until=None) -> load.Market:
    """Flat at 100 unless `prices[contract]` says otherwise (a function of the bar)."""
    k = np.arange(1, cal.last_bar + 1)
    stamps = np.arange(96, cal.last_bar + 1, 96)

    def column(name):
        p = (prices or {}).get(name, lambda k: np.full(len(k), 100.0))(k)
        volume = np.ones(len(k))
        if until and name in until:
            volume[until[name] :] = 0  # flat bars without a trade go on
        rate = np.full(len(stamps), (funding or {}).get(name, 0.0))
        return k, p, volume, stamps, rate

    return load.market_from(cal, world.NAMES, column)


def follower(ch, mk, wait=60):
    t = fo.trades(fo.positions(ch), COIN, mk, wait)
    return fo.seated(t, fo.Places(t, mk.cal))


# ------------------------------------------------------------------ by hand


def test_small_case_by_hand():
    """Two accounts, one long and one short in bitcoin, one coin more: every dollar by hand."""
    price = {"BTCUSDT": lambda k: np.where(k >= bar("2023-10-04 12:00"), 110.0, 100.0)}
    mk = market(prices=price, funding={"BTCUSDT": 0.001})
    ch = rows(
        (1, "BTCUSDT", True, "in", 500, "2023-10-02 11:59:00"),  # 60 s before a close: that close
        (2, "BTCUSDT", False, "in", 900, "2023-10-03 11:59:01"),  # 59 s: the next one
        (2, "DOGEUSDT", True, "in", 900, "2023-10-03 12:10:00"),  # no place: left out
        (2, "BTCUSDT", False, "out", 900, "2023-10-05 23:58:30"),  # filled at 00:00, that day ends
        (1, "BTCUSDT", True, "out", 500, "2023-10-06 06:00:00"),
    )
    s = follower(ch, mk)
    assert s.entry.tolist() == [bar("2023-10-02 12:00"), bar("2023-10-03 12:05")]
    assert s.exit.tolist() == [bar("2023-10-06 00:00"), bar("2023-10-06 06:05")][::-1]
    b = bk.run(bk.candidates(s, {2: np.array([1, 0])}), mk)
    day = AUTUMN.day("2023-10-02")
    each = 1250.0
    fee = 6e-4  # 5 bp and 1 bp in bitcoin
    # day 1: buys 12.5 coins; stamp at 16:00 and at 24:00: 2 x 0.1% of 1,250
    want = [-each * fee - 2 * 1.25, 0, 0, 0, 0]
    # day 2: stamps at 8:00 only, then account 2 sells the same coins short: net zero, one order
    want[1] = -each * fee - 1.25
    # days 3 and 4: net zero. The short is closed at 00:00: 12.5 coins at 110 bought back
    want[3] = -1375 * fee
    # last day: long 12.5 coins to 06:05; the stamp of 00:00 belongs to day 4, no other comes
    want[4] = -1375 * fee
    assert np.allclose(b.net()[day : day + 5] * 25_000, want)
    assert b.orders[day : day + 5].tolist() == [1, 1, 0, 1, 1]
    assert b.net()[:day].any() == 0 and b.net()[day + 5 :].any() == 0
    # usual weights: 12.5 coins held for 12 of 24 hours on day 1, all to 12:05 on day 2
    w = [1250 * 144 / 288, 1250 * 145 / 288]
    usual = (w[0] + w[1]) / 28 / 25_000
    third = 0.10 - (0.001 * 100 + 2 * 0.001 * 110) / 100  # change and funding of 4 October
    assert np.isclose(b.usual(mk)[day + 2], usual * third)
    assert np.isclose(b.lead(mk)[day + 2], -usual * third)


def test_the_hundred_dollar_rule():
    """Stakes of 1,250 / 14 = 89 dollars wait until the difference is large enough."""
    mk = market()
    side = {"account": 0, "market": 0, "side": 1, "coin": 5, "open": False, "price": 100.0}
    t = pd.DataFrame(
        [
            {**side, "block": n, "month": 2, "entry": 20_000 + 10 * n, "exit": 21_000 + 10 * n}
            for n in range(3)
        ]
    ).assign(share=1 / 14)
    b = bk.run(bk.candidates(t, {2: np.array([0])}), mk)
    small = 1250 / 14
    # target 1, 2, 3, 2, 1, 0; held 0, 2, 2, 2, 2 -> difference 1 waits, at the end zero is sold
    assert b.orders.sum() == 2
    assert np.isclose(b.traded.sum(), 4 * small)
    assert np.isclose(b.cost.sum(), 4 * small * 9e-4)


def test_room_of_the_account():
    """Stakes in use never pass 25,000 dollars; what is left out is counted and never entered."""
    side = {"market": 0, "side": 1, "coin": 5, "open": False, "price": 100.0, "month": 2}
    t = pd.DataFrame(
        [
            {**side, "account": n, "block": n, "entry": 20_000 + n, "exit": 21_000 + n}
            for n in range(23)
        ]
    ).assign(share=1.0)
    b = bk.run(bk.candidates(t, {2: np.arange(23)}), market())
    assert len(b.followed) == 20 and b.left_out.sum() == 3
    assert np.isclose(b.gross.max(), 25_000)


def test_rows_of_one_block_and_small_rests():
    ch = rows(
        (1, "BTCUSDT", True, "in", 1000, "2023-10-02 01:00"),
        (1, "BTCUSDT", True, "out", 995, "2023-10-02 02:00"),  # 5 of 1,000: under 1%, closed
        (1, "BTCUSDT", True, "in", 60, "2023-10-02 03:00"),
        (1, "BTCUSDT", True, "out", 60, "2023-10-02 04:00"),  # file order: first the decrease
        (1, "BTCUSDT", True, "in", 100, "2023-10-02 04:00"),  # increases come first: 100 stay
        (1, "BTCUSDT", True, "out", 0, "2023-10-02 04:30"),  # size zero is no change
        (1, "BTCUSDT", True, "out", 99.5, "2023-10-02 05:00"),
    )
    p = fo.positions(ch)
    assert len(ch) == 6
    assert p.opened.tolist() == [at("2023-10-02 01:00"), at("2023-10-02 03:00")]
    assert p.closed.tolist() == [at("2023-10-02 02:00"), at("2023-10-02 05:00")]
    assert p.cut.tolist() == p.closed.tolist()


def test_halving_thirty_days_and_entry_only_after_the_close():
    mk = market()
    ch = rows(
        (1, "ETHUSDT", True, "in", 1000, "2023-10-02 01:00"),
        (1, "ETHUSDT", True, "out", 500, "2023-10-02 02:00"),  # half is not below half
        (1, "ETHUSDT", True, "in", 1500, "2023-10-02 03:00"),  # largest 2,000
        (1, "ETHUSDT", True, "out", 1001, "2023-10-02 04:00"),  # 999: out
        (1, "ETHUSDT", True, "in", 5000, "2023-10-02 05:00"),  # not entered again
        (1, "ETHUSDT", True, "out", 5999, "2023-10-02 06:00"),  # closed
        (1, "ETHUSDT", True, "in", 700, "2023-10-02 07:00"),  # new position
        (1, "ETHUSDT", True, "out", 700, "2023-12-20 00:00"),  # 30 days came first
        (2, "SOLUSDT", True, "in", 700, "2023-10-05 00:00:10"),
        (2, "SOLUSDT", True, "out", 700, "2023-10-05 00:03:30"),  # same bar: no trade
    )
    s = follower(ch, mk)
    assert s.entry.tolist() == [bar("2023-10-02 01:05"), bar("2023-10-02 07:05")]
    assert s.exit.tolist() == [bar("2023-10-02 04:05"), bar("2023-11-01 07:05")]


def test_a_short_that_doubles_is_closed_at_1_9():
    up = {"ETHUSDT": lambda k: 100 + np.maximum(k - bar("2023-10-10 00:00"), 0) * 0.5}
    mk = market(prices=up)
    ch = rows(
        (1, "ETHUSDT", False, "in", 1000, "2023-10-09 00:00"),
        (1, "ETHUSDT", False, "in", 1000, "2023-10-20 00:00"),  # adds: not entered again
        (2, "ETHUSDT", True, "in", 1000, "2023-10-09 00:00"),
    )
    s = follower(ch, mk)
    assert s.side.tolist() == [-1, 1]
    assert s.exit[0] == bar("2023-10-10 00:00") + 180 and mk.close[s.exit[0], s.coin[0]] == 190
    assert not s.open[0] and s.exit[1] == s.entry[1] + 30 * DAY
    b = bk.run(bk.candidates(s[:1], {2: np.array([0])}), mk)
    cost = 1250 * (1 + 1.9) * 6e-4
    assert np.isclose(b.net().sum() * 25_000, -0.9 * 1250 - cost)


def test_a_position_over_the_turn_of_the_month():
    """It keeps place and stake, and is held to its own end when the account is not chosen again."""
    mk = market(prices={"SOLUSDT": lambda k: 100 + k * 0.001})
    ch = rows(
        # September: two open at a time, so two places in October; October alone gives one
        (1, "BTCUSDT", True, "in", 100, "2023-09-02 00:00"),
        (1, "ETHUSDT", True, "in", 100, "2023-09-02 01:00"),
        (1, "SOLUSDT", True, "in", 100, "2023-09-02 02:00"),
        (1, "BTCUSDT", True, "out", 100, "2023-09-03 00:00"),
        (1, "ETHUSDT", True, "out", 100, "2023-09-03 00:00"),
        (1, "SOLUSDT", True, "out", 100, "2023-09-03 00:00"),
        (1, "SOLUSDT", True, "in", 100, "2023-10-31 23:59:30"),  # by the block: October
        (1, "ETHUSDT", True, "in", 100, "2023-11-02 00:00"),  # second place, free
        (1, "BTCUSDT", True, "in", 100, "2023-11-03 00:00"),  # both taken
        (1, "SOLUSDT", True, "out", 100, "2023-11-09 00:00"),
    )
    s = follower(ch, mk)
    s = s[s.month >= 2]
    assert s.month.tolist() == [2, 3] and s.share.tolist() == [0.5, 0.5]
    assert s.entry.iloc[0] == bar("2023-11-01 00:05")
    b = bk.run(bk.candidates(s, {2: np.array([0]), 3: np.array([], int)}), mk)
    assert b.followed.usd.tolist() == [625.0]  # opened in October; November's is not followed
    held = np.flatnonzero(b.gross)
    assert held[0] == AUTUMN.day("2023-11-01") and held[-1] == AUTUMN.day("2023-11-09")
    assert b.net()[AUTUMN.day("2023-11-05")] > 0


def test_places_do_not_change_for_open_positions():
    """A second account: one place in October, a position over the turn, two places in November."""
    mk = market()
    moves = [(1, "SOLUSDT", True, "in", 100, "2023-10-30 00:00")]
    for d in (5, 10, 15):  # October: one, two and three at once, the middle one is two
        for h, c in enumerate(("BTCUSDT", "ETHUSDT", "ADAUSDT")):
            moves.append((1, c, True, "in", 100, f"2023-10-{d:02d} 0{h}:00"))
            moves.append((1, c, True, "out", 100, f"2023-10-{d + 1:02d} 00:00"))
    moves += [
        (1, "ETHUSDT", True, "in", 100, "2023-11-02 00:00"),
        (1, "SOLUSDT", True, "out", 100, "2023-11-03 00:00"),
        (1, "DOGEUSDT", True, "in", 100, "2023-11-04 00:00"),
    ]
    s = follower(rows(*sorted(moves, key=lambda m: m[5])), mk)
    last = s[s.entry >= bar("2023-10-30 00:00")]
    # the whole stake is in SOL until 3 November: a half does not fit although a place is free
    assert last.share.tolist() == [1.0, 0.5]
    assert last.entry.tolist() == [bar("2023-10-30 00:05"), bar("2023-11-04 00:05")]


def test_an_account_that_stops():
    """Its position runs 30 days, its stake then lies idle, and it is minus its usual weights."""
    up = {"BTCUSDT": lambda k: 100 * np.exp(k * 1e-5)}
    mk = market(prices=up)
    s = follower(rows((1, "BTCUSDT", True, "in", 100, "2023-10-02 00:00")), mk)
    x = fo.leads(s, np.array([0]), mk)
    end = AUTUMN.day("2023-11-01")
    assert s.exit[0] == bar("2023-11-01 00:05")
    assert (x.gross[0, end + 1 : end + 28] < 0).all() and not x.gross[0, end + 30 :].any()
    assert not x.counts[0, end + 30 :].any() and x.counts[0, end + 28]
    b = bk.run(bk.candidates(s, {m: np.array([0]) for m in (2, 3, 4)}), mk)
    assert not b.gross[end + 1 :].any() and not b.net()[end + 1 :].any()


def test_a_coin_without_a_bar():
    late = bar("2023-11-01 00:00")
    mk = market(until={"DOGEUSDT": late})
    c = world.NAMES.index("DOGEUSDT")
    assert mk.ends[c] == late and not mk.bar[late + 1 :, c].any() and mk.close[-1, c] == 100
    ch = rows(
        (1, "DOGEUSDT", True, "in", 100, "2023-10-20 00:00"),  # held at the end of the contract
        (2, "DOGEUSDT", True, "in", 100, "2023-11-02 00:00"),  # no bar: cash, never entered
        (3, "0xnot-in-the-list", True, "in", 100, "2023-10-02 00:00"),
        (4, "BTCUSDT", True, "in", 100, "2023-10-02 00:00"),
    )
    s = follower(ch, mk)
    assert s.account.tolist() == [0, 3] and s.exit[0] == late and not s.open[0]


def test_an_open_position_at_the_end():
    """End of 2024: marked, no cost. End of the read: closed at the last bar with its cost."""
    mk = market(prices={"BTCUSDT": lambda k: 100 + k * 0.001})
    s = follower(rows((1, "BTCUSDT", True, "in", 100, "2023-12-20 00:00")), mk)
    t = bk.candidates(s, {4: np.array([0])})
    marked, closed = bk.run(t, mk), bk.run(t, mk, close_at_end=True)
    assert np.allclose(marked.gain, closed.gain)
    end = 1250 / s.price[0] * mk.close[-1, s.coin[0]] * 6e-4
    assert np.isclose(closed.cost.sum() - marked.cost.sum(), end)
    assert np.isclose(closed.cost[-1].sum(), end)


def test_the_loan():
    """Twice the stakes; closed for good at the first close at which the account is worth 5% of
    what it holds. Longs in a fall from 100: worth 25,000 - 500 coins x fall."""
    fall = {"BTCUSDT": lambda k: 100 - np.maximum(k - bar("2023-10-10 00:00"), 0) * 0.01}
    mk = market(prices=fall)
    side = {"market": 0, "side": 1, "coin": mk.bitcoin, "open": True, "price": 100.0, "month": 2}
    one = bar("2023-10-05 00:00")
    t = pd.DataFrame(
        [{**side, "account": n, "block": n, "entry": one, "exit": mk.last} for n in range(20)]
    ).assign(share=1.0)
    kw = {"stake": 2500, "room": 50_000, "floor": 0.05}
    b = bk.run(bk.candidates(t, {2: np.arange(20)}), mk, **kw)
    fee = 50_000 * 6e-4
    k = np.arange(mk.last + 1)
    price = np.r_[np.nan, fall["BTCUSDT"](k[1:])]
    worth = 25_000 - fee - 500 * (100 - price)
    end = int(np.flatnonzero(worth <= 0.05 * 500 * price)[0])
    assert b.closed_out == end
    want = worth[end] - 500 * price[end] * 6e-4
    assert np.isclose(25_000 * (1 + b.net().sum()), want)
    assert not b.gross[(end - 1) // DAY + 1 :].any()
    # the account counts from the day asked for: nothing lost before
    later = bk.run(bk.candidates(t, {2: np.arange(20)}), mk, **kw, floor_from=(end - 1) // DAY + 1)
    assert later.closed_out > end


# ------------------------------------------------------------------ against the slow program


@pytest.mark.parametrize("seed", [1, 2])
def test_against_a_slow_program(seed):
    """The same rules written a second time, bar by bar: trades, lists, leads, book."""
    plan = world.Plan(slow=30, fast=4, casual=4, swing=4.0)  # wild coins, so that shorts double
    ch, mk = world.made_up(AUTUMN, plan, seed)
    t = fo.trades(fo.positions(ch), COIN, mk)
    s = fo.seated(t, fo.Places(t, AUTUMN))
    who = np.arange(len(ch.ids))
    x = fo.leads(s, who, mk)
    every, stops = {}, 0
    for i in who:
        tr = slow.follower(ch, i, COIN, mk)
        mine = t[t.account == i]
        assert mine.entry.tolist() == [y["entry"] for y in tr]
        ends = [mk.last if y["exit"] is None else y["exit"] for y in tr]
        assert mine.exit.tolist() == ends
        stops += sum(y["exit"] not in (None, y["out"], y["entry"] + 30 * DAY) for y in tr)
        every[i] = slow.list_of(tr, mk)
        assert np.allclose(s[s.account == i].share, [y["share"] for y in every[i]])
        if i % 4 == 0:
            net, lead, _ = slow.replay(every[i], mk, 1.0, 1.0, 0.0, False)
            assert np.allclose(x.net[i], lead, atol=1e-12)
    assert stops > 0
    rng = np.random.default_rng(seed)
    chosen = {m: rng.permutation(who)[:25] for m in AUTUMN.judged}
    b = bk.run(bk.candidates(s, chosen), mk, room=9000.0, close_at_end=True)
    follow = [
        (y["entry"], y["block"], chosen[y["month"]].tolist().index(i), y["market"], y["side"], y)
        for i in who
        for y in every[i]
        if y["month"] in chosen and i in chosen[y["month"]]
    ]
    follow = [f[-1] for f in sorted(follow, key=lambda f: f[:5])]
    net, lead, left = slow.replay(follow, mk, 1250.0, 9000.0, 100.0, True)
    assert left == b.left_out.sum() > 0
    assert np.allclose(b.net() * 25_000, net * 9000, atol=1e-7)
    assert np.allclose(b.lead(mk) * 25_000, lead * 9000, atol=1e-7)
    # by position the same dollars, but for netting
    each = bk.by_position(b, mk, 0, AUTUMN.days, True).sum()
    assert net.sum() * 9000 >= each - 1e-6 and np.isclose(net.sum() * 9000, each, rtol=0.05)


# ------------------------------------------------------------------ no look at what comes later


def test_look_ahead():
    """Rows and prices after a decision are thrown away and made anew: score, choice and every
    earlier day stay the same to the last digit that matters."""
    plan = world.Plan(slow=500, fast=60, casual=20, skilled=0.2, p=0.7)
    cut = pd.Timestamp("2024-02-01")
    m, d = WINTER.month(cut), WINTER.day(cut)
    old, new = world.walk(WINTER, plan, 5), world.walk(WINTER, plan, 6)

    def column(name):
        k, p, v, stamp, r = old(name)
        _, p2, _, _, r2 = new(name)
        n = d * DAY
        p2 = p2 * p[n - 1] / p2[n - 1]
        return k, np.r_[p[:n], p2[n:]], v, stamp, np.where(stamp <= n, r, r2)

    mk = load.market_from(WINTER, world.NAMES, old)
    mk2 = load.market_from(WINTER, world.NAMES, column)
    t = world.rows(WINTER, plan, 5, mk)
    other = world.rows(WINTER, plan, 9, mk2)
    edge = cut.timestamp()
    t2 = pd.concat([t[t.timestamp < edge], other[other.timestamp >= edge]])
    a = study.Study(study.Accounts(load.changes_from([t]), WINTER), mk)
    b = study.Study(study.Accounts(load.changes_from([t2]), WINTER), mk2)
    ids = [np.unique(x.account) for x in (t, t2)]
    for i in WINTER.judged:
        if i > m:
            break
        assert (ids[0][a.ranking[i]] == ids[1][b.ranking[i]]).all()
        assert np.allclose(a.scores(i), b.scores(i), atol=1e-12)
    assert not np.allclose(a.scores(m + 1)[:50], b.scores(m + 1)[:50])
    x, y = a.book(), b.book()
    assert np.allclose(x.net()[:d], y.net()[:d], atol=1e-12)
    assert np.allclose(x.lead(mk)[:d], y.lead(mk2)[:d], atol=1e-12)
    assert np.allclose(bk.trend(x, mk)[:d], bk.trend(y, mk2)[:d], atol=1e-12)
    assert not np.allclose(x.net()[d:], y.net()[d:])
    early = a.leads.rows(a.eligible[m]), b.leads.rows(b.eligible[m])
    assert np.allclose(a.leads.net[early[0], :d], b.leads.net[early[1], :d], atol=1e-12)
    # and the short data end where the long ones go on
    short = Calendar(cut - pd.Timedelta(days=1))
    mk3 = load.market_from(short, world.NAMES, old)
    c = study.Study(study.Accounts(load.changes_from([t[t.timestamp < edge]]), short), mk3)
    assert np.allclose(c.book().net(), x.net()[:d], atol=1e-12)


@pytest.mark.parametrize("wait", [60, 3600])
def test_no_fill_before_its_time(wait):
    ch, mk = world.made_up(AUTUMN, world.Plan(slow=300, fast=100), 3)
    p = fo.positions(ch)
    t = fo.trades(p, COIN, mk, wait).merge(
        p.assign(side=np.where(p.long, 1, -1)), on=["account", "market", "side", "block"]
    )
    into = ZERO + t.entry * STEP - t.opened
    assert into.min() >= wait and into.max() < wait + STEP
    out = (ZERO + t.exit * STEP - t.cut)[(t.cut >= 0) & ~t.open & (t.exit - t.entry < 30 * DAY)]
    by_price = mk.close[t.exit, t.coin] >= 1.9 * t.price
    assert out[~by_price].min() >= wait and out.max() < wait + STEP


# ------------------------------------------------------------------ skill, no skill, a market


def test_an_always_long_holder_has_no_lead():
    """Coins that treble in a year: much money, and no lead once the usual weights are filled."""
    plan = world.Plan(drift=1.1, funding=0.0)
    mk = world.made_market(WINTER, plan, 4)
    moves = []
    for a, c in enumerate(("BTCUSDT", "ETHUSDT", "SOLUSDT", "DOGEUSDT", "LINKUSDT")):
        for d in pd.date_range("2023-08-01 06:00", "2024-03-20", freq="20D"):
            moves.append((a, c, True, "in", 100, str(d)))
            moves.append((a, c, True, "out", 100, str(d + pd.Timedelta(days=20, minutes=-30))))
    s = follower(rows(*moves), mk)
    x = fo.leads(s, np.arange(5), mk)
    full = slice(29, WINTER.days - 12)
    days = full.stop - full.start
    result = fo.leads(s.assign(share=s.share), np.arange(5), mk).gross[:, :28].sum(axis=1)
    assert result.mean() > 0  # before the weights are filled the market looks like a lead
    year = x.gross[:, full].sum(axis=1) * 365 / days
    held = mk.move[full][:, [mk.names.index(c) for c in ("BTCUSDT", "ETHUSDT", "SOLUSDT")]]
    assert held.sum(axis=0).mean() * 365 / days > 0.6
    assert abs(year.mean()) < 0.06


def test_planted_skill_is_found_at_its_size():
    """Every account takes the right side in 70 of 100: the book must earn, before costs, what was
    planted in the positions it followed, stake by stake."""
    plan = world.Plan(slow=900, fast=50, casual=20, skilled=1.0, p=0.7, funding=0.0)
    ch, mk = world.made_up(WINTER, plan, 11)
    s = study.Study(study.Accounts(ch, WINTER), mk)
    b = s.book()
    t = b.followed[~b.followed.open]
    # what the account's own holding time gave, the follower's exit may come earlier (half sold)
    move = np.abs(mk.close[t.exit, t.coin] / t.price - 1)
    planted = (t.usd * move * 0.4).sum()
    error = np.sqrt(((t.usd * move) ** 2 * 4 * 0.7 * 0.3).sum())
    got = (t.usd * t.side * (mk.close[t.exit, t.coin] / t.price - 1)).sum()
    assert planted > 5 * error
    assert abs(got - planted) < 3 * error + 0.05 * planted
    assert np.isclose(got, bk.by_position(b, mk, 0, WINTER.days, False)[t.index].sum(), rtol=0.2)
    d = slice(WINTER.day("2023-10-29"), None)
    lead = (b.gain.sum(axis=1) / 25_000 - b.usual(mk))[d].sum() * 25_000
    days = np.isin(np.arange(WINTER.days), np.arange(WINTER.days)[d])
    inside = bk.by_position(b, mk, d.start, int(days.sum()), False).sum() + b.cost[d].sum()
    assert np.isclose(lead, inside, rtol=0.25)  # the usual weights take next to nothing of it


def test_no_skill_gives_no_lead_but_the_costs():
    leads, costs, ranks = [], [], []
    for seed in range(3):
        ch, mk = world.made_up(WINTER, world.Plan(slow=900, fast=50, casual=20), 40 + seed)
        s = study.Study(study.Accounts(ch, WINTER), mk)
        b, d = s.book(), slice(WINTER.day("2023-10-29"), None)
        leads.append(b.lead(mk)[d].mean() * 365)
        costs.append(b.cost[d].sum() / 25_000 / (WINTER.days - d.start) * 365)
        ranks += [study.rank_correlation(*s.values(m)) for m in WINTER.judged]
    assert abs(np.mean(leads) + np.mean(costs)) < 3 * 0.15 / (3 * 155 / 365) ** 0.5
    assert abs(np.mean(ranks)) < 0.05


# ------------------------------------------------------------------ choice and statistics


def test_score_by_hand():
    x = np.zeros((2, AUTUMN.days))
    on = np.zeros_like(x, bool)
    x[0, 60], x[1, 58:61] = 0.02, 0.01  # 30 September; 28 to 30 September
    on[0, 60], on[1, 58:61] = True, True
    s2 = (0.02**2 + 3 * 0.01**2) / 4
    want = [0.02 / (0.02**2 + 20 * s2) ** 0.5, 0.03 / (3 * 0.01**2 + 20 * s2) ** 0.5]
    assert np.allclose(fo.score(x, on, 2, AUTUMN), want)  # all three look-backs hold these days
    x[0, 5], on[0, 5] = -0.02, True  # August: only for 4 and 6 months from November on
    short, long = [], []
    for back in (2, 4, 6):
        lo = AUTUMN.first_day(max(3 - back, 0))
        v = np.where(on[:, lo:92], x[:, lo:92], 0)
        sq = (v**2).sum(axis=1)
        (short if back == 2 else long).append(
            v.sum(axis=1) / (sq + 20 * sq.sum() / on[:, lo:92].sum()) ** 0.5
        )
    assert np.allclose(fo.score(x, on, 3, AUTUMN), np.mean(short + long, axis=0))


def test_gate_a_by_hand():
    """Mean lead of the month of the 50 the book follows less that of all others."""
    ch, mk = world.made_up(WINTER, world.Plan(slow=900, fast=50, casual=20, spread=0.05), 21)
    s = study.Study(study.Accounts(ch, WINTER), mk)
    f, gaps, kept, total = s.step_a(), [], [], {}
    for m in WINTER.judged:
        lo, hi = WINTER.first_day(m), WINTER.first_day(m + 1)
        y = {a: s.leads.net[s.leads.at[a], lo:hi].sum() for a in s.eligible[m].tolist()}
        order = sorted(y, key=lambda a: (-dict(zip(s.eligible[m], s.scores(m), strict=True))[a], a))
        assert order[:50] == s.chosen()[m].tolist()
        gaps.append(np.mean([y[a] for a in order[:50]]) - np.mean([y[a] for a in order[50:]]))
        kept.append((order, y))
        for a in order[:50]:
            total[a] = total.get(a, 0.0) + y[a]
    top = max(total, key=total.get)
    less = [
        np.mean([y[a] for a in o[:50] if a != top]) - np.mean([y[a] for a in o[50:]])
        for o, y in kept
    ]
    assert np.isclose(f["the same without the account that adds most"], np.mean(less))
    assert np.allclose([x["best less the rest"] for x in f["months"]], gaps, atol=1e-14)
    assert np.isclose(f["best less the rest"], np.mean(gaps))
    assert f["gate"] == 0.005 and f["passed"] == (np.mean(gaps) >= 0.005)


def test_every_coin_is_checked_when_any_target_changes():
    """89 dollars of ether wait; the price rises by a fifth; ether is bought when bitcoin moves."""
    mk = market(prices={"ETHUSDT": lambda k: np.where(k >= 20_100, 120.0, 100.0)})
    ether, side = world.NAMES.index("ETHUSDT"), {"market": 0, "side": 1, "open": False}
    t = pd.DataFrame(
        [
            {**side, "account": 0, "coin": ether, "entry": 20_000, "exit": 25_000, "share": 1 / 14},
            {**side, "account": 1, "coin": mk.bitcoin, "entry": 20_400, "exit": 25_000, "share": 1},
        ]
    ).assign(price=100.0, month=2, block=[1, 2])
    b = bk.run(bk.candidates(t, {2: np.array([0, 1])}), mk)
    held = b.weight[:, ether] > 0
    first = 20_400 // DAY  # not on the day of the rise, on that of the other coin's order
    assert not held[:first].any() and held[first]
    assert np.isclose(b.traded.sum(), 2 * 1250 + 2 * 1250 / 14 * 1.2)


def test_ranking_and_eligibility():
    assert fo.ranked(np.array([3, 5, 8, 9]), np.array([0.1, -2, 0.1, 0.4])).tolist() == [9, 3, 8, 5]
    moves = []
    for a, (days, usd, hours) in enumerate(
        [(5, 2000, 12), (5, 2000, 11), (4, 9000, 12), (5, 900, 12)]
    ):
        for d in range(days):
            start = pd.Timestamp(f"2023-09-{3 + 2 * d:02d}")
            moves.append((a, "BTCUSDT", True, "in", usd / 2, str(start)))
            moves.append(
                (a, "BTCUSDT", True, "out", usd / 2, str(start + pd.Timedelta(hours=hours)))
            )
    ch = rows(*moves)
    ok = fo.eligible(fo.positions(ch), fo.busy(ch, AUTUMN), AUTUMN)
    assert ok[2].tolist() == [0] and ok[3].tolist() == []


def test_weeks_and_word():
    dates = pd.date_range("2025-01-01", "2026-11-30")
    first, n = study.whole_weeks(dates)
    assert (str(dates[first].date()), str(dates[first + 7 * n - 1].date()), n) == (
        "2025-01-06",
        "2026-11-29",
        99,
    )
    import statsmodels.api as sm

    x = np.random.default_rng(1).normal(0.001, 0.01, len(dates))
    got = study.by_weeks(x, dates)
    w = x[first : first + 7 * n].reshape(n, 7).sum(axis=1)
    fit = sm.OLS(w, np.ones(n)).fit(
        cov_type="HAC", cov_kwds={"maxlags": 4, "use_correction": False}
    )
    assert np.isclose(got["t"], fit.tvalues[0]) and np.isclose(got["year"], w.mean() * 365 / 7)
    up, down = {"year": 0.2, "p": 0.04}, {"year": 0.0, "p": 0.5}
    assert study.word(up, 0.1) == "SHOWN" and study.word(up, -0.1) == "NOT SHOWN"
    assert study.word({**up, "p": 0.06}, 0.1) == "NOT SHOWN" and study.word(down, 9) == "AGAINST"
    assert np.isclose(study.largest_loss(np.array([-0.1, 0.3, -0.2, -0.1, 0.5])), -0.3)


def test_twins_are_counted():
    moves = []
    for d in range(6):
        day = f"2023-09-{3 + 2 * d:02d}"
        for a, second in ((1, 0), (2, 59 if d < 5 else 61), (3, 30 if d < 2 else 200)):
            moves.append(
                (a, "BTCUSDT", True, "in", 100, f"{day} 00:{second // 60:02d}:{second % 60:02d}")
            )
            moves.append(
                (a, "BTCUSDT", True, "out", 100, f"{day} 12:{second // 60:02d}:{second % 60:02d}")
            )
    pos = fo.positions(rows(*moves))
    assert fo.twins(pos, np.array([0, 1, 2]), 2, AUTUMN) == 1


# ------------------------------------------------------------------ locks


def test_files_and_rows_of_2025_are_refused(monkeypatch):
    monkeypatch.setattr(lock, "last_freeze", lambda: None)
    for name in ("changes_2025-01.parquet", "BTCUSDT-5m-2026-11.zip"):
        with pytest.raises(lock.Locked, match="not frozen"):
            lock.may_open(Path(name))
    with pytest.raises(lock.Locked, match="after the last month"):
        lock.may_open(Path("BTCUSDT-5m-2026-12.zip"))
    with pytest.raises(lock.Locked, match="no month"):
        lock.may_open(Path("BTCUSDT.zip"))
    ok = Path("changes_2024-12.parquet")
    assert lock.may_open(ok) == ok
    lock.refuse_late([at("2024-12-01"), at("2024-12-31 23:59:59")], ok)
    for late in ("2025-01-01", "2024-11-30"):
        with pytest.raises(lock.Locked, match="outside its month"):
            lock.refuse_late([at("2024-12-05"), at(late)], ok)


def test_the_files_the_steps_ask_for():
    names = [p.name for p in load.change_files(rules.dev())]
    assert names[-1] == "changes_2024-12.parquet" and len(names) == 17
    assert len(load.change_files(rules.read())) == 40


def test_nothing_runs_without_the_freeze(monkeypatch):
    monkeypatch.setattr(lock, "last_freeze", lambda: None)
    for name in lock.STEPS:
        with pytest.raises(lock.Locked):
            report.step(name)
    with pytest.raises(lock.Locked):
        lock.enter("somebody; order: somewhere")
