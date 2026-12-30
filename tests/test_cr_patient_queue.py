# ruff: noqa: E501
"""crypto-r06, step 1, on made-up books: each rule of the queue by hand for a purchase and the mirrored sale, a slow plain twin of the
replay, and the figures on made-up orders without and with a planted effect. No real quote or trade is read."""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts/research/center/crypto"))
import r06_queue as q  # noqa: E402

HOUR = 3_600_000
CAU, KIN = 0, 1                                            # bounds; sizes: 0 = 10 coins, 1 = 50 coins at a price of 100


def raw(quotes, trades, moments=1, **k):
    quotes, trades = quotes or [(0, 1, 1, 2, 1)], trades or [(-9, 1.0, 1.0, True)]
    return q.replay([np.array(v) for v in zip(*quotes, strict=True)], [np.array(v) for v in zip(*trades, strict=True)], 0, moments, **k)


def flip(quotes, trades):
    """Mirror at 100: purchases become sales."""
    return [(t, 200 - a, aq, 200 - b, bq) for t, b, bq, a, aq in quotes], [(t, 200 - p, v, not s) for t, p, v, s in trades]


def go(quotes, trades, form=0, size=0, **k):
    """Filled part of the purchase (cautious, kinder), after checking that the mirrored sale says the same."""
    x, y = raw(quotes, trades, **k), raw(*flip(quotes, trades), **k)
    for n in ("filled", "took", "crossed"):
        np.testing.assert_allclose(x[n][:, 0], y[n][:, 1], atol=1e-12)
    for n in ("touched", "beyond", "takes"):
        assert (x[n][:, 0] == y[n][:, 1]).all()
    np.testing.assert_allclose(x["cost"][:, 0] * x["mid"][:, 0, None, None, None], y["cost"][:, 1] * y["mid"][:, 1, None, None, None], atol=2e-4)
    return x["filled"][0, 0, form, size], x


Q = (0, 100.0, 80.0, 100.1, 50.0)                          # 80 coins at 100, offer 100.1; arrives at 1000
SELL, BUY = True, False


def at(t, shown, bid=100.0, ask=100.1):
    return (t, bid, float(shown), ask, 50.0)


def test_joins_the_back_and_is_eaten_by_trades():
    f, x = go([Q], [(5000, 100.0, 80.0, SELL)])
    assert (f == 0).all()                                  # exactly those ahead of us
    assert x["touched"][0, 0] and not x["beyond"][0, 0] and not x["takes"][0, 0]
    late = 100.1 / 100.05 - 1 + 5e-4
    assert x["cost"][0, 0, 0] == pytest.approx(late) and x["cost_beyond"][0, 0] == pytest.approx(late)
    assert x["cost_touched"][0, 0] == pytest.approx(100 / 100.05 - 1 + 2e-4)
    f, x = go([Q], [(5000, 100.0, 60.0, SELL), (6000, 100.0, 30.0, SELL)])
    assert (f == 1).all() and x["cost"][0, 0, 0, 0] == pytest.approx(100 / 100.05 - 1 + 2e-4)


def test_part_filled_pays_both_prices():
    f, x = go([Q], [(5000, 100.0, 84.0, SELL)])
    assert f == pytest.approx([.4, .4])
    assert x["cost"][0, 0, 0, 0, 0] == pytest.approx(.4 * (100 / 100.05 - 1 + 2e-4) + .6 * (100.1 / 100.05 - 1 + 5e-4))
    assert x["filled"][0, 0, 0, 1] == pytest.approx([4 / 50] * 2)


def test_only_the_other_side_counts_at_our_price_and_anyone_beyond():
    assert (go([Q], [(5000, 100.0, 500.0, BUY)])[0] == 0).all()
    f, x = go([Q], [(5000, 99.9, 0.1, BUY)], size=1)
    assert (f == 1).all() and x["beyond"][0, 0]
    assert x["cost_beyond"][0, 0] == pytest.approx(100 / 100.05 - 1 + 2e-4)


def test_trades_until_the_arrival_do_not_count():
    assert (go([Q], [(1000, 100.0, 500.0, SELL)])[0] == 0).all()
    assert (go([Q], [(1000, 99.0, 500.0, SELL)])[0] == 0).all()
    assert (go([Q], [(1001, 100.0, 500.0, SELL)])[0] == 1).all()


def test_queue_is_that_of_the_arrival_not_of_the_moment():
    assert (go([Q, at(900, 300)], [(5000, 100.0, 90.0, SELL)])[0] == 0).all()
    assert (go([Q, at(1000, 20)], [(5000, 100.0, 30.0, SELL)])[0] == 1).all()
    f, _ = go([Q, at(1001, 20)], [(1200, 100.0, 30.0, SELL)])       # a cut by a quote only after the half second
    assert f[CAU] == 0 and f[KIN] == 1


