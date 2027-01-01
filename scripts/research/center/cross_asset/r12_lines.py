# ruff: noqa: E501
"""Round cross_asset-r12, step 1: every 25-dollar paper (preferred shares, small bonds, preferred shares of closed-end
funds) with a first price before 2022, its days to 31 December 2021 and its payments. Written to a scratch folder;
prints counts only: no name, no price, no return.

Kinds: `pfd` preferred shares, `etd` small bonds, `cefpfd` preferred shares of closed-end funds.

    QUANTDESK_STORE=... python r12_lines.py <scratch folder>
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

LAST = pd.Timestamp("2021-12-31")
CLEAN = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean"


def papers() -> pd.DataFrame:
    t = pd.read_parquet(CLEAN / "tickers.parquet")
    t = t[t.table.isin(["stocks", "funds"])].copy()
    c = t.category.fillna("")
    t["kind"] = np.select([(t.table == "stocks") & c.str.contains("Preferred"), c == "CEF Preferred", c == "ETD"], ["pfd", "cefpfd", "etd"], "")
    t = t[t.kind != ""]
    t["first"] = pd.to_datetime(t.firstpricedate)
    # the true end is only kept when it lies before 2022; a later end is written as "alive at the end of 2021"
    t["end"] = pd.to_datetime(t.lastpricedate).where(lambda x: x <= LAST)
    t["cik"] = t.secfilings.astype(str).str.extract(r"CIK=0*(\d+)")[0]
    t["cik"] = t.cik.fillna(t.permaticker.astype(str))
    t["adr"] = t.category.eq("ADR Preferred Stock")
    keep = ["permaticker", "ticker", "name", "kind", "adr", "exchange", "cusips", "sector", "industry", "sicindustry", "table", "cik", "relatedtickers", "first", "end"]
    return t.loc[t["first"] <= LAST, keep].reset_index(drop=True)


def main(out: Path) -> None:
    t = papers()
    parts = []
    for table in ("stocks", "funds"):
        names = pa.array(sorted(t.ticker[t.table == table]))
        f = pq.ParquetFile(CLEAN / f"{table}.parquet")
        for g in range(f.num_row_groups):
            x = f.read_row_group(g, columns=["ticker", "date", "open", "high", "low", "close", "volume", "closeadj", "closeunadj"])
            x = x.filter(pc.and_(pc.less_equal(x["date"], pa.scalar(LAST.date(), pa.date32())), pc.is_in(x["ticker"], value_set=names)))
            if x.num_rows:
                parts.append(x)
    d = pa.concat_tables(parts).to_pandas()
    d["date"] = pd.to_datetime(d.date)
    d = d.drop_duplicates(["ticker", "date"]).sort_values(["ticker", "date"])
    a = pd.read_parquet(CLEAN / "actions.parquet")
    a["date"] = pd.to_datetime(a.date)
    a = a[a.ticker.isin(t.ticker) & (a.date <= LAST)]
    a = a[a.action != "relation"]
    # face value by the price of the first ten sessions, as traded: a kind, not a return
    w = d[d.groupby("ticker").cumcount() < 10].groupby("ticker").closeunadj.median()
    t["par25"] = t.ticker.map(w).between(20, 30)
    t["new"] = t["first"] >= "2015-01-01"
    t.to_parquet(out / "papers.parquet")
    d.to_parquet(out / "days.parquet")
    a[["date", "action", "ticker", "value", "contraticker"]].to_parquet(out / "actions.parquet")
    print("papers", len(t), "| days", len(d), "| last day read", d.date.max().date())
    print("\nfirst price in the year, all / about 25 dollars in the first ten sessions")
    n = t[t.new]
    x = pd.concat({"all": n.groupby([n["first"].dt.year, "kind"]).size().unstack(), "25 dollars": n[n.par25].groupby([n["first"].dt.year, "kind"]).size().unstack()}, axis=1).fillna(0).astype(int)
    print(x.to_string())
    print("sum", x.sum().to_dict())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
