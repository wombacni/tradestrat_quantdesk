"""Hand cases for the second person's engine (plain script: python test_ck_engine.py)."""

import numpy as np
from ck_engine import Book, Data, Rules, book, halve


def flat(rows, coins, price=100.0):
    a = np.full((rows, coins), price)
    return Data(
        a.copy(),
        a.copy(),
        a.copy(),
        a.copy(),
        np.ones((rows, coins), bool),
        np.full((rows, coins), 0.001),
        np.zeros((rows, coins)),
    )


def close(a, b, tol=1e-9):
    assert abs(a - b) <= tol, (a, b)


def midnight(rows):
    return (np.arange(rows) % 24) == 0


# booking: increase averages, decrease releases in proportion, flip pays out the whole worth
q, p, f = np.array([-2.0]), np.array([100.0]), np.array([4.0])
n, np_, nf, cash = book(q, p, f, np.array([-2.0]), np.array([130.0]))
close(np_[0], 115.0), close(nf[0], 4.0), close(cash[0], -260.0)
n, np_, nf, cash = book(q, p, f, np.array([1.0]), np.array([130.0]))
close(np_[0], 100.0), close(nf[0], 2.0), close(cash[0], 0.5 * (200 - 2 * 30 + 4))
n, np_, nf, cash = book(q, p, f, np.array([3.0]), np.array([130.0]))
close(n[0], 1.0), close(np_[0], 130.0), close(nf[0], 0.0), close(cash[0], (200 - 60 + 4) - 130)

# halving
close(halve(lambda s: s <= 0.3, 40), 0.3, 1e-11)
close(halve(lambda s: True, 40), 1.0)
close(halve(lambda s: False, 40), 0.0)

# one part, one long and one short: money, costs, entry and exit
data = flat(260, 2)
b = Book(data, {0: (np.array([0]), np.array([1]))}, Rules())
days, hours = b.run(0, midnight(260))
money = 1.0 / 84
close(hours[-1][1], 1.0 - 4 * money * (0.0005 + 0.001), 1e-12)
assert not b.q.any() and not b.lost and b.largest_error < 1e-12

# a short is closed at (2 + f) / 1.05 times its entry: 190.4 holds, 190.5 does not; only the
# stake goes
for high, gone in ((190.47, False), (190.48, True)):
    data = flat(60, 2)
    data.high[10, 1] = high
    b = Book(data, {0: (np.array([0]), np.array([1]))}, Rules())
    days, hours = b.run(0, midnight(60))
    assert bool(b.lost) is gone, (high, b.lost)
    if gone:
        cost = 2 * money * 0.0015
        close(hours[-1][1], 1.0 - cost - money, 1e-12)
        assert b.lost[0][:3] == (1, 10, "short") and b.largest_error < 1e-12

# a long is never closed by a price, and a lost coin is taken from the part decided before and not
# yet filled
data = flat(60, 2)
data.open[5, 1] = 300.0
b = Book(data, {0: (np.array([0]), np.array([1])), 4: (np.array([0]), np.array([1]))}, Rules())
days, hours = b.run(0, midnight(60))
assert len(b.lost) == 1 and b.lost[0][1] == 5 and b.q[1] == 0 and b.q[0] > 0

# funding: a short pays when the rate is negative, never more than the position is worth
data = flat(30, 2)
data.funding[8, 1] = -0.01
b = Book(data, {0: (np.array([0]), np.array([1]))}, Rules())
days, hours = b.run(0, midnight(30))
close(b.f[1], -0.01 * money, 1e-15)
data.funding[8, 1] = -5.0
b = Book(data, {0: (np.array([0]), np.array([1]))}, Rules())
days, hours = b.run(0, midnight(30))
assert b.funding_capped == 1 and b.largest_error < 1e-12

# netting: the same coin long in one part and short in the next is one position of nothing
data = flat(60, 2)
b = Book(data, {0: (np.array([0]), np.array([1])), 4: (np.array([1]), np.array([0]))}, Rules())
days, hours = b.run(0, midnight(60))
assert (
    np.all(np.abs(b.q) < 1e-6) and b.largest_error < 1e-12
)  # E at the second decision is a cost smaller
# and held apart, the dearer way keeps four stakes
b = Book(
    data,
    {0: (np.array([0]), np.array([1])), 4: (np.array([1]), np.array([0]))},
    Rules(netted=False),
)
days, hours = b.run(0, midnight(60))
assert int((b.q != 0).sum()) == 4 and b.largest_error < 1e-12

# an ended coin: closed at its last close, three times fee and half-spread
data = flat(40, 2)
data.traded[20:, 1] = False
data.open[20:, 1] = np.nan
b = Book(data, {0: (np.array([0]), np.array([1]))}, Rules())
days, hours = b.run(0, midnight(40))
close(hours[-1][1], 1.0 - 2 * money * 0.0015 - money * 3 * 0.0015, 1e-12)

# the cap: with 4% of equity a part of 1/84 on one coin is not cut, with many it stops at 4%
data = flat(60, 2)
orders = {r: (np.array([0]), np.array([1])) for r in range(0, 40, 4)}
b = Book(data, orders, Rules(cap=0.04))
days, hours = b.run(0, midnight(60))
assert -b.q[1] * 100 <= 0.04 + 1e-6 and -b.q[1] * 100 > 0.039
close(b.q[0], -b.q[1], 1e-12)
print("hand cases pass")
