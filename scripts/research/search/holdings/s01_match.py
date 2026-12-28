# ruff: noqa: E501
"""Step 1, second half: how many of the panel's stocks the 13F and N-PORT files match, by year. Counts only, no return."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from hlib import STORE, book, columns, eligible, link, lists, quarter_of, signal_rows, stocks


def main() -> None:
    s, z = stocks(), link()
    print("codes linked", z["how"].value_counts().to_dict(), "panel labels", len(s["names"]), "with a code", z["col"].nunique())
    rows = []
    for t in signal_rows():
        day = s["days"][t]
        b = book(quarter_of(day), day)
        n = np.zeros(len(s["names"]))
        c = b["sec"].map(columns(b, t))
        x = b[c.notna()].assign(col=c.dropna().astype(int)).groupby("col")["mgr"].nunique()
        n[x.index] = x
        e, m = eligible(t), s["member"][t]
        g = b.groupby("mgr")
        rows.append(dict(day=day.date(), quarter=quarter_of(day).date(), managers=b["mgr"].nunique(), positions=len(b), flagged=b["flag"].mean(),
                         value_tn=b.loc[~b["flag"], "value"].sum() / 1e12, linked_value=b.loc[~b["flag"] & c.notna(), "value"].sum() / b.loc[~b["flag"], "value"].sum(),
                         members=m.sum(), member_hit=(n[m] > 0).mean(), member10=(n[m] >= 10).mean(), elig=e.sum(), elig_hit=(n[e] >= 10).mean(),
                         elig_big=(e & s["big"][t]).sum(), holders_med=np.median(n[e]), pos_med=g.size().median(),
                         conc=((g.size() >= 5) & (g.size() <= 50)).sum()))
    d = pd.DataFrame(rows)
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(d.round(3).to_string())
    miss = m & (n == 0)
    print("members without a holder, last date", miss.sum(), s["names"][miss][:30])
    li = lists()
    li = li[pd.to_datetime(li["date"]) >= "2019-09-30"]
    ciks = pd.to_numeric(li["cik"], errors="coerce").dropna().unique()
    for q in ("2019q4", "2020q2", "2020q4", "2021q2", "2021q4"):
        f = STORE / f"ext/sec_nport_holdings/raw/data/pit/knowledge_quarter={q}/part-00000.parquet"
        x = pq.read_table(f, columns=["entity_id", "series_id", "event_date", "asset_category"]).to_pandas()
        print(q, "rows", len(x), "series", x["series_id"].nunique(), "issuers", x["entity_id"].nunique(),
              "share of panel companies held", round(np.isin(ciks, pd.to_numeric(x["entity_id"], errors="coerce").unique()).mean(), 3),
              x["asset_category"].value_counts(normalize=True).head(3).round(2).to_dict())


if __name__ == "__main__":
    main()
