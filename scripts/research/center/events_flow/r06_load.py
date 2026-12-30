# ruff: noqa: E501
"""Open interest of options that ended at Deribit, by strike, 2020 to 2024. Request ef_deribit_expiries (approved 30 December 2026).

    python r06_load.py         -> $QUANTDESK_STORE/ext/ef_deribit_expiries/{BTC,ETH}.parquet, pages/, ledger.jsonl

NOT TO BE RUN: Deribit switched this method off (changelog of 27 November 2026); the one call of 30 December 2026 was refused.

Public interface, no key, one connection, 1.5 seconds between calls. Pages run backwards from 31 December 2024, 09:00 UTC, so nothing later can
come. Any answer but 200 ends the program; a second start goes on after the last page.
"""
import http.client
import json
import os
import time
import urllib.parse
from pathlib import Path

import pandas as pd

HOST, CALL = "www.deribit.com", "/api/v2/public/get_last_settlements_by_currency"
FIRST, LAST = pd.Timestamp("2020-01-01"), 1735635600000
D = Path(os.environ["QUANTDESK_STORE"]) / "ext/ef_deribit_expiries"


def main():
    (D / "pages").mkdir(parents=True, exist_ok=True)
    link = http.client.HTTPSConnection(HOST, timeout=60)
    for coin in ("BTC", "ETH"):
        n, token, oldest = 0, None, None
        while oldest is None or oldest >= FIRST.timestamp() * 1000:
            f = D / f"pages/{coin}_{n:04d}.json"
            if f.exists():
                r = json.loads(f.read_text())
            else:
                q = {"currency": coin, "type": "delivery", "count": 1000}
                q |= {"continuation": token} if token else {"search_start_timestamp": LAST}
                time.sleep(1.5)
                link.request("GET", CALL + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "python-http"})
                a = link.getresponse()
                raw = a.read()
                with open(D / "ledger.jsonl", "a") as g:
                    g.write(json.dumps({"coin": coin, "page": n, "status": a.status, "bytes": len(raw), "at": pd.Timestamp.now("UTC").isoformat()}) + "\n")
                if a.status != 200:
                    raise SystemExit(f"{coin} page {n}: status {a.status}, stopped: {raw[:200]!r}")
                r = json.loads(raw)["result"]
                f.write_text(json.dumps(r))
            s = r["settlements"]
            if not s or max(x["timestamp"] for x in s) > LAST:
                raise SystemExit(f"{coin} page {n}: empty, or later than asked")
            oldest, before, token = min(x["timestamp"] for x in s), token, r.get("continuation")
            n += 1
            if not token or token in ("none", before):
                break
        x = pd.DataFrame([y for k in range(n) for y in json.loads((D / f"pages/{coin}_{k:04d}.json").read_text())["settlements"]])
        x["time"] = pd.to_datetime(x["timestamp"], unit="ms")
        x.to_parquet(D / f"{coin}.parquet")
        print(coin, n, "pages", len(x), "rows", x["time"].min(), x["time"].max(), flush=True)


if __name__ == "__main__":
    main()
