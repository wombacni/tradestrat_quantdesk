# ruff: noqa: E501
"""Can a share be found by its past returns? Rehearsal for the map of models-r06, on two price sets the desk already has. COUNTS ONLY.

The left side plays the file without names: ext/us_panel, February 2016 to December 2021, another vendor. The right side is ext/sharadar/panel.
Month by month returns and the largest day of a month are compared; the symbol is only used afterwards, to see whether the match was right.
No rule, no portfolio, no mean return; no name is printed.

    QUANTDESK_STORE=... python scripts/research_center.py run -- python scripts/research/center/models/r06_fingerprint.py
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"]) / "ext"
TOL, TOL_DAY = 0.001, 0.001          # ten basis points on a month, ten on the largest day


def monthly_right(a, b):
    out = []
    for y in range(a, b + 1):
        d = pd.read_parquet(S / f"sharadar/panel/days/{y}.parquet", columns=["date", "sec", "ret"])
        d["m"] = pd.to_datetime(d["date"]).dt.to_period("M")
        d["lg"] = np.log1p(d["ret"].clip(lower=-0.9999))
        out.append(d.groupby(["sec", "m"]).agg(r=("lg", "sum"), x=("ret", "max"), n=("ret", "count")).reset_index())
    d = pd.concat(out)
    d["r"] = np.expm1(d["r"])
    L = pd.read_parquet(S / "sharadar/panel/lines.parquet").set_index("sec")
    d = d[d.sec.isin(L.index[L.common & ~L.unit]) & (d.n >= 15)]
    return d.pivot(index="sec", columns="m", values="r"), d.pivot(index="sec", columns="m", values="x"), L


def monthly_left():
    p = pd.read_parquet(S / "us_panel/price.parquet")
    if "date" in p.columns:
        p = p.set_index("date")
    p.index = pd.to_datetime(p.index)
    p = p.loc["2016-01-01":"2021-12-31"]
    ret = p.pct_change(fill_method=None)
    m = ret.index.to_period("M")
    n = ret.notna().groupby(m).sum()
    r = np.expm1(np.log1p(ret.clip(lower=-0.9999)).groupby(m).sum()).where(n >= 15)
    return r.T, ret.groupby(m).max().where(n >= 15).T


def alone(R, k, tol, starts):
    """Of all windows of k months: share of lines that no other line matches in every month."""
    ok = tot = 0
    A = R.to_numpy(np.float32)
    for s in starts:
        W = A[:, s:s + k]
        W = W[np.isfinite(W).all(1)]
        same = np.ones((len(W), len(W)), bool)
        for j in range(k):
            same &= np.abs(W[:, j][:, None] - W[:, j][None]) <= tol
        ok += int((same.sum(1) == 1).sum())
        tot += len(W)
    return ok / tot, tot


def main():
    R, X, L = monthly_right(1999, 2021)
    print("Sharadar, common lines with at least 15 days in the month:", R.shape)
    print("\nShare of lines that no other line matches in every month of a window (12 windows, 1999 to 2021)")
    st = np.linspace(0, R.shape[1] - 13, 12).astype(int)
    for tol in (0.0005, 0.001, 0.005):
        print(f"  within {tol * 1e4:.0f} bp:", {k: f"{alone(R, k, tol, st)[0]:.4%}" for k in (1, 2, 3, 4, 6, 12)})

    print("  the same with the largest day of each month, within 10 bp:", {k: f"{alone(X, k, 0.001, st)[0]:.4%}" for k in (1, 2, 3, 6, 12)})

    r, x = monthly_left()
    cols = [c for c in r.columns if c in R.columns and c >= pd.Period("2016-02")]
    r, x, R2, X2 = r[cols], x[cols], R[cols], X[cols]
    r = r[r.notna().sum(axis=1) >= 1]
    x = x.loc[r.index]
    sym = L.symbol.to_dict()
    rs = np.array([sym[s] for s in R2.index])
    print(f"\nRehearsal: {len(r)} lines of the other vendor, {len(R2)} of Sharadar, {len(cols)} months")
    A, B, AX, BX = r.to_numpy(), R2.to_numpy(), x.to_numpy(), X2.to_numpy()
    res = []
    for i in range(len(A)):
        have = np.isfinite(A[i])
        both = np.isfinite(B[:, have])
        hit = (np.abs(B[:, have] - A[i, have]) <= TOL) & both
        n, h = both.sum(1), hit.sum(1)
        o = np.argsort(-h, kind="stable")[:2]
        b = o[0]
        xb = np.abs(BX[b, have] - AX[i, have]) <= TOL_DAY
        res.append((r.index[i], have.sum(), n[b], h[b], h[o[1]], xb.sum(), R2.index[b], rs[b] == r.index[i], (rs == r.index[i]).any()))
    q = pd.DataFrame(res, columns=["sym", "months", "common", "hit", "second", "hitx", "sec", "right", "exists"])
    q["share"] = q.hit / q.months
    print("lines whose symbol exists on the other side:", int(q.exists.sum()), "of", len(q))
    e = q[q.exists & (q.months >= 6)]
    print("months that agree within 10 bp for the right partner, middle share and lower tenth:", e[e.right].share.median().round(3), e[e.right].share.quantile(.1).round(3))
    for need, lead in ((3, 2), (6, 3), (12, 6)):
        for share in (0.5, 0.7):
            f = q[(q.hit >= need) & (q.share >= share) & (q.hit - q.second >= lead)]
            ff = f[f.exists]
            g = f[f.hitx >= 0.5 * f.hit]
            can = q[q.exists & (q.months >= need)]
            print(f"rule: at least {need} months agree, {share:.0%} of all, {lead} more than the next: found {len(ff) / len(can):.1%} of those that could be; same symbol {ff.right.mean():.2%} ({int((~ff.right).sum())} others); with the largest day as second print {len(g) / max(len(f), 1):.1%} kept, same symbol {g[g.exists].right.mean():.2%}")
    f = q[(q.hit >= 6) & (q.share >= .5) & (q.hit - q.second >= 3)]
    o = f[f.exists & ~f.right]
    print("matches under another symbol:", len(o), "; months whose largest day agrees too, middle share of the agreeing months:", (o.hitx / o.hit).median().round(3), "; fewest agreeing months:", int(o.hit.min()))
    print("one line of Sharadar claimed twice:", int(f.sec.duplicated().sum()))
    live = f.sec.map(L.ended)
    print("found among lines that ended / live:", int(live.sum()), int((~live.astype(bool)).sum()))
    ql = q[q.exists].copy()
    ql["ended"] = ql.sym.map(dict(zip(L.symbol, L.ended, strict=True)))
    for v, g in ql[ql.months >= 6].groupby("ended"):
        print("  ended" if v else "  living", len(g), f"found {g.sym.isin(f.sym).mean():.1%}")


if __name__ == "__main__":
    main()