def test_cancellations_cautious_and_in_proportion():
    b = [Q, at(2000, 200), at(3000, 100)]                  # 120 join behind us, then half of all leave
    f, _ = go(b, [(5000, 100.0, 45.0, SELL)])
    assert f[CAU] == 0 and f[KIN] == pytest.approx(.5)     # cautious 80 ahead; in proportion 40
    f, _ = go(b, [(5000, 100.0, 90.0, SELL)])
    assert f == pytest.approx([1, 1])
    f, _ = go(b + [at(4000, 30)], [(5000, 100.0, 34.0, SELL)])
    assert f == pytest.approx([.4, 1])                     # never more than the 30 shown; in proportion 12


def test_shrinking_by_trades_is_no_cancellation():
    b = [Q, at(5000, 50)]                                  # 30 traded in the same millisecond: 50 left, all ahead of us
    f, _ = go(b, [(5000, 100.0, 30.0, SELL), (6000, 100.0, 52.0, SELL)])
    assert f == pytest.approx([.2, .2])


def test_h1_quote_before_the_trade_is_not_counted_twice():
    b = [(0, 100.0, 800.0, 100.1, 50.0), at(5000, 500)]
    for lag, cau in ((100, 0), (250, 0), (251, 1)):        # the trade of 300 seen in the quote first; then 480 more
        f, _ = go(b, [(5000 + lag, 100.0, 300.0, SELL), (9000, 100.0, 480.0, SELL)])
        assert f[CAU] == cau, lag                          # 500 ahead, 480 do not reach us; past 250 ms it counts twice
        assert f[KIN] == 1                                 # the kinder bound has no such guard


def test_h1_takes_the_largest_on_both_sides():
    b = [Q, at(3000, 10), at(3499, 80), at(6000, 10), at(6501, 80)]
    assert go(b[:3], [(5000, 100.0, 85.0, SELL)])[0][CAU] == pytest.approx(.5)       # 10 was shown for less than half a second: no cut
    assert go(b, [(9000, 100.0, 15.0, SELL)])[0][CAU] == pytest.approx(.5)           # longer: cut to 10
    assert go(b, [(6250, 100.0, 15.0, SELL)])[0][CAU] == 0                           # at equal times the trade comes first
    assert go(b, [(6251, 100.0, 15.0, SELL)])[0][CAU] == pytest.approx(.5)


def test_level_gone_and_shown_again():
    b = [Q, (2000, 100.1, 5.0, 100.2, 50.0), at(4000, 300)]
    f, _ = go(b, [(3000, 100.0, 20.0, SELL), (5000, 100.0, 64.0, SELL)])             # held 80, eaten 20 while hidden
    assert f == pytest.approx([.4, .4])
    b[2] = at(4000, 30)
    f, _ = go(b, [(5000, 100.0, 34.0, SELL)])
    assert f == pytest.approx([.4, .4])
    f, _ = go(b, [(4000, 100.0, 34.0, SELL)])              # the trade comes before the quote that shows us again
    assert (f == 0).all()
    f, _ = go(b + [at(4200, 60)], [(5000, 100.0, 34.0, SELL)])                       # back with 30, 60 within 250 ms
    assert f == pytest.approx([0, .4])


def test_best_price_gone_past_us_on_arrival():
    b = [Q, (900, 100.1, 5.0, 100.2, 50.0), at(4000, 40), at(6000, 400)]
    f, x = go(b, [(3000, 100.0, 500.0, SELL), (8000, 100.0, 44.0, SELL)])            # sellers before we are the best do not help
    assert f == pytest.approx([.4, .4]) and x["touched"][0, 0]
    assert (go(b[:2], [(3000, 100.0, 500.0, SELL)])[0] == 0).all()
    assert (go(b[:2], [(3000, 99.9, 1.0, SELL)])[0] == 1).all()
    b[2] = (4000, 99.9, 70.0, 100.1, 50.0)                 # the bid falls below us: nobody ahead
    assert (go(b[:3], [(4001, 100.0, 10.0, SELL)])[0] == 1).all()


def test_better_than_all_others_nobody_ahead():
    b = [Q, (900, 99.9, 70.0, 100.1, 50.0), at(3000, 500)]
    f, _ = go(b, [(5000, 100.0, 4.0, SELL)])
    assert f == pytest.approx([.4, .4])                    # who comes to our price later stands behind us
    f, _ = go([Q, (3000, 99.9, 70.0, 100.1, 50.0)], [(5000, 100.0, 4.0, SELL)])      # those ahead cancelled
    assert f == pytest.approx([.4, .4])
    f, _ = go([Q, (3000, 99.9, 70.0, 100.1, 50.0)], [(3100, 100.0, 4.0, SELL)])
    assert f == pytest.approx([0, .4])                     # H1 holds the cautious queue for a moment


def test_other_side_at_our_price_takes_on_arrival():
    for ask in (100.0, 99.8):
        f, x = go([Q, (1000, 99.7, 5.0, ask, 50.0), (2000, 100.0, 80.0, 100.1, 50.0)], [(5000, 99.0, 500.0, SELL)])
        assert (f == 0).all() and x["takes"][0, 0] and (x["took"][0, 0, 0] == 1).all()
        assert x["cost"][0, 0, 0] == pytest.approx(ask / 100.05 - 1 + 5e-4)
        assert x["cost_touched"][0, 0] == x["cost_beyond"][0, 0] == pytest.approx(ask / 100.05 - 1 + 5e-4)


