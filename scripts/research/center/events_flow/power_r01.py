# ruff: noqa  (exploratory research code)
"""Power and counts for the cards of events_flow-r01. No figure of a rule's performance.

What the event stocks did AFTER the open is never read with its sign: their scatter comes from the day's high-low range (unsigned) against
that of ordinary stock-days. The size of the error is taken from STAND-INS: other stocks of the same list on the same day without a gap,
as many as there were events, scaled by that range ratio. Only standard errors and counts are printed, no means. Prices to 2021-12-31."""
import contextlib
import io
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
os.chdir(Path(__file__).resolve().parents[4])
with contextlib.redirect_stdout(io.StringIO()):
    import data_counts as c  # tables of task 3 are rewritten with the same content

el = c.el.copy()
assert el.date.max() <= pd.Timestamp("2021-12-31")
ex = pd.read_csv(c.OUT / "exchange.csv")
print("exchange columns", list(ex.columns))
el = el[~el.early_close & ~el.split_day]
el["g"] = el.gap / el.atr_rel
el["rng2"] = (np.log(el.d_high / el.d_low) / el.atr_rel) ** 2
el["r"] = (el.d_close / el.d_open - 1)
el.loc[el.g.abs() >= .5, "r"] = np.nan  # event stocks: the signed move is thrown away here
el["ra"] = el.r / el.atr_rel  # yardstick: like stocks of the day in units of their own range (first run compared in percent: beta errors swamped it)
el["res"] = el.ra - el.groupby(["date", "grp"]).ra.transform("mean")
exch = ex.set_index(ex.columns[0])[ex.columns[1]]
el["x"] = el.label.map(exch).fillna("unknown")
rng = np.random.default_rng(1)
years = el.date.nunique() / 252
ord_ = el[el.res.notna()]
base = ord_.rng2.median()
pool = {k: v for k, v in ord_.groupby(["date", "grp"])[["res", "atr_rel"]].apply(lambda v: v.res.to_numpy()).items()}
rows = []
for side, s in (("gap down, bought", -1), ("gap up, sold short", 1)):
    for k in (.5, 1, 1.5, 2):
        for name, f in (("all news", el.g.notna()), ("no results", el.news != "results"), ("no filing", el.news == "no filing"),
                        ("no filing, mid+small", (el.news == "no filing") & (el.grp > 1)), ("no results, Nasdaq", (el.news != "results") & el.x.str.contains("NASDAQ", case=False))):
            q = el[f & (s * el.g >= k)]
            ratio = np.sqrt(q.rng2.median() / base)
            se_e, se_d, vol = [], [], []
            for _ in range(20):
                z = np.array([rng.choice(pool[(d, g)]) if (d, g) in pool and len(pool[(d, g)]) else np.nan for d, g in zip(q.date, q.grp)])
                y = pd.Series(z * ratio * q.atr_rel.to_numpy() * 1e4, index=q.date.to_numpy()).dropna()
                g_ = y.groupby(level=0)
                n, su = g_.size(), g_.sum()
                m = y.mean()
                se_e.append(np.sqrt(((su - n * m) ** 2).sum()) / n.sum())
                w = np.minimum(n, 10) / 10 * g_.mean()   # ten slots of a tenth, no more than the account
                vol.append(w.reindex(el.date.unique(), fill_value=0).std() * np.sqrt(252) / 100)
                se_d.append(g_.mean().std() / np.sqrt(len(n)))
            n = q.groupby("date").size()
            rows.append({"side": side, "k": k, "news": name, "cases/yr": round(len(q) / years), "days/yr": round(len(n) / years), "slots used (of 10)": round(np.minimum(n, 10).sum() / el.date.nunique(), 1),
                         "ATR %": round(q.atr_rel.median() * 100, 1), "range ratio": round(ratio, 2), "se by case bp": round(np.mean(se_e), 1), "visible 2.8 se": round(2.8 * np.mean(se_e), 1),
                         "by day se": round(np.mean(se_d), 1), "by day visible": round(2.8 * np.mean(se_d), 1), "10-slot book vol % (vs list)": round(np.mean(vol), 1)})
t = pd.DataFrame(rows)
print("years", round(years, 2))
print(t.to_string(index=False))
t.to_csv(c.OUT / "power_a.csv", index=False)
