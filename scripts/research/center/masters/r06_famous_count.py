# ruff: noqa: E501
"""masters-r06: how many new positions the best-known managers disclosed (arXiv 2610.17231). Counts only, no price."""
import os
import sys
from pathlib import Path

import pandas as pd

m = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "ext/sec_13f/clean/managers.parquet")
print(m.shape, list(m.columns))
name = next(c for c in m.columns if "manager" in c.lower() and m[c].nunique() > 5)
print(m[name].value_counts().to_string())
if len(sys.argv) > 1:
    print(m.head(3).T)
kd = "knowledge_date" if "knowledge_date" in m else next(c for c in m.columns if "know" in c or "filed" in c or "filing" in c)
rp = next(c for c in m.columns if "period" in c or "report" in c or "quarter" in c)
idc = "cusip" if "cusip" in m else "ticker"
f = m[m[name].str.contains("berkshire|buffett|icahn|scion|burry|pershing|ackman|trian|peltz", case=False, na=False)]
new = []
for n, g in f.groupby(name):
    prev = None
    for _, x in g.sort_values(kd).groupby(rp):
        s = set(x[idc].dropna())
        if prev is not None:
            new.append(dict(who=n, day=x[kd].min(), new=len(s - prev), held=len(s)))
        prev = s
N = pd.DataFrame(new)
if len(N):
    N["year"] = pd.to_datetime(N.day).dt.year
    print(N.pivot_table(index="year", columns="who", values="new", aggfunc="sum").fillna(0).astype(int))
