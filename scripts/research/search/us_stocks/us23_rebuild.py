# ruff: noqa: E501
"""US23 c rebuilt from its written definition only (area file), before the first agent's code was opened."""

import sys

import numpy as np
import pandas as pd
from v2_core import NOT, OUT, Panel, line, nw, pick, run


def us23(p: Panel, t: int, held: set, n=40, keep=80, half=0.5):
    x = p.at(t)
    x = x[~x["sector"].isin(NOT)]
    calm = x[x.groupby("sector")["vol"].rank(pct=True) <= half]
    ocf = calm["operating_cash_flow"].fillna(calm["ocf_fy"])
    s = (
        ocf + calm["research_and_development"].fillna(0) + calm["interest_expense"].fillna(0)
    ) / calm["total_assets"]
    s = s.where(calm["total_assets"] > 0).dropna()
    r = s.groupby(calm["sector"].reindex(s.index)).rank(pct=True)
    return pick(r, held, n, keep), x, calm, s


def books(p, n=40, keep=80, half=0.5, offset=0):
    out, held, ew, pool, ewall = {}, set(), {}, {}, {}
    for t in p.signals:
        t += offset
        if t >= len(p.days) - 2:
            continue
        h, x, calm, _ = us23(p, t, held, n, keep, half)
        held = set(h)
        out[t] = {j: 1 / len(h) for j in h}
        ew[t] = {j: 1 / len(x) for j in x.index}
        pool[t] = {j: 1 / len(calm) for j in calm.index}
        a = p.at(t)
        ewall[t] = {j: 1 / len(a) for j in a.index}
    return out, ew, pool, ewall


if __name__ == "__main__":
    res = {}
    for tag in sys.argv[1:] or ["S", "R"]:
        p = Panel(tag)
        b, ew, pool, ewall = books(p)
        cov = np.mean([p.at(t)["total_assets"].notna().mean() for t in p.signals])
        print(
            tag,
            "eligible",
            int(np.mean([len(v) for v in ewall.values()])),
            "non-fin",
            int(np.mean([len(v) for v in ew.values()])),
            "pool",
            int(np.mean([len(v) for v in pool.values()])),
            f"with filings {cov:.3f}",
        )
        r = run(p, b)
        s = pd.DataFrame(
            {
                "book": r,
                "ew_nonfin": run(p, ew),
                "ew_all": run(p, ewall),
                "pool": run(p, pool),
                "book2x": run(p, b, times=2),
            }
        )
        s["spy"], s["rf"] = p.spy, p.rf
        s.to_parquet(OUT / f"us23_{tag}.parquet")
        pd.to_pickle(
            {p.days[t]: {p.names[j]: w for j, w in v.items()} for t, v in b.items()},
            OUT / f"us23_{tag}_books.pkl",
        )
        print("turnover", round(r.attrs["turn"], 2))
        for c in ["book", "book2x", "ew_nonfin", "ew_all", "pool", "spy"]:
            print(f"  {c:10s}", {k: round(v, 3) for k, v in line(s[c]).items()})
        for c in ["ew_all", "ew_nonfin", "pool", "spy"]:
            a, ta, sa, be = nw(s["book"] - s["rf"], s[c] - s["rf"])
            d, td, sd, _ = nw(s["book"] - s[c])
            print(
                f"  vs {c}: excess {d:+.3f} (t {td:.1f}), alpha {a:+.3f} +-{1.96 * sa:.3f} (t {ta:.1f}) beta {be[0]:.2f}"
            )
