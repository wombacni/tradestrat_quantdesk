# ruff: noqa: E501
"""The coin books beside the desk's published records: correlation and an equal-risk mix (described only)."""
import sys

import numpy as np
import pandas as pd

b = pd.read_parquet(sys.argv[1])
a, e = sys.argv[2], sys.argv[3]
D = {"coins": b["both"]}
for k in ("meanrev_etf_opt_1540", "portfolio_core", "mom_rot_ndx100"):
    r = pd.read_csv(f"history/snapshots/local-2026-12-22/{k}/returns.csv", index_col=0, parse_dates=True)
    D[k] = r["ret"] - r["rf"]
days = D["portfolio_core"].loc[a:e].index
cum = (1 + D["coins"].fillna(0)).cumprod().reindex(days, method="ffill")      # weekends go to the next session
D["coins"] = cum.pct_change()
X = pd.DataFrame(D).loc[a:e].dropna()
print(X.corr().round(2).to_string())
v = X / X.rolling(120, min_periods=60).std().shift(1) * .10 / 252**.5
v = v.dropna()
M = {**{k: v[k] for k in v}, "reversal and core": (v.meanrev_etf_opt_1540 + v.portfolio_core) / 2,
     "coins, reversal, core": (v.coins + v.meanrev_etf_opt_1540 + v.portfolio_core) / 3}
for k, x in M.items():
    x = x * .10 / (x.std() * 252**.5)
    q = (1 + x).cumprod()
    print(f"{k:24s} Sharpe {x.mean() / x.std() * 252**.5:5.2f} largest loss at 10% volatility {(q / q.cummax() - 1).min():6.1%}")
print(len(v), "sessions; standard error of a Sharpe about", round(1 / np.sqrt(len(v) / 252), 2))
