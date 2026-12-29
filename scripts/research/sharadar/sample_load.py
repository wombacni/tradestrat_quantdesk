# ruff: noqa: E501
"""Free sample of Sharadar into the local store: whole lists of securities and S&P 500 members, and
five years of every table for the 30 Dow Jones companies. No account; the key is the vendor's own
published sample key. Only sizes are printed: by the licence no table goes to a hosted AI service.

    QUANTDESK_STORE=... python scripts/research/sharadar/sample_load.py
"""
import hashlib
import json
import os
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

API = "https://api.sharadar.com/v1.0/data/"
KEY = "test-api-key"  # printed on sharadar.com/docs/auth for everybody
DOW = ("AAPL AMGN AMZN AXP BA CAT CRM CSCO CVX DIS GOOGL GS HD HON IBM JNJ JPM KO MCD MMM MRK "
       "MSFT NKE NVDA PG SHW TRV UNH V WMT").split()
WHOLE = {"tickers": "", "sp500": "&from=1957-01-01", "descriptions": ""}
TABLES = ("stocks", "actions", "daily", "fundamentals", "insiders", "events")
FROM = "2021-12-29"
OUT = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar_sample"


def get(name: str, query: str, log: list) -> None:
    path = OUT / "raw" / f"{name}.csv"
    if path.exists():
        return
    url = f"{API}{name.split('_')[0]}?format=csv&limit=100000{query}"
    ask = urllib.request.Request(url, headers={"User-Agent": "research-script/1.0",
                                               "x-api-key": KEY})
    with urllib.request.urlopen(ask, timeout=90) as r:
        body = r.read()
    path.write_bytes(body)
    rows = body.count(b"\n") - 1
    log.append({"file": path.name, "query": query, "rows": rows, "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
                "at": datetime.now(UTC).isoformat(timespec="seconds")})
    print(f"{path.name}: {rows} rows, {len(body) / 1e6:.1f} MB")
    time.sleep(1)


def main() -> None:
    (OUT / "raw").mkdir(parents=True, exist_ok=True)
    log: list = []
    try:
        for name, query in WHOLE.items():
            get(name, query, log)
        for name in TABLES:
            get(name, f"&from={FROM}&ticker={','.join(DOW)}", log)
        get("funds", f"&from={FROM}&ticker=SPY", log)
    finally:
        with open(OUT / "provenance.jsonl", "a") as f:
            f.writelines(json.dumps(x) + "\n" for x in log)


if __name__ == "__main__":
    main()
