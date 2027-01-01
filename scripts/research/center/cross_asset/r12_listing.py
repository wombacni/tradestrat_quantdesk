# ruff: noqa: E501
"""Round cross_asset-r12, breaking question (a), first half: is the first price in the file the true listing day?

Counts and volumes only, no return, no price against an earlier price.
 1. New papers that only replace an older line (merger, change of symbol): an older line of the same company or with the
    same usual payment ended within ten sessions before.
 2. Volume of the first sessions against the paper's own usual volume (middle of sessions 60 to 119): a new issue is
    handed on in its first days, an old paper that merely enters the file is not.
 3. Time from the first price to the first payment, and the size of that payment against the usual one: a new paper's first
    payment is odd (long or short first quarter), an old paper's is a whole one.

    python r12_listing.py <scratch folder>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd


def main(out: Path) -> None:
    t = pd.read_parquet(out / "papers.parquet").set_index("ticker")
    d = pd.read_parquet(out / "days.parquet")
    a = pd.read_parquet(out / "actions.parquet")
    n = t[t.new & t.par25].copy()
    div = a[(a.action == "dividend") & (a.value > 0)].sort_values("date")
    usual = div.groupby("ticker").value.median()
    sess = pd.DatetimeIndex(np.sort(d.date.unique()))
    pos = pd.Series(range(len(sess)), index=sess)

    # 1. replacements
    ended = t[t.end.notna()].copy()
    ended["p"] = pos.reindex(ended.end).to_numpy()
    rep = {}
    for k, r in n.iterrows():
        p = pos[r["first"]]
        near = ended[(ended.p >= p - 10) & (ended.p <= p + 2) & (ended.index != k) & (ended["first"] < r["first"])]
        same = near[near.cik == r.cik]
        if len(same) and k in usual and (abs(usual.reindex(same.index) / usual[k] - 1) < .005).any():
            rep[k] = "same company, same payment"
        elif k in usual and len(near) and (abs(usual.reindex(near.index) / usual[k] - 1) < 1e-6).any():
            rep[k] = "other company number, same payment"
        elif len(same):
            rep[k] = "same company, other or unknown payment"
    n["replaces"] = pd.Series(rep).reindex(n.index).fillna("")
    print("1. an older line ended within ten sessions of the first price")
    print(n.groupby(["replaces", "kind"]).size().unstack(fill_value=0).to_string())

    # 2. volume
    d = d[d.ticker.isin(n.index)].copy()
    d["k"] = d.groupby("ticker").cumcount()
    v = d.pivot(index="ticker", columns="k", values="volume")
    base = v.loc[:, 60:119].median(axis=1)
    rel = v.loc[:, :59].div(base.where(base > 0), axis=0)
    print("\n2. volume of session k over the paper's own middle volume of sessions 60 to 119 (middle paper, lower and upper quarter); papers", int(rel[0].notna().sum()))
    for lo, hi in ((0, 0), (1, 1), (2, 2), (3, 4), (5, 9), (10, 19), (20, 39), (40, 59)):
        m = rel.loc[:, lo:hi].mean(axis=1)
        print(f"   sessions {lo:>2} to {hi:>2}: {m.median():5.1f}  ({m.quantile(.25):.1f} to {m.quantile(.75):.1f})")
    early = rel.loc[:, 0:9].mean(axis=1)
    n["early"] = early
    print("   first ten sessions busier than twice the later ones:", f"{(early > 2).mean():.0%};", "quieter than the later ones:", f"{(early < 1).mean():.0%}")
    print("   by year, share of papers busier than twice:", (early > 2).groupby(n["first"].dt.year).mean().round(2).to_dict())
    print("   those that replace an older line, middle:", round(early[n.replaces.ne("")].median(), 1), "| all others:", round(early[n.replaces.eq("")].median(), 1))

    # 3. first payment
    f = div[div.ticker.isin(n.index)].merge(n["first"].rename("start"), left_on="ticker", right_index=True)
    f = f[f.date >= f.start]
    g = f.groupby("ticker")
    one = g.first()
    cnt = g.size()
    days = (one.date - one.start).dt.days
    size = (one.value / usual.reindex(one.index))[cnt >= 4]
    print("\n3. payments on file:", len(one), "of", len(n), "papers have one before 2022")
    print("   calendar days from first price to first payment, tenths:", days.quantile([.1, .25, .5, .75, .9]).round().astype(int).tolist())
    whole = (size - 1).abs() < .01
    print(f"   papers with four payments or more: {len(size)}; first payment equal to the usual one {whole.mean():.0%}, larger {(size >= 1.01).mean():.0%}, smaller {(size <= .99).mean():.0%}")
    print("   of those that replace an older line, equal:", f"{whole.reindex(n.index[n.replaces.ne('')]).dropna().astype(float).mean():.0%}")
    n["whole_first"] = whole.reindex(n.index)
    odd = n[(n.early < 1.5) & (n.whole_first == True) & n.replaces.eq("")]  # noqa: E712
    print("   quiet start AND whole first payment AND nothing replaced (may be old papers entering the file late):", len(odd))
    print("   by kind", odd.kind.value_counts().to_dict(), "by year", odd["first"].dt.year.value_counts().sort_index().to_dict())
    same = n.replaces.str.contains("same payment")
    print("   an older line with the same payment ended near by:", int(same.sum()), "| of these with a busy start, so new issues that happen to pay the same:", int((same & (n.early >= 1.5)).sum()))
    n["out"] = ((n.early < 1.5) & same) | n.index.isin(odd.index)
    print("   leave the round as no new issues:", int(n.out.sum()))
    n[["out", "kind", "first", "cik", "replaces", "early", "whole_first"]].to_parquet(out / "listing.parquet")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
