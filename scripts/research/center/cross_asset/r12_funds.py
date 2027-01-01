# ruff: noqa: E501
"""Round cross_asset-r12, breaking question (b): on which day do the index funds take up a new paper, and can it be known?

A. Holdings (N-PORT, report dates September 2019 to December 2021 only): share of the new papers that an index fund holds
   at its report date, by the full months since the first price.
B. Volume: traded shares on the days on which an index is redrawn against the paper's other days near by, by the age of the
   paper. S&P rule: third Friday of January, April, July, October (to January 2019). ICE rule: last session of the month
   (from November 2019). Placebo days beside them. February to October 2019 was a slow move from one to the other.
No return, no level of a price.

    python r12_funds.py <scratch folder>
"""
from __future__ import annotations

import glob
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(os.environ["QUANTDESK_STORE"]) / "ext/sec_nport_holdings/raw/data"
FUNDS = {"S000013499": "PFF", "S000019228": "PGX", "S000026152": "PSK", "S000013788": "PGF", "S000045020": "VRP", "S000037179": "PFXF", "S000058429": "PFFD", "S000034980": "FPE (active)"}
QUARTERS = ["2019q4"] + [f"{y}q{i}" for y in (2020, 2021) for i in (1, 2, 3, 4)] + ["2022q1"]


def holdings(out: Path) -> pd.DataFrame:
    p = out / "fund_holdings.parquet"
    if p.exists():
        return pd.read_parquet(p)
    parts = []
    for q in QUARTERS:
        for g in sorted(glob.glob(str(RAW / f"holdings/kind={q}/*.parquet"))):
            x = pd.read_parquet(g, columns=["accession_number", "series_id", "report_date", "cusip", "issuer_title", "balance", "value_usd", "percent_of_net_assets"], filters=[("series_id", "in", list(FUNDS)), ("report_date", "<=", pd.Timestamp("2021-12-31").date())])
            parts.append(x)
    h = pd.concat(parts)
    h["report_date"] = pd.to_datetime(h.report_date)
    assert h.report_date.max() <= pd.Timestamp("2021-12-31")
    h = h.sort_values("accession_number").drop_duplicates(["series_id", "report_date", "cusip"], keep="last")
    h["fund"] = h.series_id.map(FUNDS)
    h.to_parquet(p)
    return h


