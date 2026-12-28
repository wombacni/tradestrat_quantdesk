# ruff: noqa: E501
"""Did American volume leave Coinbase? Coinbase dollar volume over that of the Binance perpetual, scored coins, to 31 December 2024. Volumes only."""

from __future__ import annotations

import re

import pandas as pd
from what_faded import END, STORE, load, signals


def main() -> None:
    P = load(STORE / "nl_results/coin_neutral/panel/h00", END)
    _, ok, _, _, _ = signals(P)
    usd = {}
    for n in P["close"].columns:
        f = STORE / "ext/coinbase_daily" / f"{re.sub(r'^(1M|10+)', '', re.sub(r'USDT.*$', '', n))}.parquet"
        if f.exists():
            usd[n] = pd.read_parquet(f, columns=["money"]).money
    u = pd.DataFrame(usd).reindex(index=ok.index, columns=ok.columns).where(ok)
    q = P["quote"].where(u.notna())
    big = ["BTCUSDT", "ETHUSDT"]
    rest = [c for c in u.columns if c not in big]
    t = pd.DataFrame({"Bitcoin": u.BTCUSDT / q.BTCUSDT, "Ether": u.ETHUSDT / q.ETHUSDT, "other coins, sum over sum": u[rest].sum(axis=1) / q[rest].sum(axis=1), "median other coin": (u[rest] / q[rest]).median(axis=1),
                      "median other coin, million dollars a day at Coinbase": u[rest].median(axis=1) / 1e6})
    print(t.loc["2021-04-01":].resample("2QS").median().round(3).to_string())


if __name__ == "__main__":
    main()
