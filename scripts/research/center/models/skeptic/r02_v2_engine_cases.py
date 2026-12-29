# ruff: noqa: E501
"""models-r02, the skeptic on the engine of version 2: hand cases on made-up coins. Every expected figure was worked out before."""
import sys
from pathlib import Path

W = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(W / "week_rank_v2"), str(W / "week_rank")]
import v2_engine as ve  # noqa: E402
from test_week_rank import level, order, silent, tiny  # noqa: E402

A, B, C = 0, 1, 2
bad = 0


def case(what, m, orders, want, more=None, **rules):
    global bad
    b = ve.run(m, orders, ve.Rules(**({"parts": 2, "hold": 24, "fee": 0.0} | rules)))
    ok = abs(b.equity[-1] - want) < 1e-9 and b.gap < 1e-9 and (more is None or more(b))
    bad += not ok
    print("as expected" if ok else "DIFFERENT  ", what, "| expected", round(want, 6), "engine", round(b.equity[-1], 6), {k: v for k, v in b.counts.items() if v and k not in ("orders",)}, "shares", [round(s, 6) for s in b.shares], "uncovered", len(b.uncovered))


m = tiny()
level(m, B, 28, 19.06)
case("due at an open just above the limit: the stake is lost, not paid back", m, [order(2, [A], [B])], .5, lambda b: b.counts["forced at an open"] == 1)
m = tiny()
level(m, B, 28, 19.04)
case("due at an open just below it: 0.048 come back", m, [order(2, [A], [B])], .548, lambda b: b.counts["forced"] == 0)
m = tiny()
level(m, B, 12, 19.0)
m.funding[14, B] = -.1
case("funding asks for 0.095, the stake is worth 0.05: no more than that is taken", m, [order(2, [A], [B])], .5, lambda b: b.counts["funding beyond the stake"] == 1)
for rate, price, want in ((-.02, 18.86, .5), (-.02, 18.84, 1 - .01 - .05 * 8.84), (.02, 19.22, 1 + .01 - .05 * 9.22), (.02, 19.24, .5)):
    m = tiny()                                             # f = -0.02: 1.98 / 1.05 = 18.857; f = +0.02: 2.02 / 1.05 = 19.238
    m.funding[8, B] = rate
    level(m, B, 12, price)
    case(f"funding {rate:+.0%} before, open at {price}", m, [order(2, [A], [B])], want)
m = tiny()                                                 # long 0.454545 of A falls to 5; the new part shorts A for 0.35124 and buys C for as much
level(m, A, 5, 5.0)                                        # 0.090909 free: 0.545455 - 0.70248 s = 0 at s = 0.776471; A turns from +0.0454545 to -0.0090909 units
level(m, A, 20, 8.0)
case("change of side with a scaled new part", m, [order(2, [A], [B]), order(6, [C], [A])], 1 - .4545454545 * .5 - .0090909091 * 3, lambda b: abs(b.shares[0] - .776470588) < 1e-8, parts=2.2, hold=48)
m = tiny()                                                 # two parts: 0.025 at 10, 0.020833 at 12: stake 0.5, mean 10.909; five times the price
level(m, B, 5, 12.0)
level(m, B, 12, 60.0)
silent(m, B, 9, 12)
case("five times the price after a pause, two parts, one mean entry", m, [order(2, [A], [B]), order(6, [A], [B])], None or 1 - .25 - (1 - .05) / 4, None, parts=4)
m = tiny()                                                 # nothing free after the fill: s = 1/1.001; the short is lost, the long is sold and pays its fee
m.high[12, B] = 30.0
s = 1 / 1.001
case("free money at zero, a stake lost, then an exit that pays its own cost", m, [order(2, [A], [B])], 1 - s * .001 - s / 2 - s / 2 * .001, lambda b: abs(b.shares[0] - s) < 1e-9 and not b.uncovered, fee=.001)
m = tiny()                                                 # short ended by the exchange while B leaves the tables in the next hour: nothing twice
m.high[12, B] = 30.0
silent(m, B, 13, 60)
case("lost, then the coin never trades again", m, [order(2, [A], [B])], .5, lambda b: b.counts["ended"] == 0)
for coin, row, price, want in ((B, 12, 14.29, .5), (B, 12, 14.28, 1 - .428), (A, 12, 5.26, .5), (A, 12, 5.27, 1 - .473)):
    m = tiny()                                             # backing 0.5, one part of the whole equity a side: short 1.5 / 1.05 = 14.286, long 0.5 / 0.95 = 5.263
    level(m, coin, row, price)
    case(f"leverage, own margin: {'short' if coin == B else 'long'} at {price}", m, [order(2, [A], [B])], want, None, parts=1, backing=.5)
print("different:", bad)
