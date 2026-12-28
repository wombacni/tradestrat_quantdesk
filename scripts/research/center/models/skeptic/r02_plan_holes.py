# ruff: noqa: E501
"""Skeptic of models-r02: holes in the hourly perpetual tables while the coin traded on spot. Counts only. Argument: folder of steps.npz (r02_plan_counts.py)."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

B = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/crypto_base/dev"
q = np.load(Path(sys.argv[1]) / "steps.npz")
T, step4, pick = pd.DatetimeIndex(q["T"]), q["step4"], q["pick"]
traded = np.asarray(np.load(B / "um_60/trades.npy", mmap_mode="r")) > 0
spot = np.load(B / "spot_60/trades.npy", mmap_mode="r")
c = pd.read_csv(B / "coins.csv", dtype=str, keep_default_na=False)
um, sp = (c[c.market == m].reset_index(drop=True) for m in ("um", "spot"))
ends, off, rows = pd.date_range(end="2025-01-01", periods=traded.shape[1], freq="h"), spot.shape[1] - traded.shape[1], []
for k in np.unique(pick[step4]):
    z = np.flatnonzero(traded[k])
    gap = np.diff(z)
    for i in np.flatnonzero(gap > 6):
        a = ends[z[i]]
        if a >= pd.Timestamp("2022-01-01") and (step4 & (pick == k))[(T <= a) & (T > a - pd.Timedelta(days=1))].any():
            mates = np.flatnonzero((sp.asset == um.asset[k]).to_numpy())
            on = max(int((np.asarray(spot[x, off + z[i] + 1:off + z[i + 1]]) > 0).sum()) for x in mates)
            rows.append((um.asset[k], a, gap[i] - 1, on))
r = pd.DataFrame(rows, columns=["coin", "last bar ends", "hours", "hours with spot trades"])
print(r.groupby("last bar ends").agg(coins=("coin", "size"), hours=("hours", "max"), least_spot=("hours with spot trades", "min")).to_string())
