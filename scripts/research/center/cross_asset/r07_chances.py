# ruff: noqa: E501
"""Chances of rules judged only on days to come. Arithmetic on figures of record and on the counts of r07_count.py;
no price is read and no return of a rule is computed."""

import pickle
import sys
from statistics import NormalDist

import numpy as np

N = NormalDist()


def chance(mean, sd, n, alpha=0.05):
    """Chance in 100 that n cases with this mean and scatter pass a one-sided test."""
    return round(100 * (1 - N.cdf(N.inv_cdf(1 - alpha) - mean / (sd / n**0.5))))


print("ratio of gain to swing a year a rule needs AT ITS PUBLISHED SIZE for 60 in 100 at half of it")
for years in (1, 2, 3):
    r = [2 * (N.inv_cdf(1 - a) + N.inv_cdf(0.6)) / years**0.5 for a in (0.05, 0.025)]
    print(f"  after {years} years: one plan {r[0]:.1f}, two plans frozen together {r[1]:.1f}")

with open(sys.argv[1] + "/cases.pkl", "rb") as f:
    c = pickle.load(f)
enter = 63 / 75  # share of cases to 2024 with a lower close within three days
m = c[c.year >= 2025].groupby("day").size()
alike = 0.29  # link of two cases of one day, to 2024
loss_of_n = 1 + alike * ((m**2).sum() / m.sum() - 1)
print(f"\nKorean rule: entries {enter:.0%} of the cases, cases of one day count {1 / loss_of_n:.0%}")
n25, n26 = int((c.year == 2025).sum()), int((c.year == 2026).sum())
late = int((c.day > "2026-06-15").sum()) * 365 / (np.datetime64("2026-12-28") - np.datetime64("2026-06-15")).astype(int)
for pace, a_year in (("2025 and 2026", (n25 + n26) / 2), ("since 15 June 2026", late)):
    k = a_year * enter
    print(f" pace of {pace}: {a_year:.0f} cases, {k:.0f} entries, worth {k / loss_of_n:.0f}")
    for sd in (10.2, 15.0, 17.0):
        for alpha in (0.05, 0.025):
            row = {s: [chance(s, sd, y * k / loss_of_n, alpha) for y in (1, 2, 3)] for s in (2.8, 1.4, 0.4)}
            print(f"   scatter {sd}% level {alpha}: after 1, 2, 3 years", row)
k = (n25 + n26) / 2 * enter / loss_of_n
old = 64 * enter / loss_of_n  # Bithumb without Upbit's cases, 2025 and 2026 (r01)
allold = (n25 + n26) * enter / loss_of_n
for name, extra in (("with Bithumb's own cases of 2025-26", old), ("with all cases of 2025-26", allold)):
    print(" three years", name, {sd: [chance(s, sd, 3 * k + extra) for s in (2.8, 1.4)] for sd in (10.2, 15.0, 17.0)})
print(" cases needed for 60 in 100 at 1.4%:", {sd: round(((1.645 + 0.253) * sd / 1.4) ** 2) for sd in (10.2, 15.0, 17.0)})

# scatter of the source's own years 2025 and 2026, from his published range and our scatter to 2024
total = (6.9 - 1.2) / 3.92 * (113 * enter) ** 0.5
share = 34 / 113 + 9 / 113  # arrivals to 2024 in his sample, about
print(f" source's scatter without stop {total:.1f}%; if 6.4% to 2024, after it {((total**2 - share * 6.4**2) / (1 - share)) ** 0.5:.1f}%")

print("\nKorean rule, money a year and largest loss in three years, 20% of the account a coin, simulated from the source's wins and losses")
rng = np.random.default_rng(7)
for size in (2.8, 1.4, 0.4, 0.0):
    p = (size + 16.6) / (13.2 + 16.6)
    n = round((n25 + n26) / 2 * enter)
    win = rng.gamma(2.5, 13.2 / 2.5, (20000, 3 * n))
    lose = -rng.uniform(8.2, 25, (20000, 3 * n))
    x = np.where(rng.random((20000, 3 * n)) < p, win, lose)
    eq = 100 + np.cumsum(0.2 * x, axis=1)
    peak = np.maximum(np.maximum.accumulate(eq, axis=1), 100)
    dd = ((eq - peak) / peak).min(axis=1) * 100
    print(f"  {size}% a trade: {0.2 * size * n:.0f}% a year, scatter {x.std():.1f}%, largest loss middle {np.median(dd):.0f}%, one in ten {np.quantile(dd, 0.1):.0f}%")

print("\nthe jump: gross give-back 2.8 + 1.1 funding + 0.3 cost = 4.2; at 10/42 of it", round(4.2 * 10 / 42, 2),
      "| net with funding shrunk too", round(4.2 * 10 / 42 - 0.3 - 1.1 * 10 / 42, 2), "| funding unchanged", round(4.2 * 10 / 42 - 1.4, 2))

print("\nother lines, chance after 1, 2, 3 years at full and half size")
for name, gain, swing in (
    ("cr_fall_goes_on, as on record (75 falls a year)", 7.0, 9.0),
    ("cr_fall_goes_on, 128 falls a year", 7.0 * 128 / 75, 9.0 * (128 / 75) ** 0.5),
    ("dip_overlay less constant leverage", 2.6, 4.0),
    ("cr_crowd_heads, assumed 15% (no source)", 15.0, 15.0 / 0.74),
):
    print(f"  {name:48s} ratio {gain / swing:.2f}", [[chance(g, swing, y) for y in (1, 2, 3)] for g in (gain, gain / 2)], f"money {gain:.1f} / {gain / 2:.1f}")
for label, sd in (("calm scatter", 2.7 * 18**0.5), ("scatter after deep falls", 4.0 * 18**0.5)):
    print(f"  cr_delisting_short, {label}, 9 notices a year", [[chance(s, sd, 9 * y) for y in (1, 2, 3)] for s in (13, 5.5)],
          "with 19 notices of 2025-26 added:", [chance(s, sd, 27 + 19) for s in (13, 5.5)], f"money {28 * 0.05 * 13:.0f} / {28 * 0.05 * 5.5:.0f}")
