# ruff: noqa: E501
"""Round cross_asset-r04, ground 3: blank-cheque companies under their trust. Counts, price levels before a
merger to 2021, endings. No return. From 2022 on only first and last days from the ticker table. Statistics only.

    python r04_spacs.py <scratch folder>
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

CLEAN = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean"


def main(out: Path) -> None:
    a = pd.read_parquet(CLEAN / "actions.parquet")
    a["date"] = pd.to_datetime(a.date)
    m = a[a.action == "spacmerger"]
    print("mergers on file by year:", m.groupby(m.date.dt.year).ticker.nunique().to_dict())
    print("unit separations on file by year:", a[a.action == "spacunitseparation"].groupby(a.date.dt.year).ticker.nunique().to_dict())
    merged = m.groupby("ticker").date.min()
    sep = a[a.action == "spacunitseparation"].groupby("ticker").date.min()
    t = pd.read_parquet(out / "r04_lines.parquet")
    t = t[(t.kind == "spac") & ~t.unitlike & (t.blank | t.ticker.isin(merged.index) | t.ticker.isin(sep.index))]
    t = t[t["first"] >= "2003-01-01"].copy()
    t["merged_on"] = t.ticker.map(merged)
    d = pd.read_parquet(out / "r04_stocks.parquet")
    d = d[d.ticker.isin(t.ticker)].copy()
    d["date"] = pd.to_datetime(d.date)
    d["merged_on"] = d.ticker.map(merged)
    d = d[d.merged_on.isna() | (d.date < d.merged_on)]
    # a share near 5 to 12 dollars in its first 60 sessions is a blank cheque; others are old shells
    first = d.sort_values("date").groupby("ticker").head(60).groupby("ticker").closeunadj.agg(["min", "max"])
    good = first[(first["min"] > 4.5) & (first["max"] < 16)].index
    d = d[d.ticker.isin(good)]
    d["usd"] = d.close * d.volume
    d["y"] = d.date.dt.year
    print("lines taken for blank cheques before a merger:", d.ticker.nunique())
    g = d.groupby(["y", "ticker"]).agg(n=("date", "size"), usd=("usd", "median"), traded=("volume", lambda v: (v > 0).mean()), p=("closeunadj", "median")).reset_index()
    g = g[g.n >= 20]
    print(g.groupby("y").agg(lines=("ticker", "size"), usd=("usd", "median"), over200k=("usd", lambda v: int((v > 2e5).sum())), traded=("traded", "median"), price=("p", "median")).round(3).to_string())
    d["month"] = d.date.dt.to_period("M")
    z = d[(d.y >= 2010) & (d.closeunadj < 15)]
    print("\nfrom 2010: price before a merger, deciles, and share of line-days under 10.00, 9.80, 9.60, 9.30")
    print(z.groupby("y").closeunadj.agg(p10=lambda v: v.quantile(.1), p50="median", p90=lambda v: v.quantile(.9), u1000=lambda v: (v < 10).mean(), u980=lambda v: (v < 9.8).mean(), u960=lambda v: (v < 9.6).mean(), u930=lambda v: (v < 9.3).mean()).round(3).to_string())
    e = d[d.ticker.map(d.groupby("ticker").date.max()).eq(d.date) & d.merged_on.isna()]
    dead = t.set_index("ticker").isdelisted.eq("Y")
    e = e[e.ticker.map(dead) & (e.date < "2021-12-25")]
    print("\nlast price of those that ended without a merger, to 2021, by year of the end (n, middle, lowest)")
    print(e.groupby("y").closeunadj.agg(["size", "median", "min"]).round(2).to_string())
    alive = t[t.ticker.str.match(r"^[A-Z0-9.]+$")]
    allt = pd.read_parquet(CLEAN / "tickers.parquet")
    b = allt[(allt.table == "stocks") & allt.siccode.astype(str).str.startswith("6770") & ~allt.ticker.str.match(r"^[A-Z]{4}U\d?$")]
    f, last = pd.to_datetime(b.firstpricedate).dt.year, pd.to_datetime(b.lastpricedate).dt.year
    print("\ncode 6770 today, first days by year:", f.value_counts().sort_index().to_dict())
    print("last days by year (2026 = mostly alive):", last.value_counts().sort_index().to_dict(), len(alive))
    s = np.sort(d.groupby("ticker").size() / 252)
    print("years as a blank cheque to 2021, quartiles:", np.quantile(s, [.25, .5, .75]).round(2).tolist())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
