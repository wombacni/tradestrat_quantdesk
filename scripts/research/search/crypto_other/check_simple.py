# ruff: noqa: E501, E731, E402, I001, B008, B023, B007
"""Does co09 b add anything to simpler rules on Bitcoin and Ether? Comparators: 200-day mean, 28-day trend, holding sized
to 60% volatility (the programme's O1 formula, here on Bitcoin and Ether alone). And carry at the capital it really needs."""
import sys

import pandas as pd

import base as b
import check_protection as c

P = b.majors()
D = P[P.index.hour == 0]
r = D.pct_change().mean(axis=1)
RR = D.pct_change()
own = pd.Series(c.tipp(r.loc["2016-04-02":].to_numpy())[0][:, 0], r.loc["2016-04-02":].index)
ma = (D > D.rolling(200).mean()).astype(float).where(D.rolling(200).count() == 200, 0)
vs = (0.6 / (r.rolling(30).std() * 365 ** .5)).clip(upper=1)
books = {"hold": r, "mean200": ((ma.shift(2) * RR).mean(axis=1) - ma.diff().abs().mean(axis=1) * 26e-4),
         "trend28": pd.Series(c.trend(r.dropna().to_numpy())[0][:, 0], r.dropna().index),
         "volsized": vs.shift(2) * r - vs.diff().abs() * 26e-4}
for a, z in (("2017-01-01", "2024-12-31"), ("2017-01-01", "2020-12-31"), ("2021-01-01", "2024-12-31"), ("2019-01-01", "2024-12-31")):
    y = own.loc[a:z]
    X = pd.DataFrame(books).loc[y.index].fillna(0)
    out = []
    for k, q in {"co09b": y, **{k: X[k] for k in X}}.items():
        f = c.fig(q.to_numpy()[:, None])
        out.append(f"{k} {f[0][0]:.0%} S {f[2][0]:.2f} dd {f[1][0]:.0%}")
    bb, t = b.nw(y.to_numpy(), X.to_numpy())
    text = " | ".join(out) + f" | alpha of co09b on all four {bb[0] * 365:.1%} t {t[0]:.1f}; correlation with volsized {y.corr(X['volsized']):.2f}, mean200 {y.corr(X['mean200']):.2f}"
    print(a, z, text)
    if "--log" in sys.argv:
        b.log("co09", "b against simple rules", f"{a}..{z}", text)
