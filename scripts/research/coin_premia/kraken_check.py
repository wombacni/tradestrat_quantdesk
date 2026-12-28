# ruff: noqa: E501
"""The unchanged rule of `America` with Kraken in place of Coinbase. Description only; settings `check_kraken`."""

from __future__ import annotations

import numpy as np
import pandas as pd
import read as r
from crypto_books import scaled
from crypto_signals import banded, book, load, nwt, returns, signals, sr, weights, z

SAME = {"XBT": "BTC", "XDG": "DOGE"}


def files() -> None:
    d = pd.read_parquet(r.STORE / "ext/crypto/clean/kraken_daily.parquet", columns=["bar_end", "coin", "pair", "close", "dollar_volume"])
    d = d[d.pair.str.endswith("USD")]
    out = r.STORE / "ext/kraken_daily"
    out.mkdir(exist_ok=True)
    for c, g in d.groupby("coin"):
        g = g.set_index(g.bar_end.dt.tz_localize(None))
        g = g[~g.index.duplicated()].sort_index()
        pd.DataFrame({"close": g.close, "money": g.dollar_volume}).to_parquet(out / f"{SAME.get(c, c)}.parquet")


def main() -> None:
    files()
    P = load(r.PANEL, "2026-12-24")
    _, ok, vol, beta, _ = signals(P)
    R = returns(P)
    F = r.CFG["final"]["regions"]
    T = pd.read_parquet(r.STORE / "nl_results/coin_neutral/books.parquet")
    nets = {}
    for where, folder in (("kraken", "daily"), ("coinbase", "daily_full")):
        gap, share = r.reg.region(where, P, folder)
        s = {"premium": gap.rolling(3, min_periods=3).mean(), "share": share.rolling(7, min_periods=7).mean() - share.shift(7).rolling(60, min_periods=40).mean()}
        s = {k: v.where(ok) for k, v in s.items()}
        s = {k: z(v.where(v.notna().sum(axis=1) >= r.CFG["regions"]["least_names"])) for k, v in s.items()}
        s["both"] = (s["premium"].fillna(0) + s["share"].fillna(0)).where(s["premium"].notna())
        for k, v in s.items():
            b = book(banded(scaled(weights(v, vol, beta, ok & v.notna()), P, R), ok, F["rate"], F["band"]), P, R)
            nets[where, k] = b.net
            for a, e in (("2021-04-01", "2024-12-29"), ("2025-01-01", "2026-12-21"), ("2021-04-01", "2026-12-21")):
                n = b.net.loc[a:e]
                print(where, k, a[:4], e[:4], "Sharpe", round(sr(n), 2), "t", round(nwt(n), 2), "gross", round(sr((b.price + b.funding).loc[a:e]), 2),
                      "coins", int(np.nan_to_num(v.notna().sum(axis=1).loc[a:e].mean())), "corr trend", round(n.corr(T.trend), 2),
                      {str(y): round(float(g.sum()), 3) for y, g in n.groupby(n.index.year)} if e[:4] == "2026" and a[:4] == "2021" else "")
    print("correlation of the two exchanges' books", round(nets["kraken", "both"].loc["2021-04-01":"2026-12-21"].corr(nets["coinbase", "both"]), 2))
    pd.DataFrame({f"{a}_{b}": v for (a, b), v in nets.items()}).to_parquet(r.STORE / "nl_results/coin_premia/full/kraken_check.parquet")


if __name__ == "__main__":
    main()
