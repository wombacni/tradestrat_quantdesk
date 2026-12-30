# ruff: noqa: E501
"""events_flow-r03: chances to see an effect, from the sources' scatter and from a made-up book. No price is read.

Made-up book: `held` positions of equal stake, each month a share of them breaks and loses `loss` (scatter `spread`),
the calm rest swings `own` a month, all share a market part (`beta` times 4.7% a month). One-sided 5%.
"""
from math import erf, sqrt


def chance(effect: float, error: float) -> float:
    return 100 * 0.5 * (1 + erf((effect / error - 1.645) / sqrt(2)))


def book(held: int, breaks: float, loss: float, spread: float, own: float, beta: float) -> float:
    one = breaks * (loss ** 2 + spread ** 2) - (breaks * loss) ** 2 + own ** 2
    return sqrt(one / held + (beta * 0.047) ** 2)


print("made-up book, swing a month:")
for held in (7, 18, 37):
    for beta in (0.1, 0.24):
        print(f"  {held} positions, beta {beta}: {book(held, 0.022, 0.20, 0.10, 0.014, beta):.2%}")
print("\ncard: hold to the payment, mean a month over T-bills, months as cases")
for what, months in (("1999-2009", 132), ("2010-2021", 144)):
    for sd in (0.0113, 0.017, 0.0222):
        e = sd / sqrt(months)
        line = ", ".join(f"{m:.2%}: {chance(m, e):.0f}" for m in (0.0055, 0.00275, 0.0045, 0.0025, 0.0015))
        print(f"  {what} swing {sd:.2%} error {e:.3%}; chance at {line}; seen half the time {1.645 * e:.2%}, 80 in 100 {2.487 * e:.2%} a month")
print("\ncard: falls, twenty sessions")
for name, n, weeks, one, common in (("together", 108, 42, 0.05, 0.03), ("alone", 409, 270, 0.06, 0.01)):
    e = sqrt(one ** 2 / n + common ** 2 / weeks)
    print(f"  {name}: error {e:.2%}; " + ", ".join(f"{m:.1%}: {chance(m, e):.0f}" for m in (0.03, 0.015, 0.0075)))
a, b = sqrt(0.05 ** 2 / 108 + 0.03 ** 2 / 42), sqrt(0.06 ** 2 / 409 + 0.01 ** 2 / 270)
print(f"  together less alone: error {sqrt(a * a + b * b):.2%}; " + ", ".join(f"{m:.1%}: {chance(m, sqrt(a * a + b * b)):.0f}" for m in (0.03, 0.015, 0.0075)))
print("\ncard: spin-offs, 22 months, source +17.1% with t 2.16 on about 150 cases (one case swings", f"{0.171 / 2.16 * sqrt(150):.0%})")
for what, n in (("all 1999-2009", 132), ("a third with the sign", 44), ("2010-2021", 225)):
    e = 0.171 / 2.16 * sqrt(150 / n)
    print(f"  {what}: {n} cases, error {e:.1%}; full {chance(0.171, e):.0f}, half {chance(0.0855, e):.0f}")
print("\ncard: industries with takeovers, value-weighted spread 2.9% a year with t 1.64 in 24 years")
for y in (11, 12):
    e = 0.029 / 1.64 * sqrt(24 / y)
    print(f"  {y} years: error {e:.1%} a year; full {chance(0.029, e):.0f}, half {chance(0.0145, e):.0f}")
print("\ncard: target against its buyer, about 50 sessions a case, one case swings 7.5% (a tenth break at -20%, false partners swing 0.5% a day), error times 1.25 for cases of one time")
print("  source: 0.51% a month after costs (stock deals 1975 to 1998), 1.2% a case")
for what, n in (("1999-2009", 326), ("2010-2021", 222)):
    e = 1.25 * 0.075 / sqrt(n)
    print(f"  {what}: {n} cases, error {e:.2%}; full {chance(0.012, e):.0f}, half {chance(0.006, e):.0f}")
