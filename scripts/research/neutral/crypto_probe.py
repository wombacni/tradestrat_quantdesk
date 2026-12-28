# ruff: noqa: E501, F403, F405
"""Attempts to break the equal-weight book (ALL8 daily). Nothing here chooses a setting."""
import sys

import numpy as np
import pandas as pd
from crypto_signals import *  # noqa: F403
from crypto_signals import U

A, Z = "2021-01-15", "2024-12-29"
folder, part = sys.argv[1], sys.argv[2]
P0 = load(folder, "2024-12-30")


def all8(P, only=None, drop=None):
    S, ok, vol, beta, mkt = signals(P)
    ks = [k for k in S if (only is None or k in only) and k != drop]
    sc = sum(z(S[k]).fillna(0) for k in ks).where(ok) / len(ks)
    return weights(sc, vol, beta, ok), ok, mkt, sc, vol, beta


def show(name, b):
    b = b.loc[A:Z]
    yr = b.net.groupby(b.index.year).apply(sr).round(2).tolist()
    eq = (1 + b.net).cumprod()
    print(f"{name:42s} SR {sr(b.net):5.2f} 2x {sr(b.net - b.cost):5.2f} t {nwt(b.net):5.2f} "
          f"ret {b.net.mean() * 365:6.1%} vol {b.net.std() * 365**.5:5.1%} dd {(eq / eq.cummax() - 1).min():6.1%} {yr}", flush=True)


w, ok, mkt, sc, vol, beta = all8(P0)
R = returns(P0)
b = book(w, P0, R)
if part == "a":
    show("base", b)
    m = mkt.shift(-1).loc[A:Z]
    n = b.net.loc[A:Z]
    print("beta to market", round(np.polyfit(m.fillna(0), n, 1)[0], 3), "corr", round(n.corr(m), 3))
    for fee in (2, 10, 15):
        show(f"fee {fee} bp a side", book(w, P0, R, fee=fee))
    late = {k: v for k, v in P0.items()}
    R1 = R.shift(-1)
    P1 = dict(P0, funding_held=P0["funding_held"].shift(-1))
    show("filled 24 hours later", book(w.where(R1.notna(), 0), P1, R1))
    c = R.abs()
    lim = c.where(ok).quantile(.99, axis=1)
    show("extreme 1% of coin-days cut", book(w, P0, R.clip(-lim, lim, axis=0)))
    show("returns capped at +-15%", book(w, P0, R.clip(-.15, .15)))
    x = b.net.loc[A:Z]
    print("without the 10 best days SR", round(sr(x.drop(x.nlargest(10).index)), 2), "best month share",
          round(x.resample("ME").sum().max() / x.sum(), 2), "positive months", round((x.resample("ME").sum() > 0).mean(), 2))
    long, short = book(w.clip(lower=0), P0, R).loc[A:Z], book(w.clip(upper=0), P0, R).loc[A:Z]
    mk = mkt.shift(-1).loc[A:Z].fillna(0)
    for nm, side in (("long side", long), ("short side", short)):
        be = np.polyfit(mk, side.net, 1)
        print(nm, f"net {side.net.mean() * 365:.1%} beta {be[0]:.2f} alpha {be[1] * 365:.1%}")
    pn = (w * (R - 0)).loc[A:Z].sum().sort_values()
    print("coins:", len(pn), "top 5 share of price gain", round(pn.tail(5).sum() / pn.sum(), 2), "coins with a gain", round((pn > 0).mean(), 2))
    g = w.loc[A:Z].abs()
    print("largest position", round(g.max(axis=1).mean(), 3), "names", int((g > 0).sum(axis=1).mean()))
if part == "b":
    for top in (30, 40, 100):
        U["top"] = top
        w2 = all8(P0)[0]
        show(f"largest {top} coins", book(w2, P0, R))
    U["top"] = 60
    for usd in (3e7, 1e8):
        U["least_usd_day"] = usd
        show(f"at least {usd / 1e6:.0f} m USD a day", book(all8(P0)[0], P0, R))
    U["least_usd_day"] = 1e7
    for k in ("funding", "mom", "lowvol", "max", "crowd", "top", "oi", "flow"):
        show(f"without {k}", book(all8(P0, drop=k)[0], P0, R))
if part == "c":
    rng = np.random.default_rng(1)
    base = sr(b.net.loc[A:Z])
    res = []
    X = sc.to_numpy()
    for _ in range(60):                       # each coin's score handed to another coin, fixed for a month at a time
        Y = X.copy()
        for _, ix in pd.Series(range(len(sc)), index=sc.index.to_period("M")).groupby(level=0):
            r = ix.to_numpy()
            cols = np.where(np.isfinite(X[r]).all(axis=0))[0]
            Y[np.ix_(r, cols)] = X[np.ix_(r, rng.permutation(cols))]
        q = weights(pd.DataFrame(Y, sc.index, sc.columns), vol, beta, ok)
        bb = book(q, P0, R).loc[A:Z]
        res.append((sr(bb.net), sr(bb.price + bb.funding)))
    res = np.array(res)
    print("scores of other coins: gross SR mean, sd, max", res[:, 1].mean().round(2), res[:, 1].std().round(2), res[:, 1].max().round(2),
          "net mean", res[:, 0].mean().round(2), "real net", round(base, 2))
    # look-ahead: noise after a day must not move earlier weights
    cut = "2023-06-01"
    PN = {k: v.copy() for k, v in P0.items()}
    for v in PN.values():
        a = v.loc[cut:].to_numpy()
        v.loc[cut:] = a * np.exp(rng.normal(0, .5, a.shape))
    d = (all8(PN)[0].loc[:"2023-05-31"] - w.loc[:"2023-05-31"]).abs().max().max()
    print("largest change of a weight before the noise:", d)
