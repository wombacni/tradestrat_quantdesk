# ruff: noqa: E501
"""Hyperliquid perpetuals: daily closes (00:00 UTC), dollar volume, hourly funding. Public data, no key, below the rate limit.

Usage: python scripts/research/coin_premia/fetch_hyperliquid.py 2023-05-12 2025-01-01      (end exclusive)
Funding only for coins that also trade on Binance and whose best 30-day median volume reached the least of the settings.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
CFG = yaml.safe_load((ROOT / "config/research/coin_premia.yaml").read_text())["venues"]
STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = STORE / "ext" / "hyperliquid_perps"
HOUR = 3_600_000


def post(body: dict, weight: int) -> list:
    for k in range(8):
        try:
            q = urllib.request.Request("https://api.hyperliquid.xyz/info", json.dumps(body).encode(), {"Content-Type": "application/json"})
            with urllib.request.urlopen(q, timeout=30) as r:
                out = json.load(r)
            time.sleep(weight / 18)                      # 1,080 of the 1,200 units a minute
            return out
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
        except OSError:
            pass
        time.sleep(10 * (k + 1))
    raise RuntimeError(str(body))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    a, b = (int(pd.Timestamp(x, tz="UTC").timestamp() * 1000) for x in sys.argv[1:3])
    bn = set(pd.read_csv(STORE / "nl_results/crypto_base/dev/coins.csv").query("market=='um'").symbol)
    todo = []
    for x in post({"type": "meta"}, 20)["universe"]:
        n = x["name"]
        sym = f"1000{n[1:]}USDT" if n[0] == "k" else f"{n}USDT"
        if sym not in bn:
            continue
        c = post({"type": "candleSnapshot", "req": {"coin": n, "interval": "1d", "startTime": a, "endTime": b - 1}}, 25)
        c = [k for k in c if a <= k["t"] < b]
        if not c:
            continue
        d = pd.DataFrame({"close": [float(k["c"]) for k in c], "turnover": [float(k["v"]) * float(k["c"]) for k in c]},
                         index=pd.to_datetime([k["t"] for k in c], unit="ms") + pd.Timedelta(days=1))
        d.to_parquet(OUT / f"{sym}_day.parquet")
        if d.turnover.rolling(30).median().max() >= CFG["universe"]["least_usd_day"]:
            todo.append((n, sym, int(d.index[0].timestamp() * 1000)))
    print("coins with enough volume", len(todo), [t[1] for t in todo], flush=True)
    for n, sym, first in todo:
        if (OUT / f"{sym}_funding.parquet").exists():
            continue
        rows, t = [], max(a, first - 24 * HOUR)
        while t < b:
            page = post({"type": "fundingHistory", "coin": n, "startTime": t, "endTime": min(t + 500 * HOUR, b) - 1}, 45)
            rows += [(r["time"], float(r["fundingRate"])) for r in page]
            t += 500 * HOUR
        f = pd.DataFrame(rows, columns=["ms", "rate"]).drop_duplicates("ms")
        f.index = pd.to_datetime(f.pop("ms"), unit="ms")
        f.sort_index().to_parquet(OUT / f"{sym}_funding.parquet")
        print(sym, len(f), flush=True)
    with open(OUT / "provenance.jsonl", "a") as g:
        g.write(json.dumps({"source": "api.hyperliquid.xyz/info", "from": sys.argv[1], "to_exclusive": sys.argv[2],
                            "coins": len(todo), "fetched": pd.Timestamp.now("UTC").isoformat()}) + "\n")


if __name__ == "__main__":
    main()
