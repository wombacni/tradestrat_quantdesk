"""Step 2 of the request `ma_gmx_accounts`: all position changes, month by month, into the store.

One request at a time, half a second apart, stop at the first refusal; a second start goes on with
the first month that is missing. An address becomes a number by a keyed hash at once and is never
written; the key lies in the store, so that later months get the same numbers. Accounts looked at
in step 1 (addresses 0x30 to 0x37) are left out. Months from 2025 on were opened on the
head's order of 29 December 2026 (journal of masters, line 22, commit 569e5d25).
"""

import hashlib
import hmac
import json
import os
import secrets
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

URL = "https://gmx-io-628c7d7.dedicated.hyperindex.xyz/v1/graphql"
CHAIN = 42161
FIRST, LAST = "2023-08", "2026-11"
FIELDS = (
    "id account block timestamp market isLong type sizeDeltaUsd sizeInUsd "
    "executionPrice sizeDeltaInTokens"
)
SEEN = tuple(f"0x3{n}" for n in range(8))


def ask(query):
    head = {"content-type": "application/json", "user-agent": "research-script"}
    request = urllib.request.Request(URL, json.dumps({"query": query}).encode(), head)
    with urllib.request.urlopen(request, timeout=90) as answer:  # an HTTP error stops the program
        body = json.load(answer)
    if body.get("errors"):
        raise SystemExit(f"refused or wrong: {str(body['errors'])[:300]}")
    time.sleep(0.5)
    return body["data"]["PositionChange"]


def key(folder):
    path = folder / "key"
    if not path.exists():
        path.touch(mode=0o600)
        path.write_text(secrets.token_hex(32))
    return bytes.fromhex(path.read_text())


def month_rows(month):
    start = int(month.start_time.timestamp())
    end = int((month + 1).start_time.timestamp())
    rows, last = [], None
    while True:
        after = ""
        if last:
            t, i = last["timestamp"], last["id"]
            after = (
                f', _or:[{{timestamp:{{_gt:{t}}}}}, {{timestamp:{{_eq:{t}}}, id:{{_gt:"{i}"}}}}]'
            )
        where = f"{{chainId:{{_eq:{CHAIN}}}, timestamp:{{_gte:{start}, _lt:{end}}}{after}}}"
        order = "[{timestamp:asc},{id:asc}]"
        got = ask(f"{{PositionChange(where:{where}, order_by:{order}, limit:1000){{{FIELDS}}}}}")
        rows += got
        if len(got) < 1000:
            return pd.DataFrame(rows)
        last = got[-1]


def main():
    folder = Path(os.environ["QUANTDESK_STORE"]) / "ext/ma_gmx_accounts"
    folder.mkdir(parents=True, exist_ok=True)
    secret = key(folder)
    for month in pd.period_range(FIRST, LAST, freq="M"):
        path = folder / f"changes_{month}.parquet"
        if path.exists():
            continue
        raw = month_rows(month)
        sent = len(raw)
        twice = int(raw.id.duplicated().sum())
        low = raw.account.str.lower()
        raw = raw[~low.str.startswith(SEEN)].copy()
        names = {
            a: int(hmac.new(secret, a.encode(), hashlib.sha256).hexdigest()[:15], 16)
            for a in low[raw.index].unique()
        }
        raw["account"] = low[raw.index].map(names)
        for column in ("sizeDeltaUsd", "sizeInUsd"):
            raw[column] = raw[column].astype(float) / 1e30
        for column in ("executionPrice", "sizeDeltaInTokens"):
            raw[column] = raw[column].astype(float)
        raw["market"] = raw.market.str.lower()
        raw = raw.drop(columns="id").drop_duplicates() if twice else raw.drop(columns="id")
        part = path.with_suffix(".part")
        raw.to_parquet(part, index=False)
        part.rename(path)
        print(month, "sent", sent, "kept", len(raw), "sent twice", twice, flush=True)


if __name__ == "__main__":
    sys.exit(main())
