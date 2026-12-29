# ruff: noqa: E501
"""Skeptic, crypto-r02: which effect would the climax short need? Errors of the lead's cases, centred again within every selection; no outcome level.

Usage: r02_climax.py <centred.pkl>
"""
import pickle
import sys

import numpy as np
from scipy.stats import norm

C = pickle.load(open(sys.argv[1], "rb"))["climax"]
col = "stop 25%, hedged"
for nm, m in (("every case", C.in_week >= 0), ("first ten of a week", C.in_week < 10), ("first two of a day", C.in_day < 2), ("first of a day", C.in_day < 1)):
    d = C[m].dropna(subset=[col]).copy()
    d["x"] = d[col] - d.groupby("y")[col].transform("mean")
    out = []
    for k in (d, d[d.y >= 2023]):
        z = k.groupby(k.t.dt.to_period("W")).x.sum()
        out.append((len(k), float(np.sqrt((z ** 2).sum() * len(z) / (len(z) - 1)) / len(k))))
    (n1, e1), (n2, e2) = out
    net = next(v for v in np.arange(0, .03, .0001) if norm.cdf(v / e1) * norm.cdf(v / e2 - 1.645) >= .5)
    print(f"{nm:20s} development n {n1} error {e1 * 1e4:.0f} bp, read as 2023 and 2024 n {n2} error {e2 * 1e4:.0f} bp | net effect for 50 of 100 in both steps {net * 1e4:.0f} bp; before costs of 29 bp {net * 1e4 + 29:.0f}, of 22 bp {net * 1e4 + 22:.0f}")
    for cost in (29, 22):
        print("      costs", cost, "| gross 36, 54, 60, 73 bp: both steps", [round(100 * norm.cdf((g - cost) / 1e4 / e1) * norm.cdf((g - cost) / 1e4 / e2 - 1.645)) for g in (36, 54, 60, 73)])
