# ruff: noqa: E501
"""Skeptic of models-r07, fourth program: the headline's swing with other lots (STANDARD DEVIATIONS ONLY), and the ceiling if the
perpetuals had kept the spot spread of 2024. No return of a book timed by a real ranking.

    python r07_swing_seeds.py <folder with tables.npz>
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import r07_ceiling as rc  # noqa: E402
from r07_links import YEARS, table  # noqa: E402

K = "trees, 24 h, yearly"


def main() -> None:
    t = table(sys.argv[1])
    keep = np.asarray(t["times"] >= "2022-01-08")
    year, days = t["times"].year.to_numpy(), t["times"].normalize()
    nine = [(n, q) for n in (6, 12, 18) for q in (0, .2, .4)]
    ab = rc.slopes(t, K, 1 / 42, 23.5 / 18.9)
    a, b = (np.array([ab[y][i] for y in YEARS])[year - 2022][:, None] for i in (0, 1))
    r = np.nan_to_num(a * t[K] + b * t["week"])
    lax = lambda q: lambda i, s: np.where(np.isfinite(t[K][i]), s * t[K][i] < q, False)  # noqa: E731
    print("2024 with 23.5 bp a day on perpetuals: headline", round(np.mean([rc.implied(t, rc.timed(t, rc.by_rank(t[K], q), n), r, keep)[2024] for n, q in nine]), 2),
          {f"{n} steps, line {q}": round(rc.implied(t, rc.timed(t, lax(q), n), r, keep)[2024], 2) for n in (18, 42) for q in (0, .2, .4)})
    for seed in (1, 2, 3):
        rng, got = np.random.default_rng(seed), []
        for _ in range(8):
            d = rc.lot(t, K, rng)
            got.append(pd.concat([rc.difference(t, rc.timed(t, rc.by_rank(d, q), n), days) for n, q in nine], axis=1).mean(axis=1).loc["2022-01-08":"2024-12-30"])
        sd = pd.concat(got, axis=1).std() * 365 ** .5 * 100
        print("seed", seed, "swing of the headline, 8 lots: mean", round(sd.mean(), 2), "from", round(sd.min(), 2), "to", round(sd.max(), 2))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