def test_h2_the_other_side_comes_to_us_without_a_trade():
    b = [Q, (4000, 99.9, 5.0, 100.0, 50.0), at(9000, 80)]
    f, x = go(b, [(3000, 100.0, 84.0, SELL)])
    assert (f == 1).all() and x["crossed"][0, 0, 0, 0] == pytest.approx([.6, .6])
    assert x["cost"][0, 0, 0] == pytest.approx(100 / 100.05 - 1 + 2e-4)
    f, x = go(b, [(4000, 99.9, 1.0, SELL)])                # at equal times the trade comes first
    assert (f == 1).all() and (x["crossed"][0, 0, 0] == 0).all()
    f, x = go([Q, (HOUR, 99.9, 5.0, 100.0, 50.0)], [])     # at the end of the hour it is the price of the remainder
    assert (f == 0).all() and x["cost"][0, 0, 0] == pytest.approx(100 / 100.05 - 1 + 5e-4)


def test_end_of_the_hour():
    assert (go([Q], [(HOUR - 1, 100.0, 90.0, SELL)])[0] == 1).all()
    assert (go([Q], [(HOUR, 99.0, 90.0, SELL)])[0] == 0).all()
    f, x = go([Q, (HOUR, 101.0, 5.0, 101.2, 5.0), (HOUR + 1, 90.0, 5.0, 90.1, 5.0)], [])
    assert x["cost"][0, 0, 0] == pytest.approx(101.2 / 100.05 - 1 + 5e-4) and x["ran"][0, 0] == pytest.approx(101.1 / 100.05 - 1)
    b = [Q, at(HOUR - 499, 0.5)]                           # too late for a whole half second within the hour
    assert go(b, [(HOUR - 1, 100.0, 11.0, SELL)])[0][CAU] == 0
    assert go([Q, at(HOUR - 501, 0.5)], [(HOUR - 1, 100.0, 11.0, SELL)])[0][CAU] == 1


def test_first_quote_of_the_day():
    f, x = go([(9000,) + Q[1:]], [(9999, 99.0, 1.0, SELL), (10_000, 100.0, 90.0, SELL)])
    assert x["ok"].all() and (f == 0).all()                # sent with the quote, arrives a second later
    assert (go([(9000,) + Q[1:]], [(10_001, 100.0, 90.0, SELL)])[0] == 1).all()
    x = raw([(10_001,) + Q[1:]], [])
    assert not x["ok"].any() and np.isnan(x["cost"]).all()


LOOK = 300_000


def test_f5_keeps_its_place_if_the_price_stands():
    b = [Q, at(200_000, 500)]                              # others join behind us
    f, _ = go(b, [(LOOK + 5000, 100.0, 90.0, SELL)], form=1)
    assert (f == 1).all()


def test_f5_goes_to_the_back_if_the_price_is_another():
    b = [Q, (200_000, 100.1, 40.0, 100.2, 50.0)]
    f, _ = go(b, [(LOOK + 1001, 100.1, 44.0, SELL)], form=1)
    assert f == pytest.approx([.4, .4])                    # new price, behind the 40 there
    assert (go(b, [(LOOK + 1000, 100.1, 500.0, SELL)], form=1)[0] == 0).all()        # not there yet
    f, _ = go(b, [(LOOK + 1000, 100.0, 90.0, SELL)], form=1)
    assert (f == 1).all()                                  # until then the old one stands
    f, x = go(b, [(250_000, 100.0, 84.0, SELL), (LOOK + 2000, 100.1, 50.0, SELL)], form=1)
    assert (f == 1).all()
    assert x["cost"][0, 0, 1, 0] == pytest.approx((.4 * 100 + .6 * 100.1) / 100.05 - 1 + 2e-4)
    b = [Q, (200_000, 99.9, 40.0, 100.1, 50.0), at(350_000, 80)]
    f, _ = go(b, [(2 * LOOK + 5000, 100.0, 85.0, SELL)], form=1)
    assert f == pytest.approx([.5, .5])                    # back to the old price: again behind all 80
    f, _ = go([Q, (LOOK, 99.9, 5.0, 100.1, 5.0)], [(LOOK + 2000, 99.9, 9.0, SELL)], form=1)
    assert f == pytest.approx([.4, .4])                    # down as well: 5 ahead at 99.9


def test_f5_renewed_order_may_take_on_arrival():
    b = [Q, (LOOK, 100.1, 40.0, 100.2, 50.0), (LOOK + 900, 99.9, 1.0, 100.05, 1.0), (LOOK + 1000, 99.9, 1.0, 100.1, 1.0)]
    f, x = go(b, [], form=1)
    assert (f == 0).all() and (x["took"][0, 0, 1] == 1).all() and (x["took"][0, 0, 0] == 0).all()
    assert x["cost"][0, 0, 1] == pytest.approx(100.1 / 100.05 - 1 + 5e-4)


