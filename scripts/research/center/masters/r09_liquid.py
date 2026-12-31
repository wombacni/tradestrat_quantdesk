# ruff: noqa
"""masters-r09: which US companies traded 5 million dollars a day or more, by year (middle day of the year), and how far
their shares swing against like shares over 1, 5 and 20 sessions (size of the scatter only, never a mean or a sign; to 2021)."""
import os, sys
from pathlib import Path
import numpy as np, pandas as pd, pyarrow.dataset as ds, pyarrow as pa
S = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean"
t = pd.read_parquet(S / "tickers.parquet"); t = t[t.table.isin(["prices", "SEP", "sep", "stocks"])] if t.table.nunique() > 1 and len(t[t.table.isin(["prices", "SEP", "sep", "stocks"])]) else t.drop_duplicates("ticker")
out = []
for y in range(2016, 2027):
    d = ds.dataset(S / "stocks.parquet").to_table(columns=["ticker", "date", "volume", "close"] + (["closeadj"] if y <= 2021 else []),
        filter=(ds.field("date") >= pd.Timestamp(y, 1, 1)) & (ds.field("date") <= pd.Timestamp(y, 12, 31))).to_pandas()
    d["usd"] = d.close * d.volume
    m = d.groupby("ticker").usd.median(); ok = m[m >= 5e6]
    out.append(pd.DataFrame({"y": y, "ticker": ok.index, "usd": ok.values}))
    line = f"{y}: {len(ok)} lines from 5 million dollars a day"
    if y <= 2021:
        w = d[d.ticker.isin(ok.index)].pivot_table(index="date", columns="ticker", values="closeadj", aggfunc="last").sort_index()
        for h in (1, 5, 20):
            r = w.pct_change(h, fill_method=None).iloc[h::h]; r = r.sub(r.median(axis=1), axis=0).clip(-.5, .5)
            line += f" | swing {h} sessions, bp: {1e4 * np.nanstd(r.values):.0f}"
    print(line, flush=True)
o = pd.concat(out).merge(t[["ticker", "name", "category", "industry", "relatedtickers"]].drop_duplicates("ticker"), on="ticker", how="left")
o.to_parquet(sys.argv[1]); print(o.name.isna().sum(), "without a name")
