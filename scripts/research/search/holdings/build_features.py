# ruff: noqa: E501
"""Stock and manager tables per quarter from the 13F books as public on the signal day (scratch folder, no stock return).

    <python> scripts/research/search/holdings/build_features.py

IDEAS AND VARIANTS, WRITTEN DOWN ON 27 DEC 2026 BEFORE ANY STOCK RETURN WAS LOOKED AT (only the published portfolios of
`s02_published.py` had been seen: high ownership among volatile stocks held up after its paper, breadth faded).

Manager classes, all from data public on the signal day:
  C  concentrated and active: 10 to 100 positions in panel stocks, these at least 70% of the book, book from USD 100M
  P  patient: C with the lowest third of average churn over the last 8 quarters (at least 6 known)
  H  hasty: C with the highest third of the same figure
  S  good record: C with the best fifth of the mean quarterly holdings return over the size group, last 12 quarters (at least 8)
Tilt = weight in the manager's own panel book less the weight the same stocks have by the value all institutions hold.
Universe: members of the Russell 1000 / 2000 and S&P 400 / 600 lists, price from USD 5, dollar volume from USD 5M, dead names in.
Quarterly, first session 48 days or more after the quarter end, filled at the next close. 50 names, equal weight.
Calm = lower half of 252-day volatility inside large and small companies.

Rank by prior (published evidence, long side, large enough stocks), highest first
  HO01 best ideas            a: most C managers with the stock among their 3 largest tilts; b: that count / all holders; c: a, calm
  HO02 patient consensus     a: largest sum of tilts of P; b: most net additions by P; c: a, calm
  HO07 residual ownership    a: highest among the fifth most volatile; b: highest overall; c: highest among calm
  HO06 persistence           a: net sold by institutions in 4 straight quarters, largest fall; b: net bought 4 quarters, largest rise
  HO08 conviction openings   a: most C managers opening at 2% of the book or more; b: that less full exits from 2% or more
  HO09 horizon of owners     a: lowest churn of owners; b: largest net purchase by H; c: a, calm
  HO05 crowding              a: C holdings in days of volume, highest; b: lowest (5 C holders or more); c: all but the crowded fifth with falling C holders
  HO04 breadth, new forms    a: new less exits among C / C managers; b: all managers, wider universe than US09
  HO03 managers with a good record   a: largest sum of tilts of S; b: most net additions by S
  HO10 large owner with conviction   a: a C manager holds 5% of the company or more and it is 5% of his book or more
  HO12 filing-day copying    a: C manager opens at 5% of the book or more, bought at the close after the filing day, 20 sessions; b: 60 sessions
  HO11 fund flows (N-PORT)   a: expected flow-driven buying; b: stocks most sold by funds with outflows (8 quarters of data only)
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from hlib import OUT, book, columns, link, quarter_of, signal_rows, stocks

M = 1_000_000


def prices(b: pd.DataFrame) -> pd.Series:
    x = b[~b["flag"] & (b["shares"] >= 100) & (b["value"] > 0)]
    return (x["value"] / x["shares"]).groupby(x["sec"]).median()


def main() -> None:
    s, z = stocks(), link()
    static = pd.Series(z["col"].to_numpy(), z["sec"].to_numpy())
    rows = {quarter_of(s["days"][t]): t for t in signal_rows()}
    ncol = len(s["names"])
    old_p: pd.Series | None = None
    churn, skill, feats, mans, opens = [], [], [], [], []
    for q in pd.date_range("2013-06-30", "2021-09-30", freq="QE"):
        t = rows.get(q)
        day = s["days"][t] if t is not None else q + pd.Timedelta(days=48)
        b = book(q, day)
        col = columns(b, t) if t is not None else static
        b["col"] = b["sec"].map(col).fillna(-1).astype(int)
        b = b[~b["flag"]]
        p = prices(b)
        g = b.groupby("mgr")["value"]
        man = pd.DataFrame({"book": g.sum(), "n": g.size()})
        x = b[b["col"] >= 0].groupby(["mgr", "col"], as_index=False).agg(shares=("shares", "sum"), value=("value", "sum"), sec=("sec", "first"))
        man["linked"] = x.groupby("mgr")["value"].sum()
        man["nl"] = x.groupby("mgr").size()
        man = man.fillna(0)
        man["C"] = man["nl"].between(10, 100) & (man["linked"] >= .7 * man["book"]) & (man["book"] >= 1e8)
        mkt = x.groupby("col")["value"].sum()
        x["w"] = x["value"] / x["mgr"].map(man["linked"])
        mv = x["col"].map(mkt)
        x["tilt"] = x["w"] - mv / mv.groupby(x["mgr"]).transform("sum")
        if old_p is not None:
            o = book(q - pd.offsets.QuarterEnd(1), day)
            o["col"] = o["sec"].map(col).fillna(-1).astype(int)
            o = o[~o["flag"] & (o["col"] >= 0)].groupby(["mgr", "col"], as_index=False).agg(shares=("shares", "sum"), value=("value", "sum"))
            both = np.intersect1d(o["mgr"].unique(), x["mgr"].unique())
            j = x[x["mgr"].isin(both)][["mgr", "col", "shares", "value", "w"]].merge(o[o["mgr"].isin(both)], on=["mgr", "col"], how="outer", suffixes=("", "0")).fillna(0)
            r = (j["shares"] / j["shares0"].replace(0, np.nan))[(j["shares"] > 0) & (j["shares0"] > 0)].groupby(j["col"]).median()
            split = r.where((r - 1).abs() > .15, 1.0)
            j["shares0"] *= j["col"].map(split).fillna(1.0)
            px = (x["value"] / x["shares"]).groupby(x["col"]).median()
            px0 = (o["value"] / o["shares"]).groupby(o["col"]).median() / split.reindex(np.arange(ncol)).fillna(1.0)
            j["d"] = (j["shares"] - j["shares0"]) * j["col"].map(px.combine_first(px0.dropna()))
            j["buy"], j["sell"] = j["d"].clip(lower=0), -j["d"].clip(upper=0)
            k = j.groupby("mgr").agg(buy=("buy", "sum"), sell=("sell", "sum"), v=("value", "sum"), v0=("value0", "sum"))
            churn.append((np.minimum(k["buy"], k["sell"]) / ((k["v"] + k["v0"]) / 2)).rename(q))
            # what the old book made to this quarter end over its size group (prices implied by the filings, no dividends)
            ret = (px / px0.dropna() - 1).clip(-.9, 3)
            size = pd.qcut(o.groupby("col")["value"].sum().rank(), 5, labels=False)
            ab = ret - ret.groupby(size.reindex(ret.index)).transform("mean")
            ow = o.assign(a=o["col"].map(ab)).dropna()
            skill.append(((ow["a"] * ow["value"]).groupby(ow["mgr"]).sum() / ow["value"].groupby(ow["mgr"]).sum()).rename(q))
            ch = pd.concat(churn[-8:], axis=1)
            sk = pd.concat(skill[-12:], axis=1)
            man["churn"] = ch.mean(axis=1).where(ch.notna().sum(axis=1) >= 6)
            man["skill"] = sk.mean(axis=1).where(sk.notna().sum(axis=1) >= 8)
            c = man["C"]
            man["P"] = c & (man["churn"] <= man.loc[c, "churn"].quantile(1 / 3))
            man["H"] = c & (man["churn"] >= man.loc[c, "churn"].quantile(2 / 3))
            man["S"] = c & (man["skill"] >= man.loc[c, "skill"].quantile(.8))
            mans.append(dict(quarter=q, **{a: int(man[a].sum()) for a in "CPHS"}, churn=man.loc[c, "churn"].median(), linked_C=man.loc[c, "linked"].sum() / 1e12))
            f = pd.DataFrame(index=np.arange(ncol))
            f["hold_A"] = x.groupby("col")["mgr"].size()
            f["shares_A"], f["value_A"] = x.groupby("col")["shares"].sum(), mkt
            xs = x.assign(top=x.groupby("mgr")["tilt"].rank(ascending=False) <= 3)
            j["w0"] = j["value0"] / j.groupby("mgr")["value0"].transform("sum")
            j["new"], j["exit"] = (j["shares0"] == 0) & (j["shares"] > 0), (j["shares"] == 0) & (j["shares0"] > 0)
            j["up"] = j["new"] | (j["shares"] > 1.1 * j["shares0"])
            j["down"] = j["exit"] | (j["shares"] < .9 * j["shares0"])
            for a in "ACPHS":
                own = xs if a == "A" else xs[xs["mgr"].map(man[a])]
                ch_ = j if a == "A" else j[j["mgr"].map(man[a]).fillna(False).astype(bool)]
                h, d = own.groupby("col"), ch_.groupby("col")
                f[f"n_{a}"] = h.size()
                f[f"tilt_{a}"] = h["tilt"].sum()
                f[f"best_{a}"] = h["top"].sum()
                f[f"val_{a}"] = h["value"].sum()
                f[f"new_{a}"], f[f"exit_{a}"] = d["new"].sum(), d["exit"].sum()
                f[f"up_{a}"], f[f"down_{a}"] = d["up"].sum(), d["down"].sum()
                f[f"dsh_{a}"], f[f"sh0_{a}"] = d["shares"].sum() - d["shares0"].sum(), d["shares0"].sum()
                f[f"mgrs_{a}"] = ch_["mgr"].nunique()
            jc = j[j["mgr"].map(man["C"]).fillna(False).astype(bool)]
            f["open2"] = (jc["new"] & (jc["w"] >= .02)).groupby(jc["col"]).sum()
            f["exit2"] = (jc["exit"] & (jc["w0"] >= .02)).groupby(jc["col"]).sum()
            xc = x.assign(ch=x["mgr"].map(man["churn"])).dropna(subset=["ch"])
            f["owner_churn"] = (xc["ch"] * xc["shares"]).groupby(xc["col"]).sum() / xc["shares"].groupby(xc["col"]).sum()
            big5 = x[x["mgr"].map(man["C"]) & (x["w"] >= .05)]
            f["block_sh"] = big5.groupby("col")["shares"].max()
            feats.append(f.fillna({c_: 0 for c_ in f.columns if c_ != "owner_churn"}).assign(quarter=q, col=np.arange(ncol)))
            n5 = jc[jc["new"] & (jc["w"] >= .05)][["mgr", "col", "w"]].assign(quarter=q)
            opens.append(n5)
        old_p = p
        print(q.date(), len(b), mans[-1] if mans else "", flush=True)
    pd.concat(feats).to_parquet(OUT / "feat.parquet")
    pd.concat(opens).to_parquet(OUT / "opens.parquet")
    pd.DataFrame(mans).to_csv(OUT / "mans.csv", index=False)


if __name__ == "__main__":
    main()
