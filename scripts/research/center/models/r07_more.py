# ruff: noqa: E501
"""models-r07, step 3 continued: (a) a wider form, which also brings known exits forward; (b) the swing of the difference.

    python r07_more.py <scratch folder>          (after r07_tables.py)

(a) is arithmetic as in r07_ceiling.py. (b) draws waits by lot on real prices and prints standard deviations only, no mean.
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from r07_ceiling import COST, by_rank, difference, implied, lot, slopes, timed
from r07_links import YEARS, table

K = "trees, 24 h, yearly"


def early(t: dict, due: np.ndarray, rank: np.ndarray, line: float, n: int) -> np.ndarray:
    """The week book's units, less those that leave within ``n`` steps in coins the day ranking is against. A part once closed
    early stays closed."""
    out, gone = np.empty_like(t["units"]), np.zeros_like(t["units"])         # gone[j]: units due at j, closed already
    size = len(out)
    for i in range(size):
        j = slice(i + 1, min(i + 1 + n, size))
        held = np.sign(t["units"][i])
        bad = np.nan_to_num(rank[i] * held) < -line
        gone[j] = np.where(bad & (np.sign(due[j]) == held), due[j], gone[j])
        out[i] = t["units"][i] - gone[i + 1:i + 1 + 42].sum(0)
    return out


def main() -> None:
    folder = sys.argv[1]
    t = table(folder)
    due = np.load(folder + "/due.npy")
    keep = np.asarray(t["times"] >= "2022-01-08")
    year = t["times"].year.to_numpy()
    r, half = (np.nan_to_num(sum(np.array([ab[y][i] for y in YEARS])[year - 2022][:, None] * x for i, x in enumerate((t[K], t["week"]))))
               for ab in (slopes(t, K, 1 / 42, share) for share in (1, .5)))
    rows = []
    for n, name in ((6, "1 day"), (12, "2 days"), (18, "3 days")):
        for q in (0, .2, .4, .6):
            t2 = t | {"units": early(t, due, t[K], q, n)}
            for what, h in (("exits forward", t2["units"]), ("waits and exits forward", timed(t2, by_rank(t[K], q), n))):
                rows.append({"span": name, "line": q, "form": what, **implied(t, h, r, keep), "2024 halved": implied(t, h, half, keep)[2024]})
    x = pd.DataFrame(rows)
    x["2024 with cost"] = x[2024] + x["cost saved"]
    print("## wider form, trees yearly, points a year; cost at", COST * 1e4, "bp a trade")
    print(x.round(3).to_string(index=False))

    print("\n## swing of the difference to the week book, waits by lot, points a year (standard deviations only)")
    rng, days = np.random.default_rng(20261230), t["times"].normalize()
    rows = []
    for n, name in ((6, "1 day"), (12, "2 days"), (18, "3 days"), (42, "7 days")):
        for q in (0, .4):
            got = []
            for _ in range(12):
                h = timed(t, by_rank(lot(t, K, rng), q), n)
                got.append(difference(t, h, days).loc["2022-01-08":"2024-12-30"])
            g = pd.concat(got, axis=1)
            m = implied(t, h, r, keep)
            week = g.groupby(np.arange(len(g)) // 7).sum()
            rows.append({"wait": name, "line": q, "swing a year, days": g.std().mean() * 365 ** .5 * 100,
                         "swing a year, weeks": week.std().mean() * (365 / 7) ** .5 * 100,
                         **{f"{y}": g[g.index.year == y].std().mean() * 365 ** .5 * 100 for y in YEARS},
                         "link of two lots": g.corr().to_numpy()[np.triu_indices(12, 1)].mean(),
                         "swing lot less mean of the others": (g.iloc[:, 0] - g.iloc[:, 1:].mean(axis=1)).std() * 365 ** .5 * 100,
                         "away": m["away"], "traded a day": m["traded a day"]})
    print(pd.DataFrame(rows).round(3).to_string(index=False))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
