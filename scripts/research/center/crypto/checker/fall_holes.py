# ruff: noqa: E501, E731, B905, I001, F401
"""Checker, crypto-r01: hours in which many living contracts show no trade (holes in the archive)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from fall_cases import Data

d = Data()
t = d.traded
n = len(t)
first = np.argmax(t, axis=0)
last = n - 1 - np.argmax(t[::-1], axis=0)
rows = np.arange(n)[:, None]
living = (rows >= first) & (rows <= last)
gone = living & ~t
share = gone.sum(axis=1) / np.maximum(living.sum(axis=1), 1)
bad = pd.Series(share, index=d.times)["2020-04-01":]
bad = bad[bad > 0.10]
print("hours from April 2020 in which over a tenth of the living contracts have no trade:", len(bad))
by = bad.groupby((bad.index - pd.Timedelta(hours=1)).date).agg(["size", "max"])
for day, r in by.iterrows():
    print(f"  {day}: {int(r['size'])} hours, up to {r['max']:.0%}")
