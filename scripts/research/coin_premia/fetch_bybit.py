# ruff: noqa: E501
"""Bybit linear perpetuals: daily closes (00:00 UTC), dollar volume and funding, for the coins the archive of Binance holds.

Usage: python scripts/research/coin_premia/fetch_bybit.py 2021-01-01 2025-01-01
The end (exclusive) is explicit so that locked years are only fetched on purpose. Public market data, no key, slow calls.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

API = "https://api.bybit.com/v5/market"
DAY = 86_400_000
STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = STORE / "ext" / "bybit_perps"


def get(path: str) -> dict:
    for k in range(5):
        try:
            with urllib.request.urlopen(f"{API}/{path}", timeout=30) as r:
                out = json.load(r)
            if out["retCode"] == 0:
                time.sleep(0.15)
                return out["result"]
            if out["retCode"] == 10001:          # no such symbol
                return {"list": []}
        except OSError:
            pass
        time.sleep(3 * (k + 1))
    raise RuntimeError(path)


def coin(job: tuple[str, int, int]) -> tuple[str, int, int]:
    name, a, b = job
    symbol = "SHIB1000USDT" if name == "1000SHIBUSDT" else name
    bars: list[list[str]] = []
    t = a
    while t < b:
        e = min(t + 999 * DAY, b - DAY)
        bars += get(f"kline?category=linear&symbol={symbol}&interval=D&start={t}&end={e}&limit=1000")["list"]
        t = e + DAY
    if not bars:
        return name, 0, 0
    d = pd.DataFrame(bars, columns=["ms", "open", "high", "low", "close", "volume", "turnover"]).astype(float)
    d.index = pd.to_datetime(d.pop("ms"), unit="ms") + pd.Timedelta(days=1)          # labelled by the end of the bar
    d = d[~d.index.duplicated()].sort_index()
    first = int(d.index[0].timestamp() * 1000) - DAY
    rates: list[tuple[int, float]] = []
    e = min(b - 1, int(d.index[-1].timestamp() * 1000))
    while e > first:                                                                  # newest first, 200 a call
        page = get(f"funding/history?category=linear&symbol={symbol}&startTime={first}&endTime={e}&limit=200")["list"]
        if not page:
            break
        rates += [(int(x["fundingRateTimestamp"]), float(x["fundingRate"])) for x in page]
        e = min(x[0] for x in rates[-len(page):]) - 1
    f = pd.DataFrame(rates, columns=["ms", "rate"]).drop_duplicates("ms")
    f.index = pd.to_datetime(f.pop("ms"), unit="ms")
    d[["close", "turnover"]].to_parquet(OUT / f"{name}_day.parquet")
    f.sort_index().to_parquet(OUT / f"{name}_funding.parquet")
    return name, len(d), len(f)


def main() -> None:
    a, b = (int(pd.Timestamp(x, tz="UTC").timestamp() * 1000) for x in sys.argv[1:3])
    names = pd.read_csv(STORE / "nl_results/crypto_base/dev/coins.csv").query("market=='um'").symbol.unique().tolist()
    todo = [(n, a, b) for n in names if not (OUT / f"{n}_funding.parquet").exists()]
    with ThreadPoolExecutor(16) as pool:
        for i, (n, k, m) in enumerate(pool.map(coin, todo)):
            if i % 25 == 0 or not k:
                print(i, n, k, m, flush=True)
    with open(OUT / "provenance.jsonl", "a") as f:
        f.write(json.dumps({"source": API, "from": sys.argv[1], "to_exclusive": sys.argv[2], "coins_asked": len(todo),
                            "fetched": pd.Timestamp.now("UTC").isoformat()}) + "\n")


if __name__ == "__main__":
    main()
