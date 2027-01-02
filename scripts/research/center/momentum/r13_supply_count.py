# ruff: noqa: E501, UP031
"""momentum-r13: does the supply of the many coins grow, and how many separate bets are they?

Supply growth over a year of coins with a Binance perpetual (Coin Metrics, to 31 December 2024), and the
share of the weekly moves against Bitcoin that all coins have in common. No mean move is printed.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(os.environ["QUANTDESK_STORE"]) / "ext/cr_coinmetrics"


def main() -> None:
    names = pd.read_csv(ROOT / "ticker_map.csv")
    column = next(c for c in names.columns if c in ("asset", "cm_asset", "cm"))
    keep = set(names[column].dropna()) | {"btc"}
    cols = ["asset", "day", "CapMrktEstUSD", "PriceUSD"]
    d = pd.read_parquet(ROOT / "daily.parquet", columns=cols)
    d = d[d.asset.isin(keep)].rename(columns={"day": "time"})
    d["time"] = pd.to_datetime(d.time).dt.tz_localize(None).dt.normalize()
    d = d[(d.time >= "2020-12-01") & (d.time <= "2024-12-31")]
    cap = d.pivot_table(index="time", columns="asset", values="CapMrktEstUSD")
    price = d.pivot_table(index="time", columns="asset", values="PriceUSD")
    supply = (cap.where(cap > 0) / price.where(price > 0)).astype(float)
    print("supply growth over the year, coins with a perpetual and a value at both ends")
    for year in range(2021, 2025):
        a = supply[supply.index <= f"{year - 1}-12-31"].iloc[-1]
        b = supply[supply.index <= f"{year}-12-31"].iloc[-1]
        g = (b / a - 1).dropna()
        btc = g.pop("btc")
        q = g.quantile([0.25, 0.5, 0.75])
        print(
            f"{year}: {len(g)} coins; quarter {q[0.25]:.1%}, middle {q[0.5]:.1%}, "
            f"three quarters {q[0.75]:.1%}; over 10%: {(g > 0.1).mean():.0%}, "
            f"over 25%: {(g > 0.25).mean():.0%}, no change: {(g.abs() < 0.001).mean():.0%}; "
            f"Bitcoin {btc:.1%}"
        )
    week = np.log(price.where(price > 0).astype(float)).resample("W").last().diff()
    gap = week.drop(columns="btc").sub(week["btc"], axis=0).clip(-1, 1)
    print("\nweekly moves against Bitcoin, mean of each coin and year taken out")
    for year in range(2021, 2025):
        x = gap[gap.index.year == year].dropna(axis=1)
        x = x - x.mean()
        c = np.corrcoef(x.to_numpy().T)
        rho = (c.sum() - len(c)) / (len(c) * (len(c) - 1))
        bets = len(c) / (1 + (len(c) - 1) * rho)
        swing = x.mean(axis=1).std() * np.sqrt(52)
        print(
            f"{year}: {len(c)} coins, mean link {rho:.2f}, worth {bets:.1f} separate coins; "
            f"swing of the equal basket against Bitcoin {swing:.0%} a year"
        )


if __name__ == "__main__":
    main()
