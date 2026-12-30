# ruff: noqa: E501
"""Round cross_asset-r04, step 1: which lines are one thing with two prices, and their days to 2021.

Writes the days of the chosen lines (nothing after 31 Dec 2021) to a scratch file and prints statistics
only: no name, no price, no history. Grounds: `cls` second share classes, `pfd` preferred shares,
`etd` small bonds, `spac` blank-cheque companies.

    QUANTDESK_STORE=... python r04_lines.py <scratch folder>
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

LAST = pd.Timestamp("2021-12-31")
CLEAN = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean"


def lines() -> pd.DataFrame:
    t = pd.read_parquet(CLEAN / "tickers.parquet")
    t = t[t.table.isin(["stocks", "funds"])].copy()
    t["cik"] = t.secfilings.astype(str).str.extract(r"CIK=0*(\d+)")[0]
    t["first"], t["last"] = pd.to_datetime(t.firstpricedate), pd.to_datetime(t.lastpricedate)
    a = pd.read_parquet(CLEAN / "actions.parquet")
    a["date"] = pd.to_datetime(a.date)
    units = set(a.contraticker[a.action == "spacunitseparation"].dropna())
    sep = a[a.action == "spacunitseparation"]
    print("spacunitseparation rows: ticker equals contraticker", int((sep.ticker == sep.contraticker).sum()), "of", len(sep))
    t["kind"] = ""
    common = t.category.fillna("").str.contains("Common")
    t.loc[t.category.fillna("").str.contains("Preferred") & (t.table == "stocks"), "kind"] = "pfd"
    t.loc[t.category == "CEF Preferred", "kind"] = "cefpfd"
    t.loc[t.category == "ETD", "kind"] = "etd"
    t.loc[common, "kind"] = "common"
    t["blank"] = t.siccode.astype(str).str.startswith("6770")
    t["unitlike"] = t.ticker.isin(units) | (t.ticker.str.match(r"^[A-Z]{4}U\d?$") & common)
    return t, a


def main(out: Path) -> None:
    t, a = lines()
    c = t[t.kind == "common"]
    spac_cik = set(c.cik[c.unitlike | c.blank]) - {None}
    n = c[~c.cik.isin(spac_cik) & c.cik.notna()].groupby("cik").ticker.transform("size")
    c2 = c.loc[n[n >= 2].index]
    print("companies with two or more common lines, no blank-cheque trace:", c2.cik.nunique(), "lines", len(c2))
    print("companies with a blank-cheque trace:", len(spac_cik), "lines", int(c.cik.isin(spac_cik).sum()))
    t.loc[c2.index, "kind"] = "cls"
    t.loc[(t.kind == "common") & t.cik.isin(spac_cik), "kind"] = "spac"
    keep = t[t.kind.isin(["cls", "pfd", "cefpfd", "etd", "spac"]) & (t["first"] <= LAST)]
    print(keep.kind.value_counts().to_string())
    keep.drop(columns=["secfilings", "companysite"]).to_parquet(out / "r04_lines.parquet")
    for table in ("stocks", "funds"):
        names = pa.array(sorted(keep.ticker[keep.table == table]))
        f = pq.ParquetFile(CLEAN / f"{table}.parquet")
        parts = []
        for g in range(f.num_row_groups):
            x = f.read_row_group(g, columns=["ticker", "date", "high", "low", "close", "volume", "closeadj", "closeunadj"])
            x = x.filter(pc.and_(pc.less_equal(x["date"], pa.scalar(LAST.date(), pa.date32())), pc.is_in(x["ticker"], value_set=names)))
            if x.num_rows:
                parts.append(x)
        d = pa.concat_tables(parts)
        pq.write_table(d, out / f"r04_{table}.parquet")
        print(table, d.num_rows, "days")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