# ------------------------------------------------------------------------------------------------- random books, and the slow twin
TINY = q.Rules(delay=7, wait=400, look=60, near=9, first=5)


def book(g, span=800, dense=.35):
    """A small random walk of best prices with coarse steps, and trades that partly fit them."""
    t = np.sort(g.integers(0, span, int(span * dense)))
    n = len(t)
    level = np.cumsum(g.choice([-1, 0, 0, 0, 0, 0, 0, 1], n)) if g.random() < .7 else np.cumsum(g.choice([-1, 1] + [0] * 60, n))
    bid = 100 + .1 * level
    ask = bid + .1 * g.choice([1, 1, 1, 2], n)
    odd = g.random(n) < .01
    ask = np.where(odd, bid, ask)
    m = int(span * g.choice([.05, .3]))
    tt = np.sort(g.integers(0, span, m))
    k = np.maximum(np.searchsorted(t, tt, "right") - 1, 0)
    sold = g.random(m) < .5
    price = np.where(sold, bid[k], ask[k]) + .1 * g.choice([0] * 12 + [-1, 1], m)
    amount = g.choice([3, 10, 30, 80], n) * g.random(n) * 3
    ask_amount = g.choice([3, 10, 30, 80], n) * g.random(n) * 3
    return [t, bid, amount, ask, ask_amount], [tt, price, g.choice([2, 10, 40], m) * g.random(m) * 2, sold]


def slow(quotes, trades, moment, sale, form, usd, bound, R):
    """The same order millisecond by millisecond, as the readings say it. Gives cost, resting part, part taken on arrival, part by a quote."""
    def r(v):
        return round(float(v), 10)
    rows = [(int(t), -r(a), aq, -r(b)) if sale else (int(t), r(b), bq, r(a)) for t, b, bq, a, _ in zip(*quotes, strict=True) for aq in [_]]
    deals = [(int(t), -r(x) if sale else r(x), v, bool(s) != sale) for t, x, v, s in zip(*trades, strict=True)]
    state, now, i, quoted = {}, None, 0, {x[0] for x in rows}
    for ms in range(rows[0][0], 4000):
        while i < len(rows) and rows[i][0] == ms:
            now, i = rows[i], i + 1
        state[ms] = now
    sent = moment
    if moment not in state:
        sent = rows[0][0]
        if sent > moment + R.first:
            return None
    _, P0, _, a0 = state[sent]
    mid, size, end = (P0 + a0) / 2, usd / abs(P0), moment + R.wait
    left, money, fee, took, crossed = size, 0.0, 0.0, 0.0, 0.0

    def shown(ms, P):
        if ms not in state:
            return None
        _, b, amount, _ = state[ms]
        return amount if b == P else 0.0 if b < P else None
    P, arrival, ahead, before, change = P0, sent + R.delay, None, None, None
    for ms in range(sent, end):
        if ms == arrival:
            if state[ms][3] <= P:
                money, fee, took, left = money + left * state[ms][3], fee + left * 5e-4, took + left, 0.0
                break
            before = ahead = shown(ms, P)
        elif ms > arrival:
            v = 0.0
            for t, x, amount, sold in deals:
                if t != ms or left <= 1e-9 * size:
                    continue
                if x < P:
                    money, fee, left = money + left * P, fee + left * 2e-4, 0.0
                elif x == P and sold and ahead is not None:
                    v += amount
                    mine = min(left, max(0.0, amount - ahead))
                    ahead = max(0.0, ahead - amount)
                    money, fee, left = money + mine * P, fee + mine * 2e-4, left - mine
            if left <= 1e-9 * size:
                break
            if state[ms][3] <= P:
                money, fee, crossed, left = money + left * P, fee + left * 2e-4, crossed + left, 0.0
                break
            s = shown(ms, P)
            before = None if before is None else before - v           # shown last, less what was traded since
            if s is not None:
                if ahead is None:
                    ahead = s
                elif bound == 1 and ms not in quoted:
                    s = before                             # no new quote: nothing is compared
                elif bound == 1:
                    if before is None:
                        ahead = min(ahead, s)
                    elif before > 0:
                        ahead *= min(1.0, s / before)
                    if s == 0:
                        ahead = 0.0
                elif ms + R.near <= end:
                    ahead = min(ahead, max(w for w in (shown(k, P) for k in range(ms - R.near, ms + R.near + 1)) if w is not None))
            before = s
        if form == "F5" and ms > moment and (ms - moment) % R.look == 0 and state[ms][1] != P:
            change, due = state[ms][1], ms + R.delay
        if change is not None and ms == due:               # all of this millisecond still met the old order
            P, change, arrival = change, None, ms
            if state[ms][3] <= P:
                money, fee, took, left = money + left * state[ms][3], fee + left * 5e-4, took + left, 0.0
                break
            before = ahead = shown(ms, P)
    if left > 1e-9 * size:
        money, fee = money + left * state[end][3], fee + left * 5e-4
    else:
        left = 0.0
    sign = -1 if sale else 1
    return sign * (money / size / mid - 1) + fee / size, 1 - (took + left) / size, took / size, crossed / size


