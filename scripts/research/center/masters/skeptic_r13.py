# ruff: noqa: E501
"""Round masters-r13, the skeptic's own count on the DESIGN. No return, no price after a decision day, nothing of 2022 or later.

Three signs rebuilt from forms.parquet without a line of r13_signs.py and compared case by case; how many companies the joint book
of the nine signs holds; how late the gifts were reported; what the silent did in the months around. Prints counts only.

    python skeptic_r13.py <scratch>/build
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

GOOD, BAD = ["buy", "silent", "kept"], ["free_sale", "sold_early", "silent_buyer", "gift", "short_plan", "quiet"]
DAY = pd.Timedelta(days=1)


def main() -> None:
    b = Path(sys.argv[1])
    f, g, days, s = (pd.read_parquet(b / f"{x}.parquet") for x in ("forms", "ground", "days", "signs"))
    f = f.reset_index(drop=True)
    u = g[g.full]
    key = pd.MultiIndex.from_frame(u[["cik", "m"]])
    above = set(key)
    s = s[pd.MultiIndex.from_frame(s[["cik", "m"]]).isin(key)]
    t = days.set_index("m").t
    f["k"] = f.when.dt.year * 12 + f.when.dt.month - 1
    f["m"] = np.r_[days.m, -1][np.searchsorted((days.t + DAY).to_numpy(), f.known.to_numpy(), side="right")]
    nd = f[~f.is_derivative]

    def against(name: str, mine: set) -> set:
        other = set(map(tuple, s[s.sign == name][["person", "cik", "m"]].to_numpy()))
        print(f"{name}: r13_signs {len(other)}, mine {len(mine)}, both {len(other & mine)}, only r13_signs {len(other - mine)}, only mine {len(mine - other)}")
        return other - mine

    for code, name in (("S", "silent"), ("P", "silent_buyer")):
        first = nd[nd.transaction_code == code].groupby(["person", "cik", "k"]).known.min().to_dict()
        seen = {k: v.to_numpy() for k, v in f.groupby(["person", "cik"]).known}
        h = nd[nd.shares_owned_after.notna()]
        pots = {k: v for k, v in h.assign(pot=h.ownership_type.fillna("") + h.indirect_ownership_nature.fillna(""))[["person", "cik", "pot", "known", "shares_owned_after"]].groupby(["person", "cik"])} if code == "S" else {}
        mine, late, none = set(), set(), set()
        for (p, c, k), known in first.items():
            m = k + 13
            if (c, m) not in above or (p, c, k - 12) not in first:
                continue
            end = t[m] + DAY
            if first.get((p, c, k + 12), end) < end:
                continue
            x = seen[(p, c)]
            x = x[x < end.to_datetime64()]
            if not len(x) or x[-1] <= np.datetime64(pd.Timestamp(year=(k + 1) // 12, month=(k + 1) % 12 + 1, day=10)):
                continue
            if code == "S":
                v = pots.get((p, c))
                if v is None or not v[v.known < end].drop_duplicates("pot", keep="last").shares_owned_after.sum() > 0:
                    none.add((p, c, m))
                    continue
            if max(known, first[(p, c, k - 12)]) >= end:
                late.add((p, c, m))
                continue
            mine.add((p, c, m))
        extra = against(name, mine)
        print(f"   only r13_signs: a habit that was not yet on file on the evening of t {len(extra & late)}, holds nothing by my count {len(extra & none)}")

    e = f[f.is_derivative & f.transaction_code.isin(["M", "X"]) & (f.conversion_or_exercise_price > 0) & (f.lag <= 10)].copy()
    e["pay"] = e.underlying_shares.fillna(e.shares) * e.conversion_or_exercise_price
    e["left"] = (e.expiry - e.when).dt.days.fillna(-1)
    q = e.groupby(["person", "cik", "when"]).agg(pay=("pay", "sum"), left=("left", "min"), known=("known", "max")).reset_index()
    q = q[(q.pay >= 1e4) & (q.left > 365)]
    sure = np.maximum(q.known.to_numpy(), (q.when + 14 * DAY).to_numpy())
    q["m"] = np.r_[days.m, -1][np.searchsorted((days.t + DAY).to_numpy(), sure, side="right")]
    q = q[(sure >= np.datetime64("2008-12-04")) & pd.MultiIndex.from_frame(q[["cik", "m"]]).isin(key)].reset_index(drop=True)
    o = nd[nd.transaction_code.isin(["S", "F", "D", "G"]) & (nd.acquired_disposed == "D")][["person", "cik", "when", "known"]]
    j = q.assign(t=q.m.map(t)).reset_index(names="e")[["e", "person", "cik", "when", "t"]].merge(o, on=["person", "cik"], suffixes=("", "_o"))
    gap = (j.when_o - j.when).dt.days
    against("kept", set(map(tuple, q[~q.index.isin(j.e[gap.between(0, 10) & (j.known < j.t + DAY)])][["person", "cik", "m"]].to_numpy())))

    def held(name: str) -> np.ndarray:
        x = s[s.sign == name][["cik", "m"]].drop_duplicates()
        return key.isin(pd.MultiIndex.from_frame(pd.concat([x.assign(m=x.m + i) for i in range(3)]).drop_duplicates()))

    z = pd.DataFrame({n: held(n) for n in GOOD + BAD})
    score = z[GOOD].sum(axis=1) - z[BAD].sum(axis=1)
    n = pd.DataFrame({f"{a} {v:+d}": (score >= v if v > 0 else score <= v) for a, v in (("at least", 2), ("at least", 1), ("at most", -1), ("at most", -2))}).groupby(u.m.to_numpy()).sum()
    print("joint count of the nine signs of the page, companies held: middle month", n.median().astype(int).to_dict(), "lowest", n.min().to_dict())
    print("held for `kept`, also under a bad sign:", round(float(z[BAD].any(axis=1)[z.kept].mean()), 2))

    x = nd[(nd.transaction_code == "G") & (nd.acquired_disposed == "D") & (nd.lag <= 60) & ~(nd.family & ~nd.charity)].groupby(["person", "cik", "m"]).lag.min()
    lag = x.reindex(pd.MultiIndex.from_frame(s[s.sign == "gift"][["person", "cik", "m"]]))
    print("gift cases reported within 2, in 3 to 20, after 20 business days:", [round(float(v), 2) for v in ((lag <= 2).mean(), lag.between(3, 20).mean(), (lag > 20).mean())])

    first = nd[nd.transaction_code == "S"].groupby(["person", "cik", "k"]).known.min()
    for name in ("silent", "habit_sale"):
        x = s[s.sign == name]
        end = (x.m.map(t) + DAY).to_numpy()
        sold = [first.reindex(pd.MultiIndex.from_arrays([x.person, x.cik, x.m - i])).to_numpy() < end for i in range(2, 13)]
        print(f"{name}: sold in one of the two months before {np.mean(sold[0] | sold[1]):.2f}; in six or more of the eleven other months {np.mean(np.sum(sold, axis=0) >= 6):.2f}")
    x = s[s.sign == "buy"]
    year = set(map(tuple, nd[nd.transaction_code.isin(["P", "S"])].assign(y=nd.k // 12)[["person", "cik", "y"]].drop_duplicates().to_numpy()))
    three = [all((p, c, (m - 1) // 12 - i) in year for i in (1, 2, 3)) for p, c, m in zip(x.person, x.cik, x.m, strict=True)]
    print(f"buy: has traded in each of the three years before, so a habit could be known at all {np.mean(three):.2f}")


if __name__ == "__main__":
    main()
