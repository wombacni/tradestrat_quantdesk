# ruff: noqa: E501
"""models-r07, step 5: the headline (average of nine sensible settings), its swing by lot, and what a test could see.

    python r07_chances.py <scratch folder>       (after r07_tables.py)

Arithmetic gains; of the waits drawn by lot only standard deviations are printed.
"""
from __future__ import annotations

import sys
from statistics import NormalDist

import numpy as np
import pandas as pd
import r07_ceiling as rc
from r07_links import YEARS, table

WAITS, LINES, LOTS = (6, 12, 18), (0, .2, .4), 10
N = NormalDist()


def main() -> None:
    t = table(sys.argv[1])
    keep = np.asarray(t["times"] >= "2022-01-08")
    year, days = t["times"].year.to_numpy(), t["times"].normalize()
    mean = {}
    print("## the headline by arithmetic, points a year; without the cost saved, which waits by lot save too")
    rows = []
    for k in rc.DAY:
        for first4 in (rc.FIRST4, 1 / 6):
            old, rc.FIRST4 = rc.FIRST4, first4
            solved = {share: rc.slopes(t, k, 1 / 42, share) for share in (1, .5)}
            rc.FIRST4 = old
            for share, ab in solved.items():
                a, b = (np.array([ab[y][i] for y in YEARS])[year - 2022][:, None] for i in (0, 1))
                r = np.nan_to_num(a * t[k] + b * t["week"])
                x = pd.DataFrame([rc.implied(t, rc.timed(t, rc.by_rank(t[k], q), n), r, keep) for n in WAITS for q in LINES]).mean()
                rows.append({"fast": k, "first 4 h hold": round(first4, 3), "day ranking's share": share, **x})
                mean[k, first4, share] = x
    print(pd.DataFrame(rows).round(3).to_string(index=False))

    k, rng, got = "trees, 24 h, yearly", np.random.default_rng(20261230), []
    for _ in range(LOTS):
        d = rc.lot(t, k, rng)
        own = [rc.difference(t, rc.timed(t, rc.by_rank(d, q), n), days) for n in WAITS for q in LINES]
        got.append(pd.concat(own, axis=1).mean(axis=1).loc["2022-01-08":"2024-12-30"])
    g = pd.concat(got, axis=1)
    whole = g.std().mean() * 365 ** .5 * 100
    net = np.mean([(g[i] - g.drop(columns=i).mean(axis=1)).std() for i in g]) * 365 ** .5 * 100
    print(f"\nswing of the headline by lot, points a year: {whole:.2f}; less the mean of the other lots {net:.2f}; by year",
          {y: round(g[g.index.year == y].std().mean() * 365 ** .5 * 100, 2) for y in YEARS})
    z = N.inv_cdf(.95)
    print("\n## chances in 100 to see it (one-sided 5%, days independent)")
    for span, years in (("2022 to 2024", 2.98), ("23 months of 2025 and 2026", 1.9)):
        for name, s in (("against the week book", whole), ("against waits by lot", net)):
            need = (z + N.inv_cdf(.8)) * s / years ** .5
            line = {f"{what}": round(100 * (1 - N.cdf(z - gain / (s / years ** .5)))) for what, gain in (
                ("three years' strength", mean[k, rc.FIRST4, 1]["all"]), ("2024", mean[k, rc.FIRST4, 1][2024]),
                ("half of 2024", mean[k, rc.FIRST4, .5][2024]), ("2024, even first day", mean[k, 1 / 6, 1][2024]))}
            print(f"{span}, {name}: gain seen in 80 of 100 {need:.2f} points; {line}")


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