def test_the_slow_twin_agrees():
    g, n, part, by_quote = np.random.default_rng(5), 0, 0, 0
    for _ in range(330):
        quotes, trades = book(g)
        if quotes[0][0] > 400:
            continue
        x = q.replay(quotes, trades, 0, 3, 150, TINY)
        for m in range(3):
            for i in range(2):
                for f, form in enumerate(q.FORMS):
                    for b in range(2):
                        u = int(g.integers(0, 2))
                        y = slow(quotes, trades, m * 150, bool(i), form, q.USD[u], b, TINY)
                        if y is None:
                            assert not x["ok"][m, i]
                            continue
                        got = [x[k][m, i, f, u, b] for k in ("cost", "filled", "took", "crossed")]
                        assert got == pytest.approx(y, abs=1e-9), (m, i, form, u, b)
                        n, part, by_quote = n + 1, part + (0 < y[1] < 1), by_quote + (y[3] > 0)
    assert n > 7000 and part > 80 and by_quote > 50


def by_the_millisecond(quotes, trades, moment, sale, form, R):
    """A second plain way, for whole hours: what is shown at every millisecond of the hour as one array, the largest within reach of each
    by a moving window, trades one after the other. Raw files, published order. Gives cost, resting, taken, by a quote: sizes x bounds."""
    t, b, bq, a, aq = (np.asarray(v) for v in quotes)
    o = np.argsort(t, kind="stable")
    t, b, bq, a, aq = t[o], np.round(b[o], 10), bq[o], np.round(a[o], 10), aq[o]
    tt, tp, tv, sold = (np.asarray(v) for v in trades)
    tp = np.round(tp, 10)
    if sale:
        b, bq, a, tp, sold = -a, aq, -b, -tp, ~sold
    if t[0] > moment + R.first:
        return None
    sent, end = max(moment, int(t[0])) if t[0] > moment else moment, moment + R.wait
    clock = np.arange(sent, end + 1)
    at = np.searchsorted(t, clock, "right") - 1            # the last quote of every millisecond
    B, Q_, A = b[at], bq[at], a[at]
    new = np.diff(at, prepend=at[0]) > 0
    k = np.flatnonzero((tt > sent) & (tt < end))
    deals = [(int(tt[i]) - sent, tp[i], tv[i], bool(sold[i])) for i in k]
    P0, mid, big = B[0], (B[0] + A[0]) / 2, len(clock)
    pieces, P, arrive = [], P0, R.delay
    for look in range(moment + R.look, end, R.look) if form == "F5" else []:
        if B[look - sent] != P:
            pieces.append((arrive, look - sent + R.delay, P))
            P, arrive = B[look - sent], look - sent + R.delay
    pieces.append((arrive, end - 1 - sent, P))
    out = np.zeros((4, 2, 2))
    for u, usd in enumerate(q.USD):
        for bound in range(2):
            size = usd / abs(P0)
            left, paid, took, quote = size, 0.0, 0.0, 0.0
            for T, last, P in pieces:
                if left <= 1e-9 * size:
                    break
                if A[T] <= P:
                    paid, took, left = paid + left * A[T], left, 0.0
                    break
                see = np.where(B == P, Q_, np.where(B < P, 0.0, -np.inf))
                open_ = np.flatnonzero(see[T:last + 1] >= 0)
                start = T + open_[0] if len(open_) else big                # from here on there is a queue to count
                ahead = see[start] if start < big else np.inf
                hits = np.flatnonzero(A[T + 1:last + 1] <= P)
                cross = T + 1 + hits[0] if len(hits) else big
                if bound == CAU:
                    reach = pd.Series(see).rolling(2 * R.near + 1, center=True, min_periods=1).max().to_numpy()
                    reach = np.where((see >= 0) & (np.arange(big) + R.near < big), reach, np.inf)
                last_shown, done, level = start, start, ahead if start < big else None
                for ms, x, amount, by_seller in deals:
                    if ms <= T or ms > min(last, cross) or left <= 1e-9 * size:
                        continue
                    if x < P:
                        paid, left = paid + left * P, 0.0
                    elif x == P and by_seller and ms > start:
                        if bound == CAU:
                            if ms > done + 1:
                                ahead = min(ahead, reach[done + 1:ms].min())
                            done = max(done, ms - 1)
                        else:
                            for v in np.flatnonzero(new[last_shown + 1:ms]) + last_shown + 1:
                                if see[v] < 0:
                                    level = None
                                else:
                                    if level is None:
                                        ahead = min(ahead, see[v])
                                    elif level > 0:
                                        ahead *= min(1.0, see[v] / level)
                                    ahead, level = 0.0 if see[v] == 0 else ahead, see[v]
                            last_shown = max(last_shown, ms - 1)
                            level = None if level is None else level - amount
                        mine = min(left, max(0.0, amount - ahead))
                        ahead = max(0.0, ahead - amount)
                        paid, left = paid + mine * P, left - mine
                if cross < big and left > 1e-9 * size:
                    paid, quote, left = paid + left * P, quote + left, 0.0
            left = 0.0 if left <= 1e-9 * size else left
            paid += left * A[-1]
            out[:, u, bound] = (-1 if sale else 1) * (paid / size / mid - 1) + 2e-4 + 3e-4 * (took + left) / size, 1 - (took + left) / size, took / size, quote / size
    return out


