# ruff: noqa: E501, F403, F405
"""Boosted trees beside equal weights, refitted each month on all earlier days, purged by the target's length (described, no claim)."""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from crypto_signals import *  # noqa: F403

BOX = {}


def inputs(P):
    S, ok, vol, beta, _ = signals(P)
    R, c, q = returns(P), P["close"], P["quote"]
    r = c.pct_change(fill_method=None)
    X = {k: z(v) for k, v in S.items()}
    eq = sum(v.fillna(0) for v in X.values()).where(ok) / len(X)
    more = {"r1": r, "r3": c / c.shift(3) - 1, "r7": c / c.shift(7) - 1, "r90": c / c.shift(90) - 1,
            "volchg": r.rolling(7).std() / r.rolling(60).std(), "amihud": (r.abs() / q).rolling(14).mean(),
            "size": q.rolling(30).median(), "beta": beta, "high": c / c.rolling(28).max(), "fund1": -P["funding_day"],
            "oivol": P["oi"] * c / q.rolling(7).mean(), "volu": q.rolling(3).mean() / q.rolling(30).mean()}
    X |= {k: z(v.replace([np.inf, -np.inf], np.nan).where(ok)) for k, v in more.items()}
    f5 = sum(R.shift(-i) for i in range(5))
    m5 = f5.where(ok).mean(axis=1)
    y = z(((f5.sub(m5, axis=0) - (beta - 1).mul(m5, axis=0)) / vol).where(ok))
    F = np.stack([v.reindex(columns=c.columns).to_numpy("float32") for v in X.values()], axis=2)
    return F, y.to_numpy(), ok, vol, beta, eq, R


def _start(F, Y, start):
    BOX.update(F=F, Y=Y, start=start)


def fit(te):
    from sklearn.ensemble import HistGradientBoostingRegressor
    from threadpoolctl import threadpool_limits
    F, Y = BOX["F"], BOX["Y"]
    tr = slice(BOX["start"], te[0] - 6)
    g = np.isfinite(Y[tr])
    with threadpool_limits(1):
        m = HistGradientBoostingRegressor(max_iter=150, learning_rate=.03, max_leaf_nodes=8, min_samples_leaf=400,
                                          l2_regularization=50, random_state=0).fit(F[tr][g], Y[tr][g])
        return te, m.predict(F[te].reshape(-1, F.shape[2])).reshape(len(te), -1)


def tree_book(P, first, last):
    F, Y, ok, vol, beta, eq, R = inputs(P)
    days = P["close"].index
    pred = np.full(Y.shape, np.nan)
    jobs = [np.where(days.to_period("M") == m)[0] for m in pd.period_range(first, last, freq="M")]
    with ProcessPoolExecutor(4, initializer=_start, initargs=(F, Y, days.get_loc("2020-10-01"))) as pool:
        for te, f in pool.map(fit, jobs):
            pred[te] = f
    pr = z(pd.DataFrame(pred, days, ok.columns).where(ok))
    w = banded(weights((z(eq) + pr).where(ok & pr.notna()), vol, beta, ok), ok, .5, 0)
    return book(w, P, R)
