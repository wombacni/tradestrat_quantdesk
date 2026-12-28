# ruff: noqa: E501
"""Deribit option trades near the money in the hours before 00:00 UTC. Public history, no key, about one call a second.

Usage: python scripts/research/coin_premia/fetch_options.py 2024-11-25 2024-12-31      (days whose end, 00:00 UTC, is priced; both included)
Days from 2025 on need the frozen plan `coin_options` with an entered read.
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
CFG = yaml.safe_load((ROOT / "config/research/coin_premia.yaml").read_text())["option_trades"]
OUT = Path(os.environ["QUANTDESK_STORE"]) / "ext/deribit_option_trades"
URL = "https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time"


def guard(end: str) -> None:
    if pd.Timestamp(end) < pd.Timestamp("2025-01-01"):
        return
    base = ROOT / "docs/research/next-level"
    frozen = any(x.startswith("coin_options,") for x in (base / "prereg/frozen.csv").read_text().splitlines())
    read = any(",coin_options,locked," in x for x in (base / "locked_reads.csv").read_text().splitlines())
    if not (frozen and read):
        raise SystemExit("option trades from 2025 on are locked: freeze the plan and enter the read first")


def get(cur: str, a: int, b: int) -> list[dict]:
    rows: list[dict] = []
    while a < b:
        for k in range(6):
            try:
                with urllib.request.urlopen(f"{URL}?currency={cur}&kind=option&start_timestamp={a}&end_timestamp={b - 1}&count=1000&sorting=asc", timeout=40) as r:
                    q = json.load(r)["result"]
                break
            except (urllib.error.HTTPError, OSError):
                time.sleep(15 * (k + 1))
        else:
            raise RuntimeError(f"{cur} {a}")
        time.sleep(0.8)
        t = q["trades"]
        rows += t
        if not q["has_more"] or not t:
            break
        a = max(x["timestamp"] for x in t) + 1
    return rows


def main() -> None:
    first, last = sys.argv[1:3]
    guard(last)
    OUT.mkdir(parents=True, exist_ok=True)
    for month, days in pd.Series(pd.date_range(first, last)).groupby(lambda i: str(pd.date_range(first, last)[i])[:7]):
        f = OUT / f"{month}_{days.iloc[0]:%d}_{days.iloc[-1]:%d}.parquet"
        if f.exists():
            continue
        rows = []
        for d in days:
            e = int(d.tz_localize("UTC").timestamp() * 1000)
            for cur, group in (("USDC", "small"), ("BTC", "large"), ("ETH", "large")):
                for x in get(cur, e - CFG["window_hours"][group] * 3_600_000, e):
                    p = x["instrument_name"].split("-")
                    coin = p[0].replace("_USDC", "")
                    if len(p) != 4 or coin not in CFG["groups"][group]:
                        continue
                    rows.append((d, coin, p[1], float(p[2].replace("d", ".")), p[3], x["iv"], x["direction"], x["index_price"], x["price"], x["amount"], "block_trade_id" in x))
        t = pd.DataFrame(rows, columns=["day", "coin", "expiry", "strike", "type", "iv", "side", "index", "price", "amount", "block"])
        t.to_parquet(f)
        print(month, len(t), t.groupby("coin").size().to_dict(), flush=True)
    with open(OUT / "provenance.jsonl", "a") as g:
        g.write(json.dumps({"source": URL, "from": first, "to": last, "fetched": pd.Timestamp.now("UTC").isoformat()}) + "\n")


if __name__ == "__main__":
    main()
