# ruff: noqa: E501
"""crypto-r05, lead: is a coin the crowd holds long simply a young or a small one? COUNT, no price, no return.

    python r05_age.py      needs $R05/check/{hl,bn}.parquet, the checker's tables (r05_check.py)
Age = days since the contract's first day with dollars traded at Binance (panel `quote`, from 2020)."""
import os
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(os.environ["R05"]) / "check"
S = Path(os.environ["QUANTDESK_STORE"])
hl, bn = pd.read_parquet(R / "hl.parquet").reset_index(), pd.read_parquet(R / "bn.parquet")
if "day" not in hl:
    hl = hl.rename(columns={hl.columns[0]: "day"})
hl["day"], bn["day"] = pd.to_datetime(hl.day), pd.to_datetime(bn.day)
hl["coin"], bn["coin"] = hl.coin.astype(str), bn.coin.astype(str)
hl = hl.sort_values(["coin", "day"])
for k in ("crowd", "heads"):
    w = hl.pivot(index="day", columns="coin", values=k).rolling(3, min_periods=3).mean()
    hl = hl.merge(w.stack().rename(k + "3").reset_index(), on=["day", "coin"], how="left")
q = pd.read_parquet(S / "nl_results/coin_neutral/panel/h00/quote.parquet")
first = (q > 0).idxmax()
x = hl.merge(bn, on=["day", "coin"])
x["age"] = (x.day - x.sym.map(first)).dt.days
x = x[(x.med30 >= 10e6) & (x.nbars >= 60) & x.traded.astype(bool) & (x.eff >= 100) & x.crowd3.notna() & x.age.notna()]
print("days", x.day.nunique(), "coins a day, middle", x.groupby("day").size().median())
rows = {}
for k in ("crowd3", "heads3"):
    for what, v in (("age of the contract", "age"), ("dollars traded", "med30"), ("effective votes", "eff")):
        r = x.groupby("day")[[k, v]].apply(lambda g: g[k].corr(g[v], method="spearman"))  # noqa: B023
        rows[k, what] = {"middle": r.median(), "10th": r.quantile(.1), "90th": r.quantile(.9), **{str(a): b for a, b in r.groupby(r.index.to_period("Q")).median().items()}}
    p = x.groupby("day")[k].rank(pct=True)
    young = x.age < 365
    rows[k, "contracts under a year old, %: highest fifth, lowest, all"] = {"middle": 100 * young[p > .8].mean(), "10th": 100 * young[p <= .2].mean(), "90th": 100 * young.mean()}
print(pd.DataFrame(rows).T.round(2).to_string())
r = np.array([len(x[x.age < 365].coin.unique()), len(x.coin.unique())])
print("coins ever in the set under a year old, all:", r)
