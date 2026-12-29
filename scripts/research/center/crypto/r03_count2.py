# ruff: noqa: E501
"""Round crypto-r03, second count: states only (funding gap of the widest coins, how long price gaps stand). No return of a rule."""

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r03_count import HOURLY, half  # noqa: E402

CR3 = Path(os.environ["CR3"])
P = {f.stem: pd.read_parquet(f) for f in CR3.glob("??_*.parquet")}
both = P["hl_mid_px"].notna() & P["bn_close"].notna()
day = lambda x, how="sum": getattr(x.resample("1D", closed="right", label="right"), how)()  # noqa: E731
hours = day(both)
on = (hours >= 23) | (hours >= 13).mul(pd.Series(hours.index >= "2024-08-01", hours.index), axis=0)
usd = np.minimum(day(P["hl_day_ntl_vlm"], "last"), day(P["bn_quote"])).rolling(14, min_periods=10).median()
ok = on & (usd >= 0.25e6)
hl = day(P["hl_funding"].where(both))
hl = hl.where(~(hours < 24).mul(pd.Series(hours.index > HOURLY, hours.index), axis=0), hl / hours * 24)
w = ((hl - day(P["bn_funding"])).where(on) * 365).rolling(7, min_periods=7).mean().where(ok)
H = half(w.index)
print("1. Mean 7-day gap without sign, points a year of one leg, of the K widest coins of the day (state on that day, not what followed)")
for k in (5, 10, 20):
    t = w.abs().apply(lambda r, k=k: r.nlargest(k).mean() if r.count() >= k else np.nan, axis=1) * 100
    print(f"  {k}: mean by half-year {t.groupby(H).mean().round(1).to_dict()}; by quarter {t.groupby(t.index.to_period('Q')).mean().round(0).to_dict()}")
    if k == 10:
        s = w.apply(lambda r: (r.loc[r.abs().nlargest(10).index] > 0).mean() if r.count() >= 10 else np.nan, axis=1)
        print("     of these Hyperliquid dearer:", s.groupby(H).mean().round(2).to_dict())
        top = w.abs().rank(axis=1, ascending=False) <= 10
        stay = {n: ((top & top.shift(n, fill_value=False)).sum(axis=1) / 10).groupby(H).mean().round(2).to_dict() for n in (7, 14, 28)}
        print("     still among the ten widest after N days:", stay)

print("2. Price gap: Hyperliquid's middle one minute before the full hour against Binance's last trade at the full hour; the same against its own oracle price of the same moment")
g = np.log(P["hl_mid_px"] / P["bn_close"]).where(both)
o = np.log(P["hl_mid_px"] / P["hl_oracle_px"]).where(both)
for name, v in (("against Binance", g), ("against the oracle", o)):
    dev = (v - v.rolling(168, min_periods=100).median()).where(ok.reindex(v.index, method="bfill").fillna(False).astype(bool)) * 1e4
    for bar in (60, 100):
        a = dev.abs() > bar
        new = a & ~a.shift(1, fill_value=False)
        lasts = {n: round(float(((np.sign(dev) * np.sign(dev.shift(-n)) > 0) & (dev.shift(-n).abs() > 30))[new].stack().mean()), 2) for n in (1, 3, 12, 24)}
        n = new.sum(axis=1)
        print(f"  {name}, beyond {bar} bp: beginnings {n.groupby(half(n.index)).sum().to_dict()}, days {int(n.resample('1D').sum().gt(0).sum())}; share still beyond 30 bp after 1, 3, 12, 24 hours {lasts}")
far = (g.abs() > 0.02).sum()
print("coins with hours further apart than 2%:", far[far > 0].sort_values(ascending=False).to_dict())
