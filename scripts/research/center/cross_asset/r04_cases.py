# ruff: noqa: E501
"""Round cross_asset-r04, preferred shares, to 31 Dec 2018: how much of the pull back is only bounce that lasts,
whether it is there every year, what kind of sisters they are, and how many separate cases of a stretched gap
there are, by the condition they carry. Nothing after a case is looked at. Statistics only.

    python r04_cases.py <scratch folder>
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from r04_chances import fit, show
from r04_classes import LAGS, variogram
from r04_preferreds import DESIGN, load

CLEAN = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean"


def main(out: Path) -> None:
    t, by = load(out)
    t = t[t.kind == "pfd"]
    groups = {c: [n for n in g.ticker if n in by] for c, g in t.groupby("cik")}
    a = pd.read_parquet(CLEAN / "actions.parquet")
    a = a[(a.action == "dividend") & a.ticker.isin(t.ticker)].copy()
    a["date"] = pd.to_datetime(a.date)
    pay = {k: g.sort_values("date") for k, g in a[a.date <= DESIGN].groupby("ticker")}

    pair = {}
    for c, names in groups.items():
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                x = by[names[i]].join(by[names[j]], suffixes=("_a", "_b"), how="inner")
                x = x[x.index <= DESIGN]
                if len(x) < 63:
                    continue
                size = pd.concat([x.close_a * x.volume_a, x.close_b * x.volume_b], axis=1).min(axis=1).rolling(63, min_periods=21).median()
                adj = np.log(x.closeadj_a / x.closeadj_b)
                mid = adj - np.log(x.close_a / x.close_b) + np.log((x.high_a + x.low_a) / (x.high_b + x.low_b))
                par = x.closeunadj_a.between(10, 35) & x.closeunadj_b.between(10, 35)
                pair[(c, names[i], names[j])] = pd.DataFrame({"g": adj, "m": mid, "size": size.where(par)})

    def shape(name: str, col: str, lo: float, hi: float, years=None) -> None:
        tot: dict = {}
        for (c, _, _), x in pair.items():
            ok = (x["size"] >= lo) & (x["size"] < hi)
            if years:
                ok &= x.index.year.isin(years)
            if ok.sum() < 40:
                continue
            u = tot.setdefault(c, {h: [0.0, 0] for h in LAGS})
            for h, (v, n) in variogram(x[col], ok).items():
                u[h][0] += v
                u[h][1] += n
        z = pd.DataFrame([{h: 1e4 * v / n if n else np.nan for h, (v, n) in u.items()} for u in tot.values()])
        v = z.median().to_numpy(float)
        print(f"\n{name}: issuers {len(z)}, middle issuer, root of mean squared change % " + " ".join(f"{h}:{np.sqrt(q):.2f}" for h, q in zip(LAGS, v, strict=True)))
        if np.isfinite(v).all():
            show("   ", v, fit(v))

    for name, lo, hi in (("100k to 300k", 1e5, 3e5), ("300k to 1m", 3e5, 1e6), ("over 1m", 1e6, 1e13)):
        shape(name + ", last price", "g", lo, hi)
        shape(name + ", middle of the day's range", "m", lo, hi)
    for y in (2014, 2015, 2016, 2017, 2018):
        shape(f"{y}, from 100k, last price", "g", 1e5, 1e13, [y])

    # what kind of sisters: coupon from the dividends (a year's sum over 25), steady or changing
    kind = {}
    for n, g in pay.items():
        v = g.value.to_numpy(float)
        v = v[v > 0]
        if len(v) < 4:
            continue
        gap = g.date.diff().dt.days.median()
        per = 12 if gap < 45 else 4 if gap < 120 else 2
        mid = float(np.median(v))
        kind[n] = (mid * per / 25 * 100, float((np.abs(v / mid - 1) < 0.02).mean()), per)
    k = pd.DataFrame(kind, index=["coupon", "steady", "per"]).T
    print("\nseries with four or more dividends to 2018:", len(k), "| coupon quartiles", k.coupon.quantile([.1, .25, .5, .75, .9]).round(2).tolist(), "| steady (9 of 10 the same):", int((k.steady >= .9).sum()), "| paid monthly", int((k.per == 12).sum()))
    both = [(p, abs(k.coupon[p[1]] - k.coupon[p[2]]), min(k.steady[p[1]], k.steady[p[2]])) for p, x in pair.items() if p[1] in k.index and p[2] in k.index and (x["size"] >= 1e5).sum() >= 63]
    z = pd.DataFrame(both, columns=["p", "diff", "steady"])
    print("pairs of sisters with coupons known:", len(z), "| both steady", int((z.steady >= .9).sum()), "| and coupons within 0.5 point", int(((z.steady >= .9) & (z["diff"] <= .5)).sum()),
          "| within 1 point", int(((z.steady >= .9) & (z["diff"] <= 1)).sum()), "| issuers behind the last", z[(z.steady >= .9) & (z["diff"] <= 1)].p.map(lambda q: q[0]).nunique())

    # separate cases of a stretched gap: a series X% cheap against its issuer's others and its own mean of 126 days
    allr = pd.concat({n: np.log(by[n].closeadj).diff().clip(-.2, .2) for n in set(t.ticker) & set(by)}, axis=1, sort=True)
    mkt = allr[allr.index <= DESIGN].median(axis=1).rolling(21).sum()
    rows = []
    for c, names in groups.items():
        x = {n: by[n][by[n].index <= DESIGN] for n in names}
        x = {n: v for n, v in x.items() if len(v) > 150}
        if len(x) < 2:
            continue
        p = pd.DataFrame({n: np.log(v.closeadj) for n, v in x.items()})
        usd = pd.DataFrame({n: v.close * v.volume for n, v in x.items()})
        raw = pd.DataFrame({n: v.closeunadj for n, v in x.items()})
        size = usd.rolling(63, min_periods=21).median()
        ok = (size >= 1e5) & (raw >= 10) & (raw <= 35)
        rel = p.where(ok)
        rel = rel.sub(rel.mean(axis=1), axis=0).where(ok.sum(axis=1) >= 2)
        dev = rel - rel.rolling(126, min_periods=100).mean()
        busy = usd.rolling(5).mean() / size
        for need in (0.015, 0.025):
            for n in rel:
                hit = dev[n] < -need
                new = hit & ~(hit.shift(1, fill_value=False).rolling(21, min_periods=1).max() > 0)
                others = [m for m in rel if m != n]
                for d in new.index[new]:
                    fell = (rel[n].diff(10)).get(d, np.nan)
                    rows.append({"need": need, "c": c, "y": d.year, "w": d.to_period("W"), "busy": busy[n].get(d, np.nan) > 1.5 and busy.loc[d, others].median() < 1.5,
                                 "quiet": busy[n].get(d, np.nan) < 1.0, "fast": fell < -0.6 * need, "above25": raw[n].get(d) > 25, "down": mkt.get(d, 0) < -0.01})
    e = pd.DataFrame(rows)
    print("\nseparate cases (a series, 21 calm days before), by year; and how many carry each condition")
    for need, g in e.groupby("need"):
        print(f"cheaper than usual by {100 * need}%: ", g.groupby("y").size().to_dict(), "issuers", g.c.nunique(), "weeks", g.w.nunique())
        print("   ", {c: int(g[c].sum()) for c in ("busy", "quiet", "fast", "above25", "down")}, "of", len(g))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
