# ruff: noqa: E501
"""Daily candles of Upbit (KRW) and Coinbase (USD) for the coins traded as perpetuals on Binance. Public data, no key.

Usage: python scripts/research/coin_premia/fetch_regions.py upbit|coinbase 2021-01-01 2025-01-01 [full]      (end exclusive)
With ``full`` the coins ever among the 60 most traded are fetched to a folder of their own; days from 2025 on need the frozen
plan with an entered read.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
DAY = pd.Timedelta(days=1)


def get(url: str) -> list:
    for k in range(6):
        try:
            q = urllib.request.Request(url, headers={"User-Agent": "research-script", "Accept": "application/json"})
            with urllib.request.urlopen(q, timeout=30) as r:
                out = json.load(r)
            time.sleep(0.45)                                      # three connections: below ten calls a second
            return out
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return []
        except OSError:
            pass
        time.sleep(1.5 * (k + 1))
    raise RuntimeError(url)


def upbit(coin: str, a: pd.Timestamp, b: pd.Timestamp) -> pd.DataFrame:
    rows, end = [], b
    while end > a:
        page = get(f"https://api.upbit.com/v1/candles/days?market=KRW-{urllib.parse.quote(coin)}&count=200&to={end:%Y-%m-%dT%H:%M:%S}Z")
        rows += [(x["candle_date_time_utc"], x["trade_price"], x["candle_acc_trade_price"]) for x in page]
        if len(page) < 200:
            break
        end = pd.Timestamp(page[-1]["candle_date_time_utc"])
    return pd.DataFrame(rows, columns=["day", "close", "money"])


def coinbase(coin: str, a: pd.Timestamp, b: pd.Timestamp) -> pd.DataFrame:
    rows, t = [], a
    while t < b:
        e = min(t + 299 * DAY, b - DAY)
        page = get(f"https://api.exchange.coinbase.com/products/{urllib.parse.quote(coin)}-USD/candles?granularity=86400"
                   f"&start={t:%Y-%m-%d}T00:00:00Z&end={e:%Y-%m-%d}T00:00:00Z")
        rows += [(pd.Timestamp(x[0], unit="s"), x[4], x[4] * x[5]) for x in page]
        t = e + DAY
    return pd.DataFrame(rows, columns=["day", "close", "money"])


def used_coins() -> list[str]:
    """Coins ever among the 60 largest by 30-day median volume (volumes of Binance only)."""
    q = pd.read_parquet(STORE / "nl_results/coin_neutral/panel/h00/quote.parquet")
    m = q.rolling(30, min_periods=30).median()
    top = (m >= 1e7) & (m.rank(axis=1, ascending=False) <= 65)
    return [re.sub(r"USDT.*$", "", n) for n in top.columns[top.any()]]


def main() -> None:
    where, a, b = sys.argv[1], pd.Timestamp(sys.argv[2]), pd.Timestamp(sys.argv[3])
    full = "full" in sys.argv
    if b > pd.Timestamp("2025-01-01"):
        from spot_raw import guard
        guard(str(b.date()))
    out = STORE / "ext" / (f"{where}_daily_full" if full else f"{where}_daily")
    out.mkdir(parents=True, exist_ok=True)
    names = pd.read_csv(STORE / "nl_results/crypto_base/dev/coins.csv").query("market=='um'").asset.astype(str)
    if full:
        names = used_coins()
    names = sorted({re.sub(r"^10+(?=[A-Z])", "", n) for n in names})
    fetch = {"upbit": upbit, "coinbase": coinbase}[where]

    def one(coin: str) -> tuple[str, int]:
        if full and (out / f"{coin}.parquet").exists():               # after a technical stop: files are written whole
            return coin, len(pd.read_parquet(out / f"{coin}.parquet"))
        d = fetch(coin, a, b)
        if d.empty:
            return coin, 0
        d.index = pd.to_datetime(d.pop("day")) + DAY               # labelled by the end of the day
        d = d[~d.index.duplicated()].sort_index().loc[a:b]
        d.astype(float).to_parquet(out / f"{coin}.parquet")
        return coin, len(d)

    with ThreadPoolExecutor(3) as pool:
        got = dict(pool.map(one, names))
    print(where, "asked", len(got), "found", sum(v > 0 for v in got.values()), "missing", [k for k, v in got.items() if not v][:60])
    with open(out / "provenance.jsonl", "a") as f:
        f.write(json.dumps({"source": where, "from": sys.argv[2], "to_exclusive": sys.argv[3], "coins": sum(v > 0 for v in got.values()),
                            "fetched": pd.Timestamp.now("UTC").isoformat()}) + "\n")


if __name__ == "__main__":
    main()
