# ruff: noqa: E501
"""Beside each other, description only: coin trend (its read: 0.81), American demand (its read: here) and the desk's two older books."""

from __future__ import annotations

import pandas as pd
import read as r


def line(name: str, x: pd.Series) -> None:
    eq = x.cumsum()
    print(f"{name}: Sharpe {r.sr(x):.2f} {r.interval(x)} t {r.nwt(x):.2f} a year {x.mean() * 365:.3f} vol {x.std() * 365**0.5:.3f} largest loss {(eq - eq.cummax()).min():.3f}",
          {str(y): round(float(g.sum()), 3) for y, g in x.groupby(x.index.year)})


def main() -> None:
    T = pd.read_parquet(r.STORE / "nl_results/coin_neutral/books.parquet").trend
    A = pd.read_parquet(r.STORE / "nl_results/coin_premia/full/kraken_check.parquet")
    M = pd.DataFrame({"trend": T, "America": A.coinbase_both, "Kraken": A.kraken_both}).loc["2021-04-01":"2026-12-21"].fillna(0)
    for a, e in (("2021-04-01", "2024-12-29"), ("2025-01-01", "2026-12-21"), ("2021-04-01", "2026-12-21")):
        X = M.loc[a:e]
        print(a, e, "correlation trend and America", round(X.trend.corr(X.America), 2), "by month", round(X.resample("ME").sum().corr().loc["trend", "America"], 2))
        line("  trend", X.trend)
        line("  America", X.America)
        line("  half and half", (X.trend + X.America) / 2)
        line("  trend half, Coinbase and Kraken a quarter each", X.trend / 2 + (X.America + X.Kraken) / 4)
    s = pd.read_parquet(r.STORE / "nl_results/coin_neutral/books.parquet").market
    for k in ("trend", "America"):
        print(k, "correlation with the mean coin, all days", round(M[k].corr(s), 2), "in the worst tenth of market months",
              round(float(M[k].resample("ME").sum()[lambda q: s.reindex(M.index).resample("ME").sum().rank(pct=True) <= 0.1].mean()), 4))


if __name__ == "__main__":
    main()
