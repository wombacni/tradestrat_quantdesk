# ruff: noqa  (exploratory search code)
"""Join the reduced minute table with membership, costs' inputs and total returns of the checked panel -> base.parquet. No return is summarised here."""
import json, os
from pathlib import Path
import numpy as np, pandas as pd
import pyarrow.parquet as pq
from quantdesk import us_panel

SCR = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/pressure")
IS = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/intraday_stocks")     # key (members of the day) and cost inputs, made by that area's code
STORE = Path(os.environ["QUANTDESK_STORE"])
CUT = pd.Timestamp("2021-12-31")

d = pd.concat([pd.read_parquet(p) for p in sorted((SCR / "parts").glob("*.parquet"))], ignore_index=True)
assert d.date.max() <= CUT
key = pd.read_parquet(IS / "key.parquet")
buf = []
for p, k in key.groupby("part"):
    x = pd.read_parquet(IS / "parts" / p, columns=["date", "t", "rawprev", "prevc", "atr", "dv20", "R_0935"]).iloc[k.row.to_numpy()].reset_index(drop=True)
    x["grp"], x["ok"], x["earn"] = k.grp.to_numpy(), k.ok.to_numpy(), k.earn.to_numpy()
    buf.append(x)
k = pd.concat(buf, ignore_index=True)
k["t"] = k.t.astype(str); d["t"] = d.t.astype(str)
d = d.merge(k, on=["date", "t"], how="left")
d["ok"] = d.ok.fillna(False).astype(bool); d["earn"] = d.earn.fillna(False).astype(bool); d["grp"] = d.grp.fillna(0).astype("int8")

# total returns, cut at 2021-12-31 by the loader's columns and rows
f = STORE / "ext/us_panel"
names = pq.read_schema(f / "close.parquet").names
lab = sorted(set(d.t) & set(names))
print("series", d.t.nunique(), "in the panel under the same label", len(lab))
tab = lambda n: pq.read_table(f / f"{n}.parquet", columns=lab + ["date"], filters=[("date", "<=", CUT)]).to_pandas()
C, P, SU, O = tab("close"), tab("price"), tab("suspect"), tab("open")
assert C.index.max() <= CUT
ret = C / C.shift() - 1
raw = P / P.shift() - 1
ri, ci = C.index.get_indexer(d.date), C.columns.get_indexer(d.t)
act = ((1 + ret) / (1 + raw) - 1).abs()
for n, w in (("tr", C), ("ret", ret), ("act", act), ("price", P), ("susp", SU)):
    v = w.to_numpy(float)[ri, ci]
    d[n] = np.where((ri >= 0) & (ci >= 0), v, np.nan)
# same company under the label? the last minute price must be near the panel's close
gap = (d["last"] / d.price - 1).abs()
bad = gap.groupby(d.t).median()
print("labels with a different price", (bad > .01).sum(), list(bad[bad > .01].index[:20]))
d = d[~d.t.isin(bad[bad > .01].index)]
d = d.sort_values(["t", "date"]).reset_index(drop=True)
f = d.select_dtypes("float64").columns
d[f] = d[f].astype("float32"); d["tr"] = d.tr.astype("float64")
d.to_parquet(SCR / "base.parquet")
m = d[(d.grp > 0)]
print("rows", len(d), "member rows", len(m), "with panel", m.tr.notna().mean().round(4))
print(m.groupby([m.date.dt.year, "grp"]).size().unstack())
