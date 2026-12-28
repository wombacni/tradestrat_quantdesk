# ruff: noqa: E501
"""Two checks of `what_faded.py`: the coin list of the read (does it give the yearly figures printed on the result page), and the same parts from Kraken.

Days to 31 December 2024 only: files that run further are cut before anything is computed from them.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from what_faded import END, STORE, ic, line, load, reg, show, signals, z


def main() -> None:
    pd.set_option("display.width", 250, "display.max_columns", 40)
    P = load(STORE / "nl_results/coin_neutral/panel/h00", END)
    _, ok, vol, beta, _ = signals(P)
    p0 = P["fill_last"].where(P["close"].notna())
    keep = {}
    for name, where, folder in (("Coinbase, coin list of the read", "coinbase", "daily_full"), ("Kraken", "kraken", "daily")):
        gap, share = reg.region(where, P, folder)
        assert gap.index.max() <= pd.Timestamp(END)
        raw = {"price gap": gap.rolling(3, min_periods=3).mean(), "volume share": share.rolling(7, min_periods=7).mean() - share.shift(7).rolling(60, min_periods=40).mean()}
        Z = {k: z(v.where(ok).where(v.where(ok).notna().sum(axis=1) >= 20)) for k, v in raw.items()}
        Z["both"] = (Z["price gap"].fillna(0) + Z["volume share"].fillna(0)).where(Z["price gap"].notna())
        have = Z["both"].notna()
        f = (p0.shift(-5) / p0 - 1).where(ok & have)
        y = f.sub(beta.mul(f.mean(axis=1), axis=0)) / vol
        show(f"{name}, next 5 days", {k: line(ic(v, y), 5) for k, v in Z.items()})
        print("coins a day", have.sum(axis=1).loc["2021-04-01":].groupby(lambda d: d.year).mean().round(0).to_dict())
        keep[name] = Z
        wide = raw["price gap"].where(ok & have)
        print("width of the gap, bp, by year", ((wide.quantile(0.9, axis=1) - wide.quantile(0.1, axis=1)) * 1e4).loc["2021-04-01":].groupby(lambda d: d.year).median().round(1).to_dict())
    a, b = keep.values()
    print("rank correlation of the two exchanges' scores, by year:", {k: ic(a[k], b[k]).groupby(lambda d: d.year).mean().round(2).to_dict() for k in a})
    assert np.isfinite(p0.to_numpy()).any()


if __name__ == "__main__":
    main()
