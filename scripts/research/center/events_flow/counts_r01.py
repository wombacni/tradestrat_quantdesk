# ruff: noqa  (exploratory research code)
"""Counts for the cards of events_flow-r01 (no return after an event). Results mornings with the open 10% or more under the last close; the gap cases by exchange."""
import contextlib, io, os, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent)); os.chdir(Path(__file__).resolve().parents[4])
with contextlib.redirect_stdout(io.StringIO()):
    import data_counts as c
el = c.el[~c.el.early_close & ~c.el.split_day].copy()
assert el.date.max() <= pd.Timestamp("2021-12-31")
ex = pd.read_csv(c.OUT / "exchange.csv", index_col=0).iloc[:, 0]
el["x"] = el.label.map(ex).fillna("unknown")
el["g"] = el.gap / el.atr_rel
yrs = el.date.nunique() / 252
q = el[(el.news == "results") & (el.gap <= -.10)]
print("results, open 10% or more down: a year", round(len(q) / yrs), "by group", (q.groupby("grp").size() / yrs).round().to_dict(), "by year", q.groupby(q.date.dt.year).size().to_dict())
n = q.groupby("date").size()
print("days a year", round(len(n) / yrs), "most on a day", n.max(), "share on 10 busiest", round(n.sort_values().iloc[-10:].sum() / len(q), 2), "slots of 5 used", round(np.minimum(n, 5).sum() / el.date.nunique(), 2))
print("unsigned day range high to low, median %", round(np.log(q.d_high / q.d_low).median() * 100, 1))
for s, nm in ((-1, "down"), (1, "up")):
    a = el[(s * el.g >= 1) & (el.news != "results")]
    print("gap", nm, "1 ATR no results, by exchange a year", (a.groupby("x").size() / yrs).round().to_dict(), "by year", a.groupby(a.date.dt.year).size().to_dict(), "median gap %", round(a.gap.abs().median() * 100, 1))
    b = a[a.big_vwap.notna()]
