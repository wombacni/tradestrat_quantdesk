# ruff: noqa: E501
"""events_flow-r05: chances and money from the counts, by arithmetic; no return is read. Widths come from r05_count.py (coins drawn by lot).

    r05_chances.py <cases a week> <gross % a case, comma separated>"""
import sys

import numpy as np
from scipy.stats import norm

WIDTH, WIDER, YEARS, PER_YEAR = 12.5, 1.105, 4, 52  # % a week of one coin against five like it, 2022 to 2024; variance of the weekly mean over independent cases


def main(n: float, sizes: list[float]) -> None:
    rng = np.random.default_rng(20261230)
    k = n * PER_YEAR
    print(f"{n:g} cases a week, held a week; {min(.05, 1 / (2 * max(n, 1))):.1%} of the account in the coin and as much in the five others, fully paid, {min(n * .1, 1):.0%} of the account at work in the middle")
    print("gross %  cost bp  net %  Sharpe  seen in 100 (4 years, one-sided 5%)  a year %  swing %  largest loss in 4 years: middle, 1 in 10")
    for g in sizes:
        for c in (.264, .18):
            net, sr = g - c, (g - c) / WIDTH * np.sqrt(k / WIDER)
            stake = min(.05, 1 / (2 * max(n, 1)))
            mu, sd = net * k * stake, WIDTH * np.sqrt(k * WIDER) * stake
            w = np.cumsum(rng.normal(mu / 52, sd / np.sqrt(52), (4000, 52 * YEARS)) / 100, axis=1)
            dd = (np.maximum.accumulate(np.maximum(w, 0), axis=1) - w).max(axis=1) * 100
            print(f"{g:6.2f} {c * 100:7.1f} {net:6.2f} {sr:7.2f} {100 * norm.sf(1.645 - sr * np.sqrt(YEARS)):8.0f} {mu:30.1f} {sd:8.1f} {np.median(dd):14.0f} {np.quantile(dd, .9):6.0f}")


if __name__ == "__main__":
    main(float(sys.argv[1]), [float(x) for x in sys.argv[2].split(",")])
