# ruff: noqa: E501, F403, F405
"""Do learned weights beat equal weights? Walk-forward, refit each month, purged by the length of the target.
Settings fixed before the run: target = next 5 days' return, money- and beta-neutral, over volatility, ranked by day."""
import sys

import numpy as np
import pandas as pd
from crypto_signals import *  # noqa: F403
from sklearn.ensemble import HistGradientBoostingRegressor

P = load(sys.argv[1], "2024-12-30")
kind = sys.argv[2]
S, ok, vol, beta, mkt = signals(P)
R = returns(P)
c, q = P["close"], P["quote"]
r = c.pct_change(fill_method=None)
X = {k: z(v) for k, v in S.items()}
EQ = sum(v.fillna(0) for v in X.values()).where(ok) / len(X)
if kind != "ridge8":                       # further inputs a tree may use; all known at 00:00
    extra = {"r1": r, "r3": c / c.shift(3) - 1, "r7": c / c.shift(7) - 1, "r90": c / c.shift(90) - 1,
             "volchg": r.rolling(7).std() / r.rolling(60).std(), "amihud": (r.abs() / q).rolling(14).mean(),
             "size": q.rolling(30).median(), "beta": beta, "high": c / c.rolling(28).max(), "fund1": -P["funding_day"],
             "oivol": P["oi"] * c / q.rolling(7).mean(), "volu": q.rolling(3).mean() / q.rolling(30).mean()}
    X |= {k: z(v.replace([np.inf, -np.inf], np.nan).where(ok)) for k, v in extra.items()}
f5 = sum(R.shift(-i) for i in range(5))
m5 = f5.where(ok).mean(axis=1)
y = z(((f5.sub(m5 * 1, axis=0) - (beta - 1).mul(m5, axis=0)) / vol).where(ok))
F = np.stack([v.reindex(columns=c.columns).to_numpy() for v in X.values()], axis=2)
Y, OK_, days = y.to_numpy(), ok.to_numpy(), c.index
pred = np.full(Y.shape, np.nan)
start = days.get_loc("2020-10-01")
for m in pd.period_range("2021-07", "2024-12", freq="M"):
    te = np.where(days.to_period("M") == m)[0]
    tr = np.arange(start, te[0] - 6)                       # the last target ends before the first forecast
    a, b = F[tr], Y[tr]
    g = np.isfinite(b)
    A, B = a[g], b[g]
    if kind == "ridge8":
        A = np.nan_to_num(A)
        prior = np.full(A.shape[1], .02)                   # shrunk to equal weights, not to zero
        lam = len(A) * .05
        co = np.linalg.solve(A.T @ A + lam * np.eye(A.shape[1]), A.T @ B + lam * prior)
        f = np.nan_to_num(F[te]) @ co
    else:
        md = HistGradientBoostingRegressor(max_iter=150, learning_rate=.03, max_leaf_nodes=8, min_samples_leaf=400,
                                           l2_regularization=50, random_state=0).fit(A, B)
        f = md.predict(F[te].reshape(-1, F.shape[2])).reshape(len(te), -1)
    pred[te] = np.where(OK_[te], f, np.nan)
PR = z(pd.DataFrame(pred, days, c.columns))
A0, Z0 = "2021-07-02", "2024-12-29"
res = {}
for nm, sc in (("equal weights", EQ), (kind, PR), (f"half equal, half {kind}", z(EQ) + PR)):
    w = weights(sc.where(ok & PR.notna()), vol, beta, ok)
    for tag, rate, band in (("daily", 1, 0), ("half way", .5, 0)):
        bb = book(banded(w, ok, rate, band), P, R).loc[A0:Z0]
        res[f"{nm} {tag}"] = {"gross": sr(bb.price + bb.funding), "net": sr(bb.net), "net2x": sr(bb.net - bb.cost), "t": nwt(bb.net),
                              "ret": bb.net.mean() * 365, "vol": bb.net.std() * 365**.5, "turn": bb.turn.mean(),
                              **bb.net.groupby(bb.index.year).apply(sr).to_dict()}
print(pd.DataFrame(res).T.round(2).to_string())
