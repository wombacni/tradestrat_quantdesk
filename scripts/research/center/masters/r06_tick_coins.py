# ruff: noqa: E501
"""masters-r06: can the coin trend rule be split by the size of the price step? Counts and swings only.

Coins of ext/crypto_archive (perpetuals, hourly, to 31 Dec 2024). Trend rule as in coin_neutral.md (sign over 7, 14, 28,
56, 112 days, 60 most traded, size by volatility), decided once a day, held from the next day. Every book's mean of each
year is taken out before anything is printed: no return is shown.
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/crypto_base/dev"
co = pd.read_csv(D / "coins.csv")
co = co[co.market != "spot"].reset_index(drop=True)
cl = np.load(D / "um_60/close.npy").astype(float)
qv = np.load(D / "um_60/quote.npy").astype(float)
hs = np.load(D / "um_60/hs.npy").astype(float)
assert len(co) == len(cl), (len(co), len(cl))
h = pd.date_range("2020-01-01", periods=cl.shape[1], freq="h")
days = pd.DatetimeIndex(h[::24])
C = pd.DataFrame(cl[:, 23::24].T, index=days, columns=co.coin)
Q = pd.DataFrame(np.nansum(qv.reshape(len(cl), -1, 24), axis=2).T, index=days, columns=co.coin)
with np.errstate(all="ignore"):
    H = pd.DataFrame(np.nanmedian(hs.reshape(len(cl), -1, 24), axis=2).T, index=days, columns=co.coin)
r = C.pct_change(fill_method=None)
r = r.where(r.abs() < 3)
sd = r.rolling(30, min_periods=20).std()
steps = sorted({m * 10.0**e for e in range(-8, 3) for m in (1, 2, 5)}, reverse=True)


def tick(p):
    p = p[np.isfinite(p) & (p > 0)]
    if len(p) < 200:
        return np.nan
    for b in steps:
        if b > np.median(p) / 20:
            continue
        x = p / b
        if (np.abs(x - np.round(x)) < np.maximum(1e-3, 1.2e-7 * x)).mean() > 0.95:
            return b if 1.2e-7 * np.median(x) < 0.05 else np.nan  # float32 cannot show finer steps
    return np.nan


mon = h.to_period("M")
T = pd.DataFrame(index=pd.period_range("2020-01", "2024-12", freq="M"), columns=co.coin, dtype=float)
for m in T.index:
    s = np.flatnonzero(mon == m)
    for i, c in enumerate(co.coin):
        T.loc[m, c] = tick(cl[i, s])
Tn = T.shift(1).reindex(days.to_period("M"))
Tn.index = days
rel = Tn / C.shift(1) / sd.shift(1)  # step over a day's swing, known a day before
live = (C.notna().rolling(60).sum() >= 60) & (Q.rolling(30).median() >= 5e6)
rk = Q.rolling(30).median().where(live).rank(axis=1, ascending=False)
top = rk <= 60
A = slice("2021-03-01", "2024-12-29")
rel = rel.where(top)
print("coins a day in the 60:", top[A].sum(axis=1).groupby(top[A].index.year).median().to_dict(), "with a step known:", rel[A].notna().sum(axis=1).groupby(rel[A].index.year).median().to_dict())
print("step over a day's swing, 5/25/50/75/95 in 100 by year")
print(rel[A].stack().groupby(level=0).quantile([.05, .25, .5, .75, .95]).unstack().groupby(lambda d: d.year).median().round(4))
print("step in bp of the price, same")
bp = (Tn / C.shift(1)).where(top) * 1e4
print(bp[A].stack().groupby(level=0).quantile([.05, .25, .5, .75, .95]).unstack().groupby(lambda d: d.year).median().round(2))
sg = sum(np.sign(C / C.shift(k) - 1) for k in (7, 14, 28, 56, 112)) / 5
w = (sg * 0.15 / (sd * 365**0.5)).where(top)
big = rel.ge(rel.median(axis=1), axis=0) & rel.notna()
small = rel.notna() & ~big
f = r.shift(-2)  # decided at the end of day t, filled a day later


def book(mask):
    x = w.where(mask)
    n = mask.sum(axis=1)
    b = (x * f).sum(axis=1).div(n)
    to = x.div(n, axis=0).fillna(0).diff().abs().sum(axis=1)
    gross = x.abs().sum(axis=1) / n
    c = (x.div(n, axis=0).fillna(0).diff().abs() * (H + 5e-4).fillna(1e-3)).sum(axis=1)
    b, to, gross, c = b[A], to[A], gross[A], c[A]
    return b - b.groupby(b.index.year).transform("mean"), to, gross, c


out = {}
for nm, mk in (("large step", big), ("small step", small), ("all", rel.notna())):
    b, to, g, c = book(mk)
    out[nm] = b
    print(f"{nm:11s} coins {mk[A].sum(axis=1).median():.0f} | swing a year {b.std() * 365**.5:.1%} | money in the market {g.mean():.2f} | traded a year {to.sum() / len(to) * 365:.0f} times | cost a year {c.mean() * 365:.2%} | half spread bp {(H.where(mk)[A].stack().median()) * 1e4:.2f}")
rho = out["large step"].corr(out["small step"])
d = out["large step"] / out["large step"].std() - out["small step"] / out["small step"].std()
yrs = len(d) / 365
print(f"link of the two halves {rho:.2f}; years {yrs:.1f}; error of a ratio {yrs**-.5:.2f}; error of the difference of two ratios {(2 - 2 * rho)**.5 * yrs**-.5:.2f}")
v = Q.rolling(30).median().where(top)
print("rank link of step with dollar volume", round(rel[A].corrwith(v[A], axis=1, method="spearman").mean(), 2), "with volatility", round(rel[A].corrwith(sd.shift(1)[A], axis=1, method="spearman").mean(), 2))
print("share of large-step coins still large a year later", round((big[A] & big.shift(365)[A]).sum().sum() / big.shift(365).where(rel.notna())[A].sum().sum(), 2))
print("steps read off for known coins, December 2023:", {c: T.loc["2023-12", c] for c in T.columns if c.split("/")[0] in ("BTCUSDT", "ETHUSDT", "DOGEUSDT", "XRPUSDT", "SOLUSDT", "ADAUSDT", "LTCUSDT", "TRXUSDT")})
vb = v.ge(v.median(axis=1), axis=0)
for nm, a in (("more traded half", vb), ("less traded half", ~vb)):
    print(nm, "large-step coins", (big & a)[A].sum(axis=1).median(), "small-step", (small & a)[A].sum(axis=1).median())
