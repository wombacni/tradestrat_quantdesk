# ruff: noqa: E501
"""models-r06: how many published signals count in each year by the rule of gate 1. COUNTS ONLY; the return column is asked only for `is there a number`."""
import os
from pathlib import Path

import pandas as pd

C = Path(os.environ["QUANTDESK_STORE"]) / "ext/osap/clean"
doc = pd.read_parquet(C / "signaldoc.parquet")
doc = doc[doc["Cat.Signal"] == "Predictor"].set_index("Acronym")
p = pd.read_parquet(C / "ports_liqscreen_me_gt_nyse20pct.parquet", columns=["signalname", "port", "date", "ret", "Nlong", "Nshort"], filters=[("date", "<=", pd.Timestamp("2021-12-31"))])
p["there"] = p.pop("ret").notna()
p["m"] = p.date.dt.to_period("M")
ls = p[p.port == "LS"]
names = p[p.port != "LS"].groupby(["signalname", "m"]).Nlong.sum()
ok = ls.assign(ok=ls.there).pivot(index="m", columns="signalname", values="ok").astype("boolean").fillna(False).astype(bool)
old = ok.rolling(60, min_periods=1).sum().shift(1) >= 36
few = ls.pivot(index="m", columns="signalname", values="Nlong").ge(20) & ls.pivot(index="m", columns="signalname", values="Nshort").ge(20)
pub = pd.DataFrame({s: ok.index.year > doc.Year[s] for s in ok}, index=ok.index)
use = ok & old & few & pub
print("signals", ok.shape[1], "| lost to the 20-name floor, 2005-2021, signal-months:", int((ok & old & pub & ~few).loc["2005":].sum().sum()), "of", int((ok & old & pub).loc["2005":].sum().sum()))
kind = doc["Cat.Data"]
mon = doc["Portfolio Period"] == 1
rows = []
for y in range(2005, 2022):
    u = use.loc[f"{y}-06"].iloc[0] if isinstance(use.loc[f"{y}-06"], pd.DataFrame) else use.loc[f"{y}-06"]
    s = u.index[u]
    n = ls[(ls.m == f"{y}-06") & ls.signalname.isin(s)]
    big = names.xs(pd.Period(f"{y}-06"), level="m").reindex(s)
    rows.append({"year": y, "count": len(s), "home-made": int(kind[s].isin(["Accounting", "Price", "Trading"]).sum()), "monthly": int(mon[s].sum()), **kind[s].value_counts().to_dict(), "names in both legs": int((n.Nlong + n.Nshort).mean()), "list": int(big.quantile(.9))})
print(pd.DataFrame(rows).fillna(0).astype(int).to_string(index=False))
d = pd.read_parquet(C / "daily_predictorvw.parquet", columns=["signalname", "port", "date"], filters=[("port", "==", "LS"), ("date", ">=", pd.Timestamp("2005-01-01")), ("date", "<=", pd.Timestamp("2021-12-31"))])
print("signals with a daily long-short series 2005-2021:", d.signalname.nunique(), "; monthly ones without:", sorted(set(doc.index[mon]) - set(d.signalname)))
