# ruff: noqa: E501
"""Deribit volatility index (DVOL), daily bars, Bitcoin and Ether. Few, slow calls.

Usage: python scripts/research/coin_premia/fetch_dvol.py 2021-03-24 2024-12-31
The end is explicit so that locked years are only fetched on purpose.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

URL = "https://www.deribit.com/api/v2/public/get_volatility_index_data"
DAY = 86_400_000


def main() -> None:
    start, end = (pd.Timestamp(x, tz="UTC") for x in sys.argv[1:3])
    out = Path(os.environ["QUANTDESK_STORE"]) / "ext" / "deribit_dvol"
    for coin in ("BTC", "ETH"):
        rows: list[list[float]] = []
        a, last = int(start.timestamp() * 1000), int(end.timestamp() * 1000)
        while a <= last:
            b = min(a + 700 * DAY, last)
            q = f"{URL}?currency={coin}&start_timestamp={a}&end_timestamp={b}&resolution=1D"
            with urllib.request.urlopen(q, timeout=30) as r:
                rows += json.load(r)["result"]["data"]
            a = b + DAY
            time.sleep(2)
        d = pd.DataFrame(rows, columns=["ms", "open", "high", "low", "close"]).drop_duplicates("ms")
        d.index = pd.to_datetime(d.pop("ms"), unit="ms")
        d = d.sort_index()
        d.to_parquet(out / f"{coin}_{start:%Y%m%d}_{end:%Y%m%d}.parquet")
        print(coin, len(d), d.index[0].date(), d.index[-1].date(), d.close.describe().round(1).to_dict())
    with open(out / "provenance.jsonl", "a") as f:
        f.write(json.dumps({"source": URL, "resolution": "1D", "from": str(start.date()), "to": str(end.date()),
                            "fetched": pd.Timestamp.now("UTC").isoformat(), "terms": "personal use"}) + "\n")


if __name__ == "__main__":
    main()
