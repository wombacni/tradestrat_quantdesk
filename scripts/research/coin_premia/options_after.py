# ruff: noqa: E501
"""After the read of `coin_options`, description: volatility sold against volatility that came, by plain arithmetic, and single days."""

from __future__ import annotations

import numpy as np
import pandas as pd
import read as r
from options_read import C, quotes


def main() -> None:
    a, e = "2025-01-01", "2026-12-24"
    px = pd.read_parquet(r.PANEL / "close.parquet").loc[a:e]
    for c, q in quotes(e).items():
        x = np.log(px[f"{c}USDT"]).diff()
        came = (x**2).rolling(30).mean().mul(365).pow(0.5).shift(-30)
        g = ((q.bid - came) * 100).dropna()
        v = ((q.bid**2 - came**2) / (2 * q.bid) * 100).dropna()               # what a variance seller keeps, in points
        print(c, "sold", round(float((q.bid.reindex(g.index) * 100).mean()), 1), "came", round(float((came.reindex(g.index) * 100).mean()), 1), "| gap mean", round(g.mean(), 1), "median", round(g.median(), 1),
              "share above zero", round(float((g > 0).mean()), 2), "| as variance", round(v.mean(), 1), {int(y): round(float(k), 1) for y, k in g.groupby(g.index.year).mean().items()}, "days", len(g))
    n = pd.read_parquet(r.STORE / "nl_results/coin_options/options.parquet")
    for k in C["groups"]:
        s = n[k].sort_values()
        print(k, "worst days", {str(d.date()): round(float(v / n[k].std()), 1) for d, v in s[:4].items()}, "Sharpe without the worst day", round(r.sr(n[k].drop(s.index[0])), 2), "without 10 and 11 Oct 2025",
              round(r.sr(n[k].drop(pd.date_range("2025-10-10", "2025-10-12"), errors="ignore")), 2))


if __name__ == "__main__":
    main()