def test_nothing_after_the_wait_changes_anything():
    g = np.random.default_rng(6)
    for _ in range(60):
        quotes, trades = book(g)
        a = q.replay(quotes, trades, 0, 1, 150, TINY)
        other_q, other_t = book(g)
        cut = [np.concatenate([v[quotes[0] <= 400], w[other_q[0] > 400]]) for v, w in zip(quotes, other_q, strict=True)]
        cut_t = [np.concatenate([v[trades[0] < 400], w[other_t[0] >= 400]]) for v, w in zip(trades, other_t, strict=True)]
        b = q.replay(cut, cut_t, 0, 1, 150, TINY)
        for k in a:
            np.testing.assert_array_equal(a[k], b[k], err_msg=k)


def test_mirror_and_order_of_the_readings():
    g = np.random.default_rng(7)
    for _ in range(60):
        quotes, trades = book(g)
        a = q.replay(quotes, trades, 0, 3, 150, TINY)
        t, b, bq, o, oq = quotes
        m = q.replay([t, 200 - o, oq, 200 - b, bq], [trades[0], 200 - trades[1], trades[2], ~trades[3]], 0, 3, 150, TINY)
        # the size in coins depends on the price, so only what does not hang on it is equal
        for k in ("ok", "touched", "beyond", "takes"):
            np.testing.assert_array_equal(a[k], m[k][:, ::-1], err_msg=k)
        ok = a["ok"]
        filled = a["filled"][ok]
        assert (filled[..., KIN] >= filled[..., CAU] - 1e-9).all()                    # the kinder bound is kinder
        assert (filled[:, :, 0] >= filled[:, :, 1] - 1e-9)[:, 0].all()                # F2: the small order is filled at least as far
        assert (filled[a["beyond"][ok], 0] == 1).all()                                # a trade beyond fills
        assert (filled[(~a["touched"] & ~a["beyond"] & ~a["takes"])[ok], 0] == a["crossed"][ok][(~a["touched"] & ~a["takes"])[ok], 0]).all()


def test_the_way_by_the_millisecond_agrees():
    g = np.random.default_rng(15)
    for _ in range(150):
        quotes, trades = book(g)
        if quotes[0][0] > 5:
            continue
        x = q.replay(quotes, trades, 0, 3, 150, TINY)
        for m, i, f in np.ndindex(3, 2, 2):
            y = by_the_millisecond(quotes, trades, m * 150, bool(i), q.FORMS[f], TINY)
            for v, k in zip(y, ("cost", "filled", "took", "crossed"), strict=True):
                np.testing.assert_allclose(x[k][m, i, f], v, atol=1e-9, err_msg=k)


# ------------------------------------------------------------------------------------------------- bars
def test_bars_as_step_0_but_for_the_orders_that_open_beyond():
    g, n, w = np.random.default_rng(8), 400, q.p.AFTER
    c = 100 * np.exp(np.cumsum(g.normal(0, 4e-4, (n, w)), 1))
    o = np.column_stack([np.full(n, 100.0), c[:, :-1]]) * np.exp(g.normal(0, 2e-4, (n, w)))
    hi, lo = np.maximum(o, c) * 1.0002, np.minimum(o, c) * .9998
    sign, last, h, step = np.where(g.random(n) < .5, 1.0, -1.0), np.full(n, 100.0), np.full(n, 3e-4), np.full(n, .01)
    ref, _ = q.p.reference(o)
    limit = last * (1 - sign * h)
    beyond = sign * (o[:, 0] - limit) < 0
    assert 5 < beyond.sum() < 100
    for strict in (False, True):
        got, waits, _ = q.bar_cost(sign, last, h, step, o, hi, lo, c, False, strict)
        fi, pr, _ = q.p.rest(sign, last, h, step, o, hi, lo, c, "F2 best price, 1 h", strict)
        old = sum(q.p.costs(sign, ref, h, fi, pr).values())
        np.testing.assert_allclose(got[~beyond], old[~beyond], atol=1e-14)
        np.testing.assert_allclose(got[beyond], 3e-4 + 5e-4, atol=1e-14)
        assert not waits[beyond].any()


