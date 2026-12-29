# ruff: noqa: E501
"""cr_new_perp_short: chance of each of the four words, and how many cases an account with five places misses. Usage: r02_words.py <centred.pkl>

Whole weeks of the new coins of 2023 and 2024, centred by year, a true effect added. Places: first months of names.csv, days inside a month dealt at random; no price.
"""

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from r02_power import draw, weeks
from scipy.stats import t as student

COST, READ, DRAWS = 0.0038, 265, 6000
STEP1 = {0.039: 0.93, 0.0195: 0.71, COST: 0.40}


def word(x: np.ndarray, g: np.ndarray) -> int:
    m, k = x.mean(), g.max() + 1
    e = np.sqrt((np.bincount(g, weights=x - m) ** 2).sum() * k / (k - 1)) / len(x)
    p = student.sf(m / e, k - 1)
    if m <= 0:
        return 2
    if p <= 0.05:
        return 0
    return 1 if p <= 0.10 and np.sort(x)[:-3].mean() > 0 else 3


def main() -> None:
    n = pickle.load(open(sys.argv[1], "rb"))["new"]
    n = n[(n.y >= 2023) & (n.kind == "new")].copy()
    n["hedged"] -= n.groupby("y")["hedged"].transform("mean")
    w = weeks(n, ["hedged"])
    print("chance in 100 of CONFIRMED, WORTH WATCHING, AGAINST, NOT SHOWN: the read alone | step 1 passed and then the word (rest: stopped)")
    for f in (1.0, 1.25):
        for gross in STEP1:
            z = np.zeros(4)
            for _ in range(DRAWS):
                y, g = draw(w, READ)
                z[word(y[:, 0] * f + gross - COST, g)] += 1
            z = 100 * z / DRAWS
            print(f"scatter {f}, before costs {gross:.2%}, net {gross - COST:+.2%}: " + ", ".join(f"{v:.0f}" for v in z) + " | " + ", ".join(f"{v * STEP1[gross]:.0f}" for v in z) + f", stopped {100 - 100 * STEP1[gross]:.0f}")
    names = pd.read_csv(Path(__file__).parent / "newperp/names.csv", keep_default_na=False)
    names = names[(names["in"] == "in") & (names.first_month >= "2025")]
    rng, miss = np.random.default_rng(20261229), {"2025": [], "2026": []}
    for _ in range(2000):
        d = []
        for m, k in names.first_month.value_counts().items():
            a = pd.Period(m)
            d += [(a.start_time + pd.Timedelta(days=int(q)), m[:4]) for q in rng.integers(0, a.days_in_month, k)]
        busy, out = [], {"2025": 0, "2026": 0}
        for day, y in sorted(d):
            busy = [b for b in busy if b > day]
            if len(busy) < 5:
                busy.append(day + pd.Timedelta(days=7))
            else:
                out[y] += 1
        for y in out:
            miss[y].append(out[y])
    for y, v in miss.items():
        k = int(names.first_month.str.startswith(y).sum())
        print(f"{y}: {k} names, five places miss {np.mean(v):.0f} ({np.quantile(v, .05):.0f} to {np.quantile(v, .95):.0f}); more if listings come in bunches")


if __name__ == "__main__":
    main()
