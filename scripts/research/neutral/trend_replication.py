# ruff: noqa: E501, F403, F405
"""The frozen coin trend rule, unchanged, on other markets: futures 1980 to 2021 and spot coins 2018 to 2020.
Written after the read of coin_neutral and before the first figure. No setting is chosen: horizons 7, 14, 28, 56, 112
calendar days are 5, 10, 20, 40, 80 sessions; score over 30-day deviation, 15% volatility from the own past, gross at most as given."""
import os
import sys

import numpy as np
import pandas as pd

part = sys.argv[1]
if part == "futures":
    from futures_signals import CFG, CLS, load, sr, tstat
    D = load("2021-12-31")
    R = D["ret"]
    live = R.notna().cumsum() > 0
    R0 = R.clip(-.5, .5).fillna(0).where(live)
    L = np.log1p(R0)
    vol = L.rolling(21, min_periods=18).std().clip(lower=.004 / 252**.5)
    ok = live & (R0.notna().cumsum() >= 85) & vol.notna()
    sg = sum(np.sign(L.rolling(n, min_periods=n).sum()) for n in (5, 10, 20, 40, 80)) / 5
    w = (sg / vol).where(ok)
    w = w.div((1 / vol).where(ok).sum(axis=1), axis=0).fillna(0)
    passive = (1 / vol).where(ok)
    passive = passive.div(passive.sum(axis=1), axis=0).fillna(0)
    tick = CFG["cost_bond_bp"]
    cost = pd.Series({m: tick.get(m, CFG["cost_bp_side"][CLS[m]]) * 1e-4 for m in w})
    out = {}
    # inverse volatility over all markets puts most risk evenly; the short bonds only hold large sums
    for nm, x in (("trend", w), ("always long", passive)):
        g = (x.shift(2) * R0).sum(axis=1)
        k = (.15 / (g.where(g != 0).ewm(span=60, min_periods=40).std() * 252**.5)).shift(1)
        p = x.shift(2).mul(k, axis=0).fillna(0)
        c = (p.diff().abs() * cost).sum(axis=1) + (p.abs() * D["roll"].fillna(0) * 2 * cost).sum(axis=1)
        out[nm] = pd.DataFrame({"gross": (p * R0).sum(axis=1), "cost": c})
        by = (p * R0).T.groupby(CLS).sum().T
        for a, b in (("1980", "1999"), ("2000", "2012"), ("2013", "2021"), ("1980", "2021")):
            y = out[nm].loc[a:b]
            n = y.gross - y.cost
            q = (1 + n).cumprod()
            print(f"{nm:12s} {a}-{b} gross {sr(y.gross):5.2f} net {sr(n):5.2f} 2x {sr(y.gross - 2 * y.cost):5.2f} t {tstat(n):5.2f} dd {(q / q.cummax() - 1).min():5.0%} "
                  f"cost {y.cost.mean() * 252:.1%} | gross by class {by.loc[a:b].apply(sr).round(2).to_dict()}")
if part == "spot":
    from crypto_signals import CFG, nwt, sr
    S = os.environ["QUANTDESK_STORE"] + "/nl_results/crypto_base/dev/"
    names = pd.read_csv(S + "coins.csv").query("market=='spot'").coin.tolist()
    T = 65040
    end = (pd.Timestamp("2025-01-01") - pd.Timestamp("2017-08-01")).days
    first = pd.Timestamp("2025-01-01") - pd.Timedelta(hours=T - 1)
    A = {k: np.load(S + f"spot_60/{k}.npy", mmap_mode="r")[:, : 24 * 1300] for k in ("close", "quote", "hs")}
    print("first bar ends", first)
    off = (24 - first.hour) % 24
    grid = pd.date_range(first, periods=24 * 1300, freq="h")
    res = []
    for h in (0, 6, 12, 18):
        at = np.arange(off + h, 24 * 1300 - 26, 24)
        ix = grid[at].normalize()
        cf = pd.DataFrame(np.asarray(A["close"]).T).ffill(limit=24).to_numpy()
        la = pd.DataFrame(np.asarray(A["close"]).T).ffill().to_numpy()
        f = lambda a: pd.DataFrame(a, ix, names)  # noqa: E731, B023
        c, fill, nxt = f(cf[at]), f(la[at + 1]), f(la[at + 25])
        q = f(pd.DataFrame(np.asarray(A["quote"]).T).rolling(24, min_periods=1).sum().to_numpy()[at])
        hs = f(np.asarray(A["hs"]).T[at])
        med = q.rolling(30, min_periods=30).median()
        U = CFG["universe"]
        ok = (med >= U["least_usd_day"]) & (c.notna().cumsum() >= 60) & c.notna() & hs.notna()
        ok &= med.where(ok).rank(axis=1, ascending=False) <= U["top"]
        vol = np.log(c).diff().rolling(30, min_periods=25).std()
        sg = sum(np.sign(c / c.shift(k) - 1).fillna(0) for k in CFG["trend"]["days"]) / 5
        R = (nxt / fill - 1).where(c.notna())
        for nm, s in (("trend", sg), ("always long", sg * 0 + 1)):
            w = (s / vol).where(ok)
            w = w.div((1 / vol).where(ok).sum(axis=1), axis=0).fillna(0)
            g = (w * R.fillna(0)).sum(axis=1)
            k = (.15 / (g.where(w.abs().sum(axis=1) > 0).ewm(span=60, min_periods=40).std() * 365**.5)).shift(2).clip(upper=3)
            p = w.mul(k, axis=0).fillna(0)
            res.append((nm, (p * R.fillna(0)).sum(axis=1), (p.diff().abs() * (10e-4 + hs.fillna(20e-4))).sum(axis=1), ok.sum(axis=1)))
    for nm in ("trend", "always long"):
        g = sum(x[1] for x in res if x[0] == nm) / 4
        c = sum(x[2] for x in res if x[0] == nm) / 4
        n = (g - c).loc["2018-04-01":"2020-12-31"]
        if len(sys.argv) > 2:
            n.rename(nm).to_frame().to_parquet(f"{sys.argv[2]}_{nm.replace(' ', '_')}.parquet")
        e = (1 + n).cumprod()
        print(f"{nm:12s} spot 2018-04 to {n.index[-1].date()} gross {sr(g.loc[n.index]):.2f} net {sr(n):.2f} t {nwt(n):.2f} dd {(e / e.cummax() - 1).min():.0%} "
              f"by year {n.groupby(n.index.year).apply(sr).round(2).to_dict()} coins {res[0][3].groupby(res[0][3].index.year).mean().round(0).to_dict()}")