def test_bars_renewed_order_takes_where_a_later_bar_opens_beyond():
    w = q.p.AFTER
    o, hi, lo, c = (np.full((1, w), 100.0) for _ in range(4))
    o[0, 2], lo[0, 2], c[0, 2:] = 99.8, 99.8, 99.8         # limit 99.9: opens beyond it at the third bar
    a = [np.array([v]) for v in (1.0, 100.0, 1e-3, .01)]
    for strict in (False, True):
        cost, waits, price = q.bar_cost(*a, o, hi, lo, c, True, strict)
        assert price[0] == 99.8 and not waits[0] and cost[0] == pytest.approx(-20e-4 + 10e-4 + 5e-4)
        cost, _, price = q.bar_cost(*a, o, hi, lo, c, False, strict)                  # left standing: passed over, filled at its limit
        assert price[0] == pytest.approx(99.9) and cost[0] == pytest.approx(-10e-4 + 2e-4)
    o[0, 2], lo[0, 2] = 99.9, 99.9                          # exactly at the limit is a touch
    assert q.bar_cost(*a, o, hi, lo, c, True, False)[0][0] == pytest.approx(-10e-4 + 2e-4)


# ------------------------------------------------------------------------------------------------- the figures on made-up orders
def made_up(share, hour=None, side=None, seed=1, days=21, doubt=.05):
    """Calibration orders: in doubt with chance `doubt`, then filled with chance `share` (another in the hour, or for the wanted side).
    Filled costs 1 bp, not filled 101 bp. Bars: kind fills all in doubt, strict none."""
    g = np.random.default_rng(seed)
    rows = []
    for cd in range(days * 6):
        n = 552
        moment, sign, wanted = np.repeat(np.arange(276), 2), np.tile([1, -1], 276), g.choice([-1, 1])
        d = g.random(n) < doubt
        s = np.full(n, float(share))
        if hour is not None:
            s[(moment >= 6) & (moment <= 30)] = hour
        if side is not None:
            s[sign == wanted] = side
        full = d & (g.random(n) < s)
        cost = np.where(d & ~full, 101e-4, 1e-4)
        month = pd.Timestamp("2023-05-17") + pd.Timedelta(days=16 * (cd // 6))
        y = {"cd": cd, "day": str(month.date()), "third": cd % 3, "moment": moment, "sign": sign, "touched": d, "beyond": False, "takes": False, "ok": True, "state": 0,
             "cost_touched": 1e-4, "cost_beyond": np.where(d, 101e-4, 1e-4), "ran": np.where(d, g.random(n) * .02, 0), "F2 kind": 1e-4, "F2 strict": np.where(d, 101e-4, 1e-4),
             "F5 kind": 1e-4, "F5 strict": np.where(d, 101e-4, 1e-4), "fine": cd % 2 == 0, "wanted": wanted, "h_day": 2e-4 + 1e-6 * cd, "volu": 1e7 + cd, "step_day": 1e-4 + 1e-7 * cd}
        for k in q.KEYS:
            y |= {f"cost {q.label(*k)}": cost, f"filled {q.label(*k)}": np.where(d & ~full, 0.0, 1.0), f"took {q.label(*k)}": 0.0, f"crossed {q.label(*k)}": 0.0}
        rows.append(pd.DataFrame(y))
    return pd.concat(rows, ignore_index=True)


def own_orders(n=20_000, seed=3):
    g = np.random.default_rng(seed)
    year = g.choice([2022, 2023, 2024], n)
    miss = g.random(n) < .05
    kind = np.full(n, 3e-4)
    return pd.DataFrame({"t": g.integers(1, 1096, n), "sign": g.choice([-1.0, 1.0], n), "size": .05, "third": g.integers(0, 3, n), "h": 2.5e-4, "year": year, "month": (year - 2022) * 12 + g.integers(0, 12, n),
                         "state": 0, "ref": 100.0, "last": 100.0, "step": g.choice([.005, .0105], n), "traded": 1e7, "close": 100.0, "volu": 1e7 + 60, "now": .05, "old": 0.0,
                         "F2 kind": kind, "F2 strict": kind + miss * 60e-4, "F5 kind": kind, "F5 strict": kind + miss * 60e-4, "F2 strict open": miss, "F2 strict price": 100.1})


DAYS = {"net": np.zeros(1096), "coin": np.full(1096, .01)}


def show(y, **k):
    """The arithmetic of the book at the end of `figures` reads the ranking's speeds, which lie in the store only."""
    if not (Path(os.environ.get("QUANTDESK_STORE", "/none")) / "nl_results/center/ml_coin_rank_ls/speeds.csv").exists():
        pytest.skip("needs the store")
    lines = []
    out = q.figures(y, own_orders(), DAYS, say=lines.append, draws=600, **k)
    return out, "\n".join(map(str, lines))


@pytest.mark.parametrize(("share", "want"), [(1.0, 0.0), (.5, .5), (0.0, 1.0)])
def test_theta_is_found_as_planted(share, want):
    out, text = show(made_up(share))
    t = out["F2 1000 cautious"]
    assert t["theta"][0] == pytest.approx(want, abs=.03)
    assert t["figure"][0] == pytest.approx((3 + 3 * want) * 1e-4, abs=.25e-4)
    assert out["F2 touched, true best price"]["theta"][0] == pytest.approx(0, abs=1e-9)
    assert out["F2 one step beyond, true best price"]["theta"][0] == pytest.approx(1, abs=1e-9)
    assert out["gate"].startswith("MET" if want < .4 else "NOT MET"), text


def test_theta_below_zero_is_not_cut():
    y = made_up(1.0)
    for k in q.KEYS:
        y[f"cost {q.label(*k)}"] -= 2e-4
    assert show(y)[0]["F2 1000 cautious"]["theta"][0] < -.2


def test_transfer_without_and_with_a_difference():
    D = q.Draws(made_up(.6), 36, 600)
    quiet = q.transfer(D, made_up(.6), 1.0)[0]
    assert q.judge(3e-4, quiet)["fails"] == [] and all(abs(t["bp"][0]) < 1.2e-4 for t in quiet.values())
    for where, name in (("hour", "hour 00:30 to 02:30"), ("side", "side the ranking wants")):
        y = made_up(.8, **{where: .2})
        tests, _ = q.transfer(q.Draws(y, 36, 600), y, 1.0)
        j = q.judge(3e-4, tests)
        assert j["fails"] == [name]
        assert tests[name]["bp"][0] == pytest.approx(.6 * 5e-4, abs=1e-4)              # 60 points of 5% x 100 bp
        assert j["judged"] == j["dearest"] == pytest.approx(3e-4 + tests[name]["bp"][0])
        y = made_up(.2, **{where: .8})                                                # kinder there: no failure, the headline stays
        j = q.judge(3e-4, q.transfer(q.Draws(y, 36, 600), y, 1.0)[0])
        assert j["fails"] == [] and j["judged"] == 3e-4


def test_line_h3_needs_size_and_range():
    def t(bp, low):
        return {"bp": np.array([bp * 1e-4]), "difference": np.concatenate([[.1], np.full(100, low)])}
    j = q.judge(4e-4, {"a": t(.6, -.1), "b": t(.4, .1)})
    assert j["fails"] == [] and j["unclear"] == ["a"] and j["judged"] == 4e-4 and j["dearest"] == pytest.approx(4.6e-4)
    j = q.judge(4e-4, {"a": t(.6, .01), "b": t(.4, .1)})
    assert j["fails"] == ["a"] and j["judged"] == pytest.approx(4.6e-4)


def test_money_and_uneven_fills_by_hand():
    R = pd.DataFrame({"t": [1, 1, 2], "size": [.05, .10, .05], "now": [.05, .05, 0.0], "old": [0.0, -.05, .05], "traded": [1e5, 1.5e5, 4e5], "sign": [1.0, 1.0, -1.0],
                      "ref": 100.0, "F2 strict open": [False, True, True], "F2 strict price": [99.9, 104.0, 99.0], "close": [98.0, 104.0, 99.0]})
    share, lots = q.money(R)
    assert lots.tolist() == pytest.approx([1, 2, 1]) and share[1000.0] == pytest.approx(2 / 3) and share[5000.0] == 0
    e = q.uneven(R, {"net": np.zeros(3), "coin": np.array([0, .04, -.01])})
    assert e["single"] == pytest.approx(.05 * .04) and e["single at"] == 1 and e["single, not filled"] == e["single"]              # half of the double order, run away by 4%
    assert e["wait by the mean coin"] == pytest.approx(.05 * .04)                       # 10% not bought = 5% of the capital short, coins up 4%
    assert e["wait by the missed orders"] == pytest.approx(.05 * .04)


def test_loss_after_a_fill_counts_but_stands_apart():
    R = pd.DataFrame({"t": [1, 1], "size": [.05, .05], "now": .05, "old": 0.0, "traded": 1e6, "sign": [1.0, 1.0], "ref": 100.0, "F2 strict open": [False, True], "F2 strict price": [99.9, 101.0], "close": [60.0, 101.0]})
    e = q.uneven(R, {"net": np.zeros(2), "coin": np.zeros(2)})
    assert e["single"] == pytest.approx(.025 * .399) and e["single, not filled"] == pytest.approx(.025 * .01)


def test_draws_keep_days_together():
    y = pd.DataFrame({"cd": np.repeat(np.arange(12), 3), "day": np.repeat([f"d{i}" for i in range(4)], 9)})
    D = q.Draws(y, 36, 500)
    assert (D.C.sum(1) == 12).all() and (D.M.sum(1) == 36).all()
    by_day = D.C.reshape(500, 4, 3).sum(2)
    assert (by_day % 3 == 0).all() and D.C.mean() == pytest.approx(1, abs=.05)


def test_chances_can_be_imported_and_says_the_same():
    if not (Path(os.environ.get("QUANTDESK_STORE", "/none")) / "nl_results/center/ml_coin_rank_ls/speeds.csv").exists():
        pytest.skip("needs the store")
    got = subprocess.run([sys.executable, str(ROOT / "scripts/research/center/crypto/r06_chances.py")], capture_output=True, text=True, check=True).stdout
    assert got == (ROOT / "docs/research/center/departments/crypto/notes/crypto-r06_chances.txt").read_text()
