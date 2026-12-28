# ruff: noqa: E501
"""models-r01, scouting: what could a comparison of volatility settings show? Spread of loss gaps only.

Loss = QLIKE of next month's realised variance. The gap of each setting to the mean of all settings is demeaned;
only its standard error (clustered by month) is printed. Which setting is better is neither printed nor kept.
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd
import r01_power as p

HL = [10, 21, 42, 63, 126, 252]
S = Path(os.environ["QUANTDESK_STORE"]) / "ext"


def gaps(r):
    r = r.where(r.abs() < .5)
    n = r.resample("ME").count()
    rv = (r ** 2).resample("ME").mean().where(n >= 15)
    loss = []
    for h in HL:
        f = (r ** 2).ewm(halflife=h, min_periods=252).mean().shift(1).resample("ME").last().shift(1)
        x = rv / f
        loss.append((x - np.log(x) - 1).where((x > 0) & (f > 0)))
    m = sum(loss) / len(HL)
    return [g - m for g in loss]


ind = pd.read_parquet(S / "french/clean/49_industry_portfolios_daily__vw_returns_daily.parquet").reset_index()
ind = ind.pivot(index="date", columns="series", values="value").loc[:p.END]
full = pd.read_parquet(S / "futures_proxies/clean/carver_multiple.parquet")
fut = {}
for m, d in full.groupby("market"):
    r = p.lx.roll_safe_returns(d.sort_index()).loc[:p.END].dropna()
    if len(r) > 2500 and r.index[0] < pd.Timestamp("2000-01-01"):
        fut[m] = r
for name, R in {"49 US industries": ind, "80 futures": pd.DataFrame(fut)}.items():
    se = []
    for g in gaps(R):
        monthly = g.mean(axis=1).dropna()
        x = (monthly - monthly.mean()).to_numpy()
        lags = 12
        v = x @ x + 2 * sum((1 - k / (lags + 1)) * (x[k:] @ x[:-k]) for k in range(1, lags + 1))
        se.append(np.sqrt(v) / len(x))
    se = float(np.mean(se))
    # a volatility forecast wrong by the share e costs about 2 e^2 of this loss
    print(f"{name}: {R.shape[1]} series, {len(monthly)} months, standard error of a loss gap {se:.4f}, "
          f"smallest seen at 80% {2.8 * se:.4f}, equal to a steady volatility error of {np.sqrt(2.8 * se / 2):.1%}")
