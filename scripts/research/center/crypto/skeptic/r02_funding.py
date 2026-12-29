# ruff: noqa: E501
"""Skeptic, crypto-r02: how far do the funding sums of the cases of 2021 to 2024 scatter, and which cases have no funding or no 5-minute table?

Funding sums are centred within year and kind before anything is printed; no mean, sign or share of a real outcome.
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT / "scripts/nl"), str(ROOT / "src"), str(ROOT / "scripts/research/center/crypto")]
from crypto_base import tables  # noqa: E402
from r02_plan_numbers import basket_rows  # noqa: E402

N = pickle.load(open(sys.argv[1], "rb"))["new"]
w = tables.load(pd.Timestamp("2024-12-31"), fine=False, trim=False)
b = w.um
f = np.array([np.nansum(b.funding[r + 2: r + 170, j]) for r, j in zip(N.r, N.j, strict=True)])
z = pd.Series(f, N.index)
z = z - z.groupby([N.y, N.kind]).transform("mean")
print(f"funding of the week, centred: deviation {z.std():.2%}; farther than 5 points from the middle {int((z.abs() > .05).sum())} cases, than 10 points {int((z.abs() > .10).sum())}, of {len(z)}")
none = [b.names[j].split("/")[0] for r, j in zip(N.r, N.j, strict=True) if not (b.funding[r + 2: r + 170, j] != 0).any()]
print("cases without a single payment in the store:", none)
fine = set(tables.fine_coins("um"))
print("cases without a 5-minute table (raw files exist for all):", sum(b.names[j] not in fine for j in N.j), "of", len(N))
top = basket_rows(b, N.r.to_numpy())
q = np.nansum(b.quote[: len(b.times) // 24 * 24].reshape(len(b.times) // 24, 24, -1), axis=1)
year = pd.DataFrame(q).rolling(365, min_periods=60).median().to_numpy()
big = 0
for r in N.r:
    d = (r + 1) // 24 - 1
    big += len(set(top[r]) - set(np.argsort(-np.nan_to_num(year[d], nan=-1))[:20]))
print(f"legs of the ten that are not among the 20 most traded of the last year: {big} of {10 * len(N)}")
hole = b.trades > 0
btc = b.col(w.code("BTC"))
for s in ("SOLUSDT", "XRPUSDT", "LUNAUSDT", "BTCUSDT", "ETHUSDT"):
    k = next(i for i, n in enumerate(b.names) if n.startswith(s))
    x = np.flatnonzero(~hole[b.first[k]: b.last[k], k]) + b.first[k]
    g = np.split(x, np.flatnonzero(np.diff(x) > 1) + 1)
    print("  hours without a trade,", s, [(str(b.times[v[0]])[:16], len(v)) for v in g if len(v)][:10])
