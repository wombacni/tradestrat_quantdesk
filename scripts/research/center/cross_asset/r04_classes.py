# ruff: noqa: E501
"""Round cross_asset-r04, ground 1: two share classes of one company. Count, dollars, endings to 2021;
the gap itself (spread of its moves, bounce, how it comes back) to 31 Dec 2009 only. No rule, no return
after a signal. Statistics only.

    python r04_classes.py <scratch folder>
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DESIGN = pd.Timestamp("2009-12-31")
CLEAN = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean"
LAGS = [1, 2, 3, 5, 10, 21, 42, 63, 126, 250]


def variogram(g: pd.Series, ok: pd.Series, lags=LAGS) -> dict:
    """Mean squared change of the gap over h sessions, both ends on usable days; extreme 0.1% cut at 50%."""
    out = {}
    for h in lags:
        d = (g.shift(-h) - g)[ok & ok.shift(-h, fill_value=False)].dropna()
        out[h] = (d.clip(-0.5, 0.5) ** 2).sum(), len(d)
    return out


def pairs(out: Path) -> tuple[pd.DataFrame, dict]:
    t = pd.read_parquet(out / "r04_lines.parquet")
    t = t[t.kind == "cls"]
    d = pd.read_parquet(out / "r04_stocks.parquet")
    d = d[d.ticker.isin(t.ticker)]
    d["date"] = pd.to_datetime(d.date)
    by = {k: g.set_index("date").sort_index() for k, g in d.groupby("ticker")}
    rows, series = [], {}
    for cik, g in t.groupby("cik"):
        names = [n for n in g.ticker if n in by]
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = by[names[i]], by[names[j]]
                x = a.join(b, suffixes=("_a", "_b"), how="inner")
                if len(x) < 126:
                    continue
                ra = np.log(x.closeadj_a).diff(5).iloc[5::5]
                rb = np.log(x.closeadj_b).diff(5).iloc[5::5]
                half = ra.index <= x.index[min(len(x) - 1, 250)]
                rows.append({"cik": cik, "a": names[i], "b": names[j], "from": x.index[0], "to": x.index[-1], "n": len(x),
                             "corr_all": ra.corr(rb), "corr_first": ra[half].corr(rb[half]),
                             "ratio": float((x.closeunadj_a / x.closeunadj_b).median()),
                             "end_a": a.index[-1], "end_b": b.index[-1]})
                series[(names[i], names[j])] = x
    return pd.DataFrame(rows), series


def main(out: Path) -> None:
    p, s = pairs(out)
    print("pairs of common lines with one CIK and 126 common sessions:", len(p), "companies", p.cik.nunique())
    print("weekly link in the first year, deciles:", p.corr_first.quantile([.1, .2, .3, .4, .5, .6, .7, .8, .9]).round(2).tolist())
    near = (p.ratio.between(0.8, 1.25))
    print("middle price ratio within 0.8 to 1.25:", int(near.sum()), "; link above 0.5 among them", int((near & (p.corr_first > .5)).sum()))
    print("not near 1 but link above 0.5:", int((~near & (p.corr_first > .5)).sum()))
    p["use"] = near & (p.corr_first > 0.3)
    print("used (near 1, link above 0.3):", int(p.use.sum()), "companies", p[p.use].cik.nunique())
    p.to_parquet(out / "r04_class_pairs.parquet")

    rows = []
    for r in p[p.use].itertuples():
        x = s[(r.a, r.b)]
        both = (x.volume_a > 0) & (x.volume_b > 0)
        ua, ub = x.close_a * x.volume_a, x.close_b * x.volume_b
        thin = pd.concat([ua, ub], axis=1).min(axis=1)
        gap = np.log(x.closeunadj_a / x.closeunadj_b)
        for y, k in x.groupby(x.index.year).groups.items():
            if len(k) < 60:
                continue
            rows.append({"y": y, "pair": (r.a, r.b), "thin": float(thin.loc[k].median()), "thick": float(np.maximum(ua, ub).loc[k].median()),
                         "both": float(both.loc[k].mean()), "abs_gap": float(gap.loc[k].abs().median()) if y <= 2009 else np.nan,
                         "level": float(gap.loc[k].median()) if y <= 2009 else np.nan})
    q = pd.DataFrame(rows)
    print("\npairs by year; dollars a day of the THINNER line (middle of the year)")
    tab = q.groupby("y").agg(pairs=("pair", "size"), thin_mid=("thin", "median"), thick_mid=("thick", "median"), both_traded=("both", "median"),
                             over50k=("thin", lambda v: int((v > 5e4).sum())), over250k=("thin", lambda v: int((v > 2.5e5).sum())),
                             over1m=("thin", lambda v: int((v > 1e6).sum())), over10m=("thin", lambda v: int((v > 1e7).sum())),
                             gap_mid=("abs_gap", "median"), gap_p90=("abs_gap", lambda v: v.quantile(.9)))
    print(tab.round(3).to_string())

    act = pd.read_parquet(CLEAN / "actions.parquet")
    act["date"] = pd.to_datetime(act.date)
    ends = []
    for r in p[p.use].itertuples():
        for n, e, other in ((r.a, r.end_a, r.end_b), (r.b, r.end_b, r.end_a)):
            if e >= pd.Timestamp("2021-12-31") or e > other:
                continue
            near_ = act[(act.ticker == n) & (act.date >= e - pd.Timedelta(days=15)) & (act.date <= e + pd.Timedelta(days=60))]
            kinds = set(near_.action)
            why = ("bankrupt" if "bankruptcyliquidation" in kinds else "regulatory" if "regulatorydelisting" in kinds else
                   "taken over" if kinds & {"acquisitionby", "acquisitioncash", "acquisitionstock", "mergerto"} else
                   "voluntary" if "voluntarydelisting" in kinds else "only delisted" if "delisted" in kinds else "nothing on file")
            ends.append({"why": why, "alone": e < other, "y": e.year, "last_gap": abs(np.log(r.ratio))})
    e = pd.DataFrame(ends)
    print("\nhow a pair ends (a row a line; alone = the other line trades on)")
    print(e.groupby(["alone", "why"]).size().to_string())
    print("pairs ending because ONE line went, by year:", e[e.alone].groupby("y").size().to_dict())

    print("\nThe gap to 2009, by dollars a day of the thinner line. sd = root of the mean squared change over h sessions, in %")
    for label, lo, hi in (("under 50k", 0, 5e4), ("50k to 250k", 5e4, 2.5e5), ("250k to 1m", 2.5e5, 1e6), ("1m to 10m", 1e6, 1e7), ("over 10m", 1e7, 1e13), ("over 250k", 2.5e5, 1e13)):
        for mode in ("all days", "both traded well"):
            tot = {h: [0.0, 0] for h in LAGS}
            days = 0
            used = set()
            for r in p[p.use].itertuples():
                x = s[(r.a, r.b)]
                x = x[x.index <= DESIGN]
                if len(x) < 126:
                    continue
                thin = pd.concat([x.close_a * x.volume_a, x.close_b * x.volume_b], axis=1).min(axis=1)
                size = thin.rolling(63, min_periods=21).median()
                ok = (size >= lo) & (size < hi)
                if mode != "all days":
                    ok &= thin >= np.maximum(size * 0.5, 1)
                if ok.sum() < 63:
                    continue
                used.add(r.a)
                days += int(ok.sum())
                g = np.log(x.closeadj_a / x.closeadj_b)
                for h, (v, n) in variogram(g, ok).items():
                    tot[h][0] += v
                    tot[h][1] += n
            line = " ".join(f"{h}:{100 * np.sqrt(v / max(n, 1)):.2f}" for h, (v, n) in tot.items())
            print(f"{label:12s} {mode:17s} pairs {len(used):3d} pair-years {days / 252:6.0f}  {line}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
