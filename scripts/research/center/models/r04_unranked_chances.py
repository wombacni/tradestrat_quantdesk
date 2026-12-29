# ruff: noqa: E501
"""models-r04: chance to pass each condition of the plan ml_coin_week_rank_unranked, multiplied out, for a true return that is the same in both spans. Random numbers, no data.

Swing: the parent's known part swung 13.2% in 2025 and 2026 on 66 coins (harmonic middle). This list has about 120 then and 75 in 2022 to 2024. Other things equal that is
9.8%; if the coins scatter as they did to 2024 (0.83 of the ranked ones) 8.1%. Used: 8, 10 and 12% in the read; in step 1 21, 14 and 14% by year (skeptic)."""
import numpy as np
from scipy.stats import t as student

rng = np.random.default_rng(20261229)
DRAWS, D1, D2 = 40000, (358, 365, 366), (358, 334)
SWING1 = (.21, .14, .14)                       # 2022, 2023, 2024: by the coins' own scatter and number (skeptic)


def days(mean, swing, n, tail=4.0):
    """Sums of n days by draw: normal by the law of large numbers, the day's fat tails do not matter for sums."""
    return rng.normal(mean / 365 * n, swing / 365**.5 * n**.5, DRAWS)


print("true return | swing in the read | step 1: above zero | without any one year (dearer) | and without 2022 (the plan) | read: p at most 0.05 | and without the two days | ALL together | NO (read) | not shown")
for m in (0, .05, .075, .15, .22):
    for s2 in (.08, .10, .12):
        y = np.array([days(m, w, n) for n, w in zip(D1, SWING1, strict=True)])
        a = y.sum(axis=0) > 0
        strict = a & (np.array([y.sum(axis=0) - y[i] for i in range(3)]).min(axis=0) > 0)
        b = a & (y[1] + y[2] > 0)                                                   # without 2022: the plan
        x = sum(days(m, s2, n) for n in D2)
        n = sum(D2)
        tt = x / n / (s2 / 365**.5) * n**.5
        p = student.sf(tt, n - 1) <= .05
        two = rng.normal(m / 365 * 2, s2 / 365**.5 * 2**.5 * 3, DRAWS)               # these two days three times as wild as others
        c = p & (x - two > 0)
        no = x <= 0
        print(f"{m:5.1%} | {s2:.0%} | " + " | ".join(f"{100 * v.mean():.0f}" for v in (a, strict, b, p, c, b & c, b & no, b & ~no & ~c)))
# lead's own belief about the true return: normal around 4%, spread 7%; the same edge in both spans only half
m = rng.normal(.04, .07, DRAWS)
x = rng.normal(m, .10 * (365 / 692)**.5)
lim = 1.645 * .10 * (365 / 692)**.5
print("own odds of the read: yes", round(100 * (x > lim).mean()), "no", round(100 * (x <= 0).mean()), "not shown", round(100 * ((x > 0) & (x <= lim)).mean()))
