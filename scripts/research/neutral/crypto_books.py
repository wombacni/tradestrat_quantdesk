# ruff: noqa: E501, F403, F405
"""The two final books on perpetuals: ``neutral`` (eight signals, equal weight) and ``trend`` (five horizons, long and short)."""
import sys

import numpy as np
import pandas as pd
from crypto_signals import *  # noqa: F403
from crypto_signals import CFG

FI, TR = CFG["final"], CFG["trend"]


def scaled(w, P, R):
    """Exposure by the book's own past volatility: known when the position is decided, two days old."""
    g = (w * R.fillna(0)).sum(axis=1)
    g = g.where(w.abs().sum(axis=1) > 0)
    k = FI["vol_target"] / (g.ewm(span=FI["vol_span"], min_periods=FI["vol_least"]).std() * 365**.5)
    k = k.shift(2)
    gross = w.abs().sum(axis=1).replace(0, np.nan)
    k = np.minimum(k, FI["most_gross"] / gross)
    return w.mul(k, axis=0).fillna(0)


def raw_weights(P):
    S, ok, vol, beta, mkt = signals(P)
    eq = sum(z(v).fillna(0) for v in S.values()).where(ok) / len(S)
    c = P["close"]
    sg = sum(np.sign(c / c.shift(k) - 1).fillna(0) for k in TR["days"]) / len(TR["days"])
    t = (sg / vol).where(ok)
    t = t.div((1 / vol).where(ok).sum(axis=1), axis=0).fillna(0)
    return {"neutral": weights(eq, vol, beta, ok), "trend": t}, mkt


def books(folders, end, **kw):
    """Daily tables per book: mean of the parts. Index: the day the part was decided on."""
    got = {}
    for f in folders:
        P = load(f, end)
        R = returns(P)
        W, mkt = raw_weights(P)
        for k, w in W.items():
            got.setdefault(k, []).append(book(scaled(w, P, R), P, R, **kw))
        got.setdefault("market", []).append(mkt.shift(-1).to_frame("net"))
    out = {}
    for k, parts in got.items():
        for p in parts:
            p.index = p.index.normalize()
        out[k] = sum(p.reindex(parts[0].index) for p in parts) / len(parts)
    out["both"] = (out["neutral"] + out["trend"]) / 2
    return out


def line(name, b, a, e, bench=None):
    b = b.loc[a:e].dropna()
    n, eq = b.net, (1 + b.net).cumprod()
    m = n.resample("ME").sum()
    d = {"ret": n.mean() * 365, "vol": n.std() * 365**.5, "SR": sr(n), "SR gross": sr(b.price + b.funding), "SR 2x cost": sr(n - b.cost),
         "t": nwt(n), "dd": (eq / eq.cummax() - 1).min(), "months+": (m > 0).mean(), "turn/day": b.turn.mean(), "cost/yr": b.cost.mean() * 365,
         "funding/yr": b.funding.mean() * 365}
    if bench is not None:
        d["corr mkt"] = n.corr(bench.net.loc[a:e])
    return pd.Series(d, name=name)


if __name__ == "__main__":
    B = books(sys.argv[1].split(","), "2024-12-30")
    A, Z = "2021-03-01", "2024-12-29"
    print(pd.DataFrame([line(k, B[k], A, Z, B["market"]) for k in ("neutral", "trend", "both")]).round(2).T.to_string())
    print(pd.DataFrame({k: B[k].net.loc[A:Z].groupby(B[k].loc[A:Z].index.year).apply(sr) for k in ("neutral", "trend", "both")}).round(2))
    print("corr neutral, trend", round(B["neutral"].net.loc[A:Z].corr(B["trend"].net.loc[A:Z]), 2))
    if len(sys.argv) > 2:
        pd.DataFrame({k: B[k].net for k in B}).to_parquet(sys.argv[2])
