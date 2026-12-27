# ruff: noqa: E501
"""SL7, added after the published figure held: can a fund buyer collect it? One form: the European small-company fund with the longest
history less the broad European fund, last close of December to last close of January, 10 bp a side on both legs."""

import pandas as pd
import pyarrow.dataset as ds
from sl import EXT, funds, log, tstat

have = set(ds.dataset(EXT / "etf_daily/clean/daily.parquet").to_table(columns=["ticker"]).column("ticker").unique().to_pylist())
print({t: t in have for t in ("DFE", "IEUS", "VGK", "IEV", "FEZ")})
small = next(t for t in ("DFE", "IEUS") if t in have)
p = funds([small, "VGK"]).dropna()
m = p.groupby(p.index.to_period("M")).last().pct_change().dropna()
x = (m[small] - m["VGK"]) * 1e4
y, jan = x.index.year, x.index.month == 1
e = (x[jan].groupby(y[jan]).mean() - x[~jan].groupby(y[~jan]).mean()).dropna()
log("DE08", f"SL7 check in funds: {small} less VGK, January", f"{x.index[0]} to {x.index[-1]}",
    f"January {x[jan].mean():.0f} bp, other months {x[~jan].mean():.0f}, extra {e.mean():.0f} (t {tstat(e):.1f}, n {len(e)}, up {(e > 0).mean():.0%}); two switches of both legs cost 40; by year {e.round(0).astype(int).to_dict()}")
print(pd.Series({k: round(x[x.index.month == k].mean()) for k in range(1, 13)}).to_dict())
