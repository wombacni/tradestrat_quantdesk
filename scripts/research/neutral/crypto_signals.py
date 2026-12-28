# ruff: noqa: E501, F403, F405
"""Signals and long-short books on perpetuals. Decision 00:00 UTC, fill 01:00, funding and costs charged."""
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
CFG = yaml.safe_load((ROOT / "config/research/neutral.yaml").read_text())["crypto"]
U = CFG["universe"]


def load(folder, end):
    out = {p.stem: pd.read_parquet(p) for p in Path(folder).glob("*.parquet")}
    cols = out["close"].columns
    return {k: v.reindex(columns=cols).loc[:end] for k, v in out.items()}


def returns(P):
    """Return held from the fill of d to the fill of d+1; a coin that stops trading is closed at its last price."""
    f = P["fill_last"].where(P["close"].notna())            # may be entered only while it trades
    r = P["fill_last"].shift(-1) / f - 1
    return r.where(f.notna())


def signals(P):
    c, q = P["close"], P["quote"]
    r = c.pct_change(fill_method=None)
    lr = np.log(c).diff()
    n = U["median_days"]
    med = q.rolling(n, min_periods=n).median()
    old = c.notna().cumsum() >= U["least_days"]
    ok = (med >= U["least_usd_day"]) & old & c.notna() & P["hs"].notna()
    ok &= med.where(ok).rank(axis=1, ascending=False) <= U["top"]
    vol = lr.rolling(30, min_periods=25).std()
    s = {"funding": -P["funding_day"].rolling(7, min_periods=7).mean(),
         "mom": np.log(c.shift(1) / c.shift(29)) / vol,
         "lowvol": -vol,
         "max": -r.rolling(28, min_periods=25).max(),
         "crowd": -np.log(P["ls_all"]).rolling(3, min_periods=1).mean(),
         "top": (np.log(P["ls_top"]) - np.log(P["ls_all"])).rolling(3, min_periods=1).mean(),
         "oi": -np.log(P["oi"] / P["oi"].shift(7)),
         "flow": (2 * P["buy"].rolling(7).sum() / q.rolling(7).sum() - 1)}
    s = {k: v.replace([np.inf, -np.inf], np.nan).where(ok) for k, v in s.items()}
    mkt = r.where(ok).mean(axis=1)
    cov = r.mul(mkt, axis=0).rolling(60, min_periods=40).mean() - r.rolling(60, min_periods=40).mean().mul(
        mkt.rolling(60, min_periods=40).mean(), axis=0)
    beta = (cov.div(mkt.rolling(60, min_periods=40).var(), axis=0) * .75 + .25).clip(0, 3)
    return s, ok, vol, beta, mkt


def z(s):
    k = s.notna().sum(axis=1)
    x = s.rank(axis=1).sub((k + 1) / 2, axis=0).div(k, axis=0) * 12**.5
    return x.where(k >= 15)


def weights(score, vol, beta, ok):
    """Score over volatility, then money and beta taken out; one unit of gross exposure on both sides together."""
    w = (score / vol).where(ok).to_numpy()
    b = beta.where(ok).to_numpy()
    out = np.zeros_like(w)
    for t in range(len(w)):
        m = np.isfinite(w[t]) & np.isfinite(b[t])
        if m.sum() < 15:
            continue
        X = np.column_stack([np.ones(m.sum()), b[t, m]])
        iv = 1 / vol.to_numpy()[t, m] ** 2                       # residual in the metric of inverse variance
        y = w[t, m]
        co = np.linalg.solve(X.T @ (X * iv[:, None]), X.T @ y)
        e = y - iv * (X @ co)
        out[t, m] = e / np.abs(e).sum()
    return pd.DataFrame(out, index=score.index, columns=score.columns)


def banded(w, ok, rate=1.0, band=0.0):
    """Move ``rate`` of the way to the target, only for coins further away than ``band`` times the mean position."""
    x, o = w.to_numpy(), ok.to_numpy()
    h, cur = np.zeros_like(x), np.zeros(x.shape[1])
    for t in range(len(x)):
        size = 1 / max((x[t] != 0).sum(), 1)
        gap = x[t] - cur
        go = (np.abs(gap) > band * size) | ~o[t]
        step = np.where(o[t], rate * gap, gap)
        cur = np.where(go, cur + step, cur)
        h[t] = cur
    return pd.DataFrame(h, index=w.index, columns=w.columns)


def book(h, P, R, mult=1.0, fee=None):
    """Daily return per unit of gross exposure: price, funding, costs apart."""
    fee = CFG["fee_bp_side"] if fee is None else fee
    price = (h * R.fillna(0)).sum(axis=1)
    fund = -(h * P["funding_held"].fillna(0)).sum(axis=1)
    side = (fee * 1e-4 + P["hs"].ffill(limit=5).fillna(20e-4)) * mult
    cost = (h.diff().abs() * side).sum(axis=1)
    turn = h.diff().abs().sum(axis=1)
    return pd.DataFrame({"net": price + fund - cost, "price": price, "funding": fund, "cost": cost, "turn": turn})


def sr(x):
    x = x.dropna()
    return x.mean() / x.std() * 365**.5


def nwt(x, lags=10):
    x = x.dropna().to_numpy()
    u = x - x.mean()
    s = u @ u
    for k in range(1, lags + 1):
        s += 2 * (1 - k / (lags + 1)) * (u[k:] @ u[:-k])
    return x.mean() / (s**.5 / len(x))
