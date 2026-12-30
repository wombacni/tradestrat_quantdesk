# ruff: noqa: E501
"""Skeptic of models-r07, third program: for the laxer waits (a) what the arithmetic forgets of the week book's own edge, (b) the
swing of the difference by lot (STANDARD DEVIATIONS ONLY, no mean), (c) the chances. No return of a book timed by a real ranking.

    python r07_lax_checks.py <folder with tables.npz>
"""
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import r07_ceiling as rc  # noqa: E402
from r07_links import YEARS, table  # noqa: E402

K, N = "trees, 24 h, yearly", NormalDist()


def main() -> None:
    t = table(sys.argv[1])
    keep = np.asarray(t["times"] >= "2022-01-08")
    year, days = t["times"].year.to_numpy(), t["times"].normalize()
    m24 = keep & (year == 2024)
    scale = np.nan_to_num(t["price"]) / t["equity"][:, None]
    W = np.nan_to_num(t["units"] * scale)
    f, w = t[K], t["week"]
    lax = lambda d, q: lambda i, s: np.where(np.isfinite(d[i]), s * d[i] < q, False)  # noqa: E731
    arith = {}
    for share in (1, .5):
        ab = rc.slopes(t, K, 1 / 42, share)
        a, b = (np.array([ab[y][i] for y in YEARS])[year - 2022][:, None] for i in (0, 1))
        arith[share] = np.nan_to_num(a * f + b * w)
    rng = np.random.default_rng(20261231)
    lots = [rc.lot(t, K, rng) for _ in range(6)]
    for n, name in ((18, "3 d"), (42, "7 d"), (10 ** 6, "none")):
        for q in (0, .2, .4):
            h = rc.timed(t, lax(f, q), n)
            off = np.nan_to_num((h - t["units"]) * scale)
            lost = -(off * W)[m24].sum() / (W ** 2)[m24].sum()       # share of the week book given up, in the direction of its own positions
            gain, half = (rc.implied(t, h, x, keep)[2024] for x in (arith[1], arith[.5]))
            g = pd.concat([rc.difference(t, rc.timed(t, lax(d, q), n), days).loc["2022-01-08":"2024-12-30"] for d in lots], axis=1)
            sd = g.std().mean() * 365 ** .5 * 100
            see = lambda x, y, sd=sd: round(100 * (1 - N.cdf(N.inv_cdf(.95) - x / (sd / y ** .5))))  # noqa: E731
            print(f"wait {name} line {q:+.1f}: 2024 {gain:.2f}, half {half:.2f}; week book given up {lost:.1%} -> less {lost * 1.5:.2f} (book as it was in 2024) or {lost * 7.6:.2f} (spread as published); "
                  f"swing {sd:.2f}; seen in 23 months: {see(gain, 1.9)} of 100 at 2024, {see(half, 1.9)} at half; needs {2.486 * sd / 1.9 ** .5:.1f}")


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
