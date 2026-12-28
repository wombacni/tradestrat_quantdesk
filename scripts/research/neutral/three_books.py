# ruff: noqa: E501, F403, F405
"""Coin trend, index reversal at 15:40 and the premia book without its coin part, at equal risk. Weights are one third each, fixed before
the run; sizes from the own past only. The three were picked BECAUSE they held after they were built: read the figures with that in mind."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from evidence_tools import ols

W, spot = Path(sys.argv[1]), sys.argv[2]
sr = lambda x: x.mean() / x.std() * 252**.5  # noqa: E731
L = W.parent / "multi_premium/locked"


def desk(name, col="excess"):
    d = pd.read_parquet(L / name)
    d["date"] = pd.to_datetime(d["date"])
    return d.groupby("date")[col].mean()


prem, spy = desk("daily_without_crypto_trend.parquet"), desk("daily_spy.parquet")
r = pd.read_csv("history/snapshots/local-2026-12-22/meanrev_etf_opt_1540/returns.csv", index_col=0, parse_dates=True)
B = pd.read_parquet(W / "books.parquet")
coin = pd.concat([pd.read_parquet(spot)["trend"].loc[:"2020-12-31"], B["trend"].loc["2021-01-01":"2026-12-21"]]).fillna(0)
days = prem.index.intersection(r.index)
D = pd.DataFrame({"coin trend": (1 + coin).cumprod().shift(1).reindex(days, method="ffill").pct_change(),   # a decision day's gain is known a day later
                  "reversal 15:40": (r.ret - r.rf).reindex(days), "reversal 2x": (r.ret_2x - r.rf).reindex(days), "premia book": prem.reindex(days),
                  "SPY": spy.reindex(days)}).dropna()
print("days", D.index[0].date(), D.index[-1].date(), "\n", D.drop(columns="reversal 2x").corr().round(2).to_string())
parts = ["coin trend", "reversal 15:40", "premia book"]
size = (.10 / (D[parts].rolling(120, min_periods=60).std() * 252**.5)).shift(2).clip(upper=3)
X = (D[parts] * size).dropna()
T = X.mean(axis=1)
k = (.10 / (T.rolling(250, min_periods=60).std() * 252**.5)).shift(2).clip(upper=2.5)
P = {"three books": T * k, **{p: X[p] for p in parts}, "without coins": X[parts[1:]].mean(axis=1) * 1.35, "SPY": D["SPY"].reindex(X.index)}
rng = np.random.default_rng(5)
for a, z in (("2019-07-01", "2026-12-31"), ("2022-01-01", "2026-12-31"), ("2025-01-01", "2026-12-31")):
    print(a, z)
    for nm, x in P.items():
        x = x.loc[a:z].dropna()
        e = (1 + x).cumprod()
        m = []
        for _ in range(1000):
            s = rng.integers(0, len(x), len(x) // 20 + 1)
            i = (s[:, None] + np.arange(20)).ravel()[: len(x)] % len(x)
            m.append(sr(x.to_numpy()[i]))
        b, t = ols(x, [D["SPY"]])
        print(f"  {nm:15s} above bills {x.mean() * 252:6.1%} vol {x.std() * 252**.5:5.1%} Sharpe {sr(x):5.2f} [{np.quantile(m, .025):.2f}, {np.quantile(m, .975):.2f}] dd {(e / e.cummax() - 1).min():6.1%} "
              f"alpha SPY {b[0] * 252:5.1%} t {t[0]:.2f} beta {b[1]:.2f}")
print((pd.DataFrame(P).groupby(X.index.year).sum() * 100).round(1).to_string())
w = D["SPY"].reindex(X.index)
bad = w.resample("ME").sum().nsmallest(12).index
print("mean month in SPY's 12 worst months", {n: round(float(x.resample("ME").sum().loc[bad].mean() * 100), 1) for n, x in P.items()})
