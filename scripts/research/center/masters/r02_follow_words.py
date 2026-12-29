"""Chances of the words of the plan `ma_gmx_follow`, from centred weeks of RANDOM books.

A true yearly effect is added to weeks drawn whole from the centred lead and book series that
r02_follow_count.py leaves. No result of the rule is used, none is printed.
"""

import sys

import numpy as np
from scipy.stats import t as student

RUNS, SEED = 20_000, 20261229
READ_WEEKS, DEV_WEEKS = 99, 65
POOL_TO_BOOK = 12 * 2.5  # months a year times fifty stakes of 5%
COST = float(sys.argv[2])  # a year, as a share of the account
MONTHLY = float(sys.argv[3])  # scatter of a month's gap between fifty accounts and the rest
LEAST = 0.005  # gate A: a month, stake one

series = np.load(sys.argv[1])
draws, _, days = series.shape
weeks = series[:, :, : days // 7 * 7].reshape(draws, 2, -1, 7).sum(axis=3)
weeks /= (1 - 7 / 30) ** 0.5  # centring within months takes this much out of a week (skeptic)
rng = np.random.default_rng(SEED)
print("true net a year | gap a month | stopped at A | at B | words of the read")
for extra in (1.0, 1.5):
    print("scatter times", extra)
    for effect in (0.20, 0.10, 0.05, 0.0, -COST):
        gap = (effect + COST) / POOL_TO_BOOK  # over a pool that only loses its costs
        a = rng.normal(gap, MONTHLY / 15**0.5, RUNS) >= LEAST
        which = rng.integers(draws, size=(RUNS, 1))
        dev = weeks[which, 1, rng.integers(weeks.shape[2], size=(RUNS, DEV_WEEKS))] * extra
        b = dev.mean(axis=1) + effect / 52 > 0
        at = rng.integers(weeks.shape[2], size=(RUNS, READ_WEEKS))
        lead = weeks[which, 1, at] * extra + effect / 52
        book = weeks[which, 0, at] * extra + effect / 52
        mean, money = lead.mean(axis=1), book.mean(axis=1) * 52
        p = student.sf(mean / (lead.std(axis=1, ddof=1) / READ_WEEKS**0.5), READ_WEEKS - 1)
        read = a & b
        shown = read & (p <= 0.05) & (money > 0)
        words = {
            "SHOWN": shown,
            "of these 10% a year or more": shown & (money >= 0.10),
            "AGAINST": read & (mean <= 0),
            "NOT SHOWN": read & ~shown & (mean > 0),
        }
        text = {k: round(100 * v.mean()) for k, v in words.items()}
        alone = round(100 * ((p <= 0.05) & (money > 0)).mean())
        stop = round(100 * (~a).mean()), round(100 * (a & ~b).mean())
        print(f"{effect:6.0%} | {gap:.2%} | {stop[0]} | {stop[1]} | {text} | read alone {alone}")
