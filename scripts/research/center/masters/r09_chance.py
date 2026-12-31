# ruff: noqa
"""masters-r09: chance in 100 to see half of a size (one-sided, 5 in 100). Cases from the hand sample, swing of single shares against
like shares from r09_liquid.py. No return is read."""
from math import sqrt
from statistics import NormalDist
N = NormalDist()
rows = 2713 / 6                       # patent decisions a year in the court's list, 2016 to 2021, without errata
share, heavy = 24 / 50, 7 / 50        # hand sample: a listed party of 5 million dollars a day; of these such that could matter to the share
w = lambda k, n: tuple(round(100 * ((k / n + s * 1.96 * sqrt(k / n * (1 - k / n) / n + 1.96**2 / 4 / n**2) + 1.96**2 / 2 / n) / (1 + 1.96**2 / n))) for s in (-1, 1))
print(f"rows a year {rows:.0f}; listed {rows*share:.0f} a year (share {w(24,50)} in 100); could matter {rows*heavy:.0f} a year (share {w(7,50)} in 100)")
print("Federal Register: 0 of the ties of weight; upper end for 0 of 28:", round(100 * (1 - .05 ** (1 / 28)), 1), "in 100")
for name, n in (("all with a listed party", rows * share), ("those that could matter", rows * heavy)):
    for yrs in (6, 10):
        for sw in (400, 587):
            se = sw / sqrt(n * yrs)
            print(f"{name:26s} {n*yrs:5.0f} cases in {yrs:2d} years, swing {sw} bp in 5 sessions, error {se:4.0f} bp | seen in 100: " + ", ".join(f"size {x} full {100*(1-N.cdf(1.645-x/se)):.0f} half {100*(1-N.cdf(1.645-x/2/se)):.0f}" for x in (40, 85)) + f" | 80 in 100 at half needs a size of {2*2.487*se:.0f}")
c = 8
for name, n in (("all with a listed party", rows * share), ("those that could matter", rows * heavy)):
    for g in (40, 20, 85, 42.5):
        print(f"money, {name}, gain {g} bp a case, {c} bp cost, stake a tenth of the account: {n*(g-c)/1e4*10:.1f}% a year; places in use at once {n*5/252:.1f}")
