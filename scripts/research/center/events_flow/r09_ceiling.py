"""events_flow-r09, before the fit: the target alone. Coins by period, how noisy the target is, how
much of it is a
fixed level of the coin. No public input beyond the returns of 1, 7 and 28 days enters.

    python scripts/research/center/events_flow/r09_ceiling.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import r09_state as s

SPLIT = pd.Timestamp(
    "2024-08-01"
)  # the midnight of 1 August 2024 ends July: the last day of the fit


def main() -> None:
    t = s.changes()
    close = s.closes(set(t.contract))
    h = s.holders(s.in_dollars(t, close), close)
    ids = np.unique(h.account)
    rng = np.random.default_rng(9)
    rows = []
    for k in range(20):
        half = rng.permutation(len(ids)) % 2
        x = s.table(h, close, half[np.searchsorted(ids, h.account)])
        c = s.cells(x, list(s.RETURNS)).reset_index()
        d, r = c.d.to_numpy(), c[list(s.RETURNS)].to_numpy()
        a, b, y = (s.rest(c[n].to_numpy(), r, d) for n in ("uw0", "uw1", "uw"))
        day = s.by_day(a, b, d)
        old = c.d <= SPLIT
        out = {"fit": day[day.index <= SPLIT].mean(), "last": day[day.index > SPLIT].mean()}
        for name, w in (("fit", old), ("last", ~old)):
            w = w.to_numpy()
            e = [
                s.rest(s.level_off(s.log_odds(c[u][w], c[n][w]), c.coin.to_numpy()[w]), r[w], d[w])
                for u, n in (("uw0", "n0"), ("uw1", "n1"))
            ]
            out[f"{name}, coin's mean out"] = s.by_day(*e, d[w]).mean()
        rows.append(out)
        if k == 0:
            f = pd.DataFrame({"coin": c.coin, "y": y, "n": c.n, "old": old})
            print("coin-days, middle number of buyers, and mean of the rest by coin (fit months)")
            print(
                pd.concat(
                    {
                        "days fit": f[f.old].groupby("coin").size(),
                        "days last": f[~f.old].groupby("coin").size(),
                        "buyers fit": f[f.old].groupby("coin").n.median(),
                        "buyers last": f[~f.old].groupby("coin").n.median(),
                        "mean rest fit": f[f.old].groupby("coin").y.mean().round(2),
                        "swing of rest fit": f[f.old].groupby("coin").y.std().round(2),
                    },
                    axis=1,
                ).to_string()
            )
            o = f[f.old]
            print(
                "share of the rest's variance that is a fixed level of the coin, fit months:",
                round(1 - (o.y - o.groupby("coin").y.transform("mean")).var() / o.y.var(), 3),
            )
            fixed = o.groupby("coin").y.transform("mean").to_numpy()
            i = old.to_numpy()
            print(
                "the best fixed level of each coin, chosen afterwards, reaches in the fit months:",
                round(s.by_day(y[i], s.rest(fixed, r[i], d[i]), d[i]).mean(), 3),
            )
            for n, w in (("fit", old), ("last", ~old)):
                g = c[w].groupby("d").size()
                print(
                    n,
                    "coin-days",
                    int(w.sum()),
                    "days",
                    len(g),
                    "coins",
                    c.coin[w].nunique(),
                    "coins on a middle day",
                    g.median(),
                    "least",
                    g.min(),
                    "most",
                    g.max(),
                )
            u = (
                pd.DataFrame({"d": c.d, "coin": c.coin, "y": y})[old]
                .set_index(["d", "coin"])
                .y.unstack()
                .asfreq("D")
            )
            for lag in (1, 7, 28, 56, 91):
                z = (
                    pd.concat({"a": u.stack(), "b": u.shift(lag).stack()}, axis=1)
                    .dropna()
                    .reset_index()
                )
                same = s.by_day(z.a.to_numpy(), z.b.to_numpy(), z.d.to_numpy()).mean()
                print(f"the rest against itself {lag} days earlier, fit months: {same:.2f}")
    f = pd.DataFrame(rows).agg(["mean", "std"]).T
    f["whole target, trust"] = 2 * f["mean"] / (1 + f["mean"])
    f["highest correlation of a perfect learner"] = np.sqrt(f["whole target, trust"])
    print("agreement of two random halves of the accounts, 20 splits")
    print(f.round(3).to_string())


if __name__ == "__main__":
    main()
