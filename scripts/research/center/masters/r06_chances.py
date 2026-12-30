# ruff: noqa: E501
"""masters-r06: line of chances by arithmetic, and largest losses of a made-up normal walk. No market data."""
import numpy as np
from scipy.stats import norm

rng = np.random.default_rng(6)


def loss(ratio, swing, years=10, n=4000):
    x = rng.normal(ratio * swing / 252, swing / 252**0.5, (n, 252 * years)).cumsum(axis=1)
    e = np.exp(x - swing**2 / 2 * np.arange(1, 252 * years + 1) / 252)
    d = (e / np.maximum.accumulate(np.maximum(e, 1), axis=1) - 1).min(axis=1)
    return np.median(d), np.quantile(d, 0.1)


def chance(size, err):
    return norm.cdf(size / err - norm.ppf(0.95))


print("futures, 2010-2021, ratio before cost 1.1 and 0.55, cost 0.084, error", round(12**-0.5, 2))
for nm, sw in (("all 34 large-step, fully paid", 0.020), ("23 without bonds, fully paid", 0.066), ("all 34 at five times the account", 0.10)):
    for r in (1.1 - 0.084, 0.55 - 0.084):
        a, b = loss(r, sw)
        print(f"  {nm}: ratio {r:.2f}, {r * sw:.1%} a year above bills, chance {chance(r, 12**-.5):.0%}, loss {a:.0%}, 1 in 10 {b:.0%}")
print("coins, large step against small step, 3.8 years, error of the difference 0.26")
for g in (1.1, 0.55, 0.3):
    print(f"  gap {g}: chance {chance(g, 0.26):.0%}")
for r in (0.92, 0.92 + 0.28, 0.92 + 0.55):
    a, b = loss(r, 0.20)
    print(f"  book of the large steps at 20% swing, ratio {r:.2f}: {r * .2:.0%} a year, loss {a:.0%}, 1 in 10 {b:.0%}")
sw = 0.00015 * (6400) ** 0.5 * 252**0.5
print(f"famous managers: swing from the source's error 1.5 bp a day over 6,400 days {sw:.0%}")
for s in (3.2 * 252 / 1e4, 1.6 * 252 / 1e4):
    n = s - 4 * 0.005
    print(f"  before {s:.1%}, after four round trips of 0.5% {n:.1%}, chance in 8.4 years {chance(n, sw / 8.4**.5):.0%}; loss of the lead {loss(n / sw, sw)[0]:.0%}, 1 in 10 {loss(n / sw, sw)[1]:.0%}")
