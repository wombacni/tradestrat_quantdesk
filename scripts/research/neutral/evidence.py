# ruff: noqa: E501, F403, F405
"""The coin trend book over all years, against Bitcoin and Bitcoin's own trend, and beside the desk's books that kept their Sharpe
ratio in years not used to build them. Description of data already read; nothing is chosen here."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from crypto_signals import CFG, nwt, sr
from evidence_tools import ols

W, spot = Path(sys.argv[1]), sys.argv[2]
B = pd.read_parquet(W / "books.parquet")
A, Z = "2021-03-01", "2026-12-21"
c, f = (pd.read_parquet(W / f"panel/h00/{k}.parquet")["BTCUSDT"] for k in ("close", "fill_last"))
btc = (f.shift(-1) / f - 1)
btc.index = btc.index.normalize()
c.index = c.index.normalize()
sg = sum(np.sign(c / c.shift(k) - 1) for k in CFG["trend"]["days"]) / 5
v = np.log(c).diff().rolling(30).std() * 365**.5
pos = sg * .15 / v
bt = pos * btc - pos.diff().abs() * 5.5e-4


t = B["trend"]
for a, z, nm in ((A, "2024-12-29", "development"), ("2025-01-01", Z, "read"), (A, Z, "all")):
    b, q = ols(t.loc[a:z], [btc, bt])
    print(f"{nm:12s} trend SR {sr(t.loc[a:z]):.2f} t {nwt(t.loc[a:z]):.2f} | Bitcoin trend, same rule SR {sr(bt.loc[a:z]):.2f} | alpha {b[0] * 365:.1%} t {q[0]:.2f} "
          f"beta Bitcoin {b[1]:.2f}, Bitcoin trend {b[2]:.2f} | corr with it {t.loc[a:z].corr(bt.loc[a:z]):.2f}")
s0 = pd.read_parquet(spot)["trend"].loc[:"2020-12-31"]
full = pd.concat([s0, t.loc[A:Z]])
e = (1 + full).cumprod()
print(f"spot 2018-20 and perpetuals 2021-26 in a row: SR {sr(full):.2f} t {nwt(full):.2f} ret {full.mean() * 365:.1%} dd {(e / e.cummax() - 1).min():.1%} years "
      f"{(full.groupby(full.index.year).sum() * 100).round(1).to_dict()}")
x = pd.concat([s0, t.loc["2025-01-01":Z]])
print(f"only years not used to build it: SR {sr(x):.2f} t {nwt(x):.2f}; without the best 10 days {sr(x.drop(x.nlargest(10).index)):.2f}")