def main(out: Path) -> None:
    t = pd.read_parquet(out / "papers.parquet")
    t = t[t.par25].copy()
    h = holdings(out)
    print("A. report dates and lines held\n" + h.groupby(["fund", "report_date"]).size().unstack(0).to_string())
    key = t[["ticker", "cusips"]].assign(cusip=t.cusips.str.split()).explode("cusip")
    key["cusip"] = key.cusip.str.strip(",")
    held = h.merge(key[["ticker", "cusip"]], on="cusip")
    got = held.groupby(["fund", "report_date"]).ticker.nunique() / h.groupby(["fund", "report_date"]).size()
    print("\nshare of a fund's lines found among our 25-dollar papers, middle:", got.groupby("fund").median().round(2).to_dict())
    n = t[t["first"] >= "2018-10-01"]
    rows = []
    for (fund, rd), g in held.groupby(["fund", "report_date"]):
        alive = n[(n["first"] <= rd) & ~(n.end <= rd)]
        m = (rd.year - alive["first"].dt.year) * 12 + rd.month - alive["first"].dt.month
        rows.append(pd.DataFrame({"fund": fund, "rd": rd, "ticker": alive.ticker, "kind": alive.kind, "months": m, "held": alive.ticker.isin(g.ticker)}))
    r = pd.concat(rows)
    r["age"] = pd.cut(r.months, [-1, 0, 1, 2, 3, 4, 5, 6, 8, 11, 17, 40], labels=["same month", "1", "2", "3", "4", "5", "6", "7 to 8", "9 to 11", "12 to 17", "later"])
    full = r[~((r.fund == "PFF") & (r.rd < "2019-11-01"))]
    for kind in ("pfd", "etd"):
        x = full[full.kind == kind]
        print(f"\n{kind}: % of papers alive and held at the report date, by months between first price and report date; last line: cases for PFF")
        print((100 * x.pivot_table(index="fund", columns="age", values="held", aggfunc="mean", observed=True)).round().to_string())
        print(x[x.fund == "PFF"].groupby("age", observed=True).size().to_dict())
    # of the papers ever held: at which age are they first seen
    pf = full[(full.fund == "PFF")]
    ever = pf.groupby("ticker").held.transform("max")
    print("\nPFF, preferred shares and bonds it holds at some report date: % held by age", (100 * pf[ever].groupby("age", observed=True).held.mean()).round().astype(int).to_dict())

    # B. volume
    d = pd.read_parquet(out / "days.parquet", columns=["ticker", "date", "volume"])
    d = d[d.ticker.isin(t.ticker) & (d.date >= "2015-01-01")].sort_values(["ticker", "date"])
    d["age"] = d.groupby("ticker").cumcount()
    d.loc[d.ticker.isin(t.ticker[~t.new]), "age"] += 756
    g = d.groupby("ticker").volume
    near = pd.concat([g.shift(k) for k in (-10, -9, -8, -7, -6, -5, 5, 6, 7, 8, 9, 10)], axis=1).median(axis=1)
    d["x"] = (d.volume / near.where(near > 0)).replace(np.inf, np.nan)
    s = pd.DatetimeIndex(sorted(d.date.unique()))
    sd = pd.Series(s, index=s)
    third = [x for x in s if x.weekday() == 4 and 15 <= x.day <= 21]
    sp = [x for x in third if x.month in (1, 4, 7, 10)]
    first = [x for x in s if x.weekday() == 4 and x.day <= 7 and x.month in (1, 4, 7, 10)]
    other3 = [x for x in third if x.month not in (1, 3, 4, 6, 7, 9, 10, 12)]
    last = list(sd.groupby([s.year, s.month]).max())
    prev = [s[s.get_loc(x) - 1] for x in last]
    mid = [s[s.get_loc(x) - 10] for x in last]
    bins = pd.cut(d.age, [9, 19, 41, 62, 125, 251, 9999], labels=["10 to 19", "20 to 41", "42 to 62", "63 to 125", "126 to 251", "older"])
    sets = {"S&P years, third Friday Jan Apr Jul Oct": (sp, "2015-01-01", "2019-01-31"), "   third Friday of other months": (other3, "2015-01-01", "2019-01-31"), "   first Friday Jan Apr Jul Oct": (first, "2015-01-01", "2019-01-31"), "   last session of the month": (last, "2015-01-01", "2019-01-31"),
            "moving months, last session": (last, "2019-02-01", "2019-10-31"), "   third Friday": (sp, "2019-02-01", "2019-10-31"),
            "ICE years, last session of the month": (last, "2019-11-01", "2021-12-31"), "   the session before": (prev, "2019-11-01", "2021-12-31"), "   ten sessions before": (mid, "2019-11-01", "2021-12-31"), "   third Friday Jan Apr Jul Oct ": (sp, "2019-11-01", "2021-12-31")}
    med, hi = {}, {}
    for k, (ds, a, b) in sets.items():
        q = d.date.isin([x for x in ds if pd.Timestamp(a) <= x <= pd.Timestamp(b)])
        med[k] = d[q].groupby(bins[q], observed=True).x.median()
        hi[k] = 100 * d[q].groupby(bins[q], observed=True).x.apply(lambda v: (v > 5).mean())
    print("\nB. shares traded that day over the middle of sessions 5 to 10 before and after; middle paper, by age in sessions\n" + pd.DataFrame(med).T.round(1).to_string())
    print("\n% of papers that trade more than five times as much\n" + pd.DataFrame(hi).T.round().to_string())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
