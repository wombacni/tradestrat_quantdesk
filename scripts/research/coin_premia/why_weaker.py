# ruff: noqa: E501
"""Why `America` earned less in 2025 and 2026: does the score still rank the coins, and where did the money come from. Description."""

from __future__ import annotations

import numpy as np
import pandas as pd
import read as r
from crypto_signals import banded, book, load, nwt, returns, signals, sr, weights

SPAN = {"2021-24": ("2021-04-01", "2024-12-29"), "2025-26": ("2025-01-01", "2026-12-21")}


def main() -> None:
    P = load(r.PANEL, "2026-12-24")
    _, ok, vol, beta, _ = signals(P)
    R = returns(P)
    F = r.CFG["final"]["regions"]
    _, Z = r.reg.four(P, ok, "daily_full")
    T = {"both": (Z["us_premium"].fillna(0) + Z["us_share"].fillna(0)).where(Z["us_premium"].notna()), "premium": Z["us_premium"], "share": Z["us_share"]}
    p0 = P["fill_last"].where(P["close"].notna())
    for name, s in T.items():
        for k in (1, 5, 20):
            f = (p0.shift(-k) / p0 - 1).where(ok & s.notna())
            mkt = f.mean(axis=1)
            clean = f.sub(beta.mul(mkt, axis=0)) / vol                          # what the book is built to earn
            for what, y in (("raw", f), ("after market and volatility", clean)):
                ic = s.where(y.notna()).corrwith(y, axis=1, method="spearman")
                print(name, f"next {k} days, {what}:", {n: (round(float(ic.loc[a:e].mean()), 4), "t", round(nwt(ic.loc[a:e], k + 5), 1)) for n, (a, e) in SPAN.items()},
                      {str(y1): round(float(v), 3) for y1, v in ic.loc["2021-04":].groupby(ic.loc["2021-04":].index.year).mean().items()})
    s = T["both"]
    h = banded(r.scaled(weights(s, vol, beta, ok & s.notna()), P, R), ok, F["rate"], F["band"])
    b = book(h, P, R)
    m = R.where(ok).mean(axis=1)
    rng = np.random.default_rng(11)
    for n, (a, e) in SPAN.items():
        H, x, q = h.loc[a:e], b.net.loc[a:e], m.loc[a:e]
        g = H * R.loc[a:e].fillna(0)
        c = g.sum().sort_values()
        print(n, "net", round(sr(x), 2), "| long, short side % a year", round(g.where(H > 0, 0).sum(axis=1).mean() * 36500, 1), round(g.where(H < 0, 0).sum(axis=1).mean() * 36500, 1),
              "| Sharpe on days the mean coin rose, fell", round(sr(x[q > 0]), 2), round(sr(x[q <= 0]), 2), "| beta to the mean coin", round(x.cov(q) / q.var(), 3),
              "| net position mean", round(H.sum(axis=1).mean(), 3), "| five best coins, share of the gain", round(c[-5:].sum() / c.sum(), 2))
        # chance: slow random scores (as persistent as the real ones) for the same coins on the same days, same construction
        w = s.loc[pd.Timestamp(a) - pd.Timedelta(days=130) : e]
        ac = float(w.corrwith(w.shift(1), axis=1).mean())
        o, Q = ok.loc[w.index], {k: v.loc[w.index] for k, v in P.items()}
        got = []
        for _ in range(60):
            u = pd.DataFrame(rng.standard_normal(w.shape), w.index, w.columns).ewm(alpha=1 - ac).mean()
            fk = r.reg.z(u.where(w.notna()))
            hh = banded(r.scaled(weights(fk, vol.loc[w.index], beta.loc[w.index], o & fk.notna()), Q, R.loc[w.index]), o, F["rate"], F["band"])
            got.append(sr((hh * R.loc[w.index].fillna(0)).sum(axis=1).loc[a:e]))
        real = sr(b.price.loc[a:e])
        print(n, "price part alone", round(real, 2), "| random scores: mean", round(np.nanmean(got), 2), "deviation", round(np.nanstd(got), 2), "as good or better", round(float(np.mean(np.array(got) >= real)), 2))


if __name__ == "__main__":
    main()
