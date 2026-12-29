"""Load step 1 of the request `ma_gmx_accounts`: a fixed share of all accounts, before 2026.

`daily` (step 1): 1 in 256 of the accounts, day rows. `changes` (step 1b): 1 in 32, every change of
a position with market, side and size, and the liquidations.

One request at a time, half a second apart, stop at the first refusal. Addresses become running
numbers in memory; the key between them is never written. Output goes to the folder given on the
command line, outside the repository: no row may enter it (condition of the head).
"""

import json
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

URL = "https://gmx-io-628c7d7.dedicated.hyperindex.xyz/v1/graphql"
END = 1767225600  # 1 January 2026, 00:00 UTC
CHAIN = 42161
# digits only, so the spelling of the address does not matter; these accounts count as seen
STEPS = {
    "daily": (
        ("0x37", "0x38"),
        ("AccountStat", "dayTimestamp", ', period:{_neq:"total"}'),
        ("PositionChange", "timestamp", ""),
    ),
    "changes": (
        ("0x30", "0x38"),
        ("PositionChange", "timestamp", ""),
        ("TradeAction", "timestamp", ', orderType:{_eq:7}, eventName:{_eq:"OrderExecuted"}'),
    ),
}
FIELDS = {
    "AccountStat": "id account dayTimestamp period closedCount wins losses volume "
    "realizedPnl realizedFees realizedPriceImpact realizedSwapFees "
    "positiveFundingFeesUsd maxCapital totalPositionCount",
    "PositionChange": "id account timestamp market isLong type sizeDeltaUsd sizeInUsd",
    "TradeAction": "id account timestamp marketAddress isLong sizeDeltaUsd",
}


def ask(query):
    head = {"content-type": "application/json", "user-agent": "research-script"}
    request = urllib.request.Request(URL, json.dumps({"query": query}).encode(), head)
    with urllib.request.urlopen(request, timeout=90) as answer:  # an HTTP error stops the program
        body = json.load(answer)
    if body.get("errors"):
        raise SystemExit(f"refused or wrong: {str(body['errors'])[:400]}")
    time.sleep(0.5)
    return body["data"]


def pages(entity, clock, extra, low, high, most=400):
    last, rows, size = "", [], 0
    for _ in range(most):
        where = (
            f'{{chainId:{{_eq:{CHAIN}}}, account:{{_gte:"{low}", _lt:"{high}"}}, '
            f"{clock}:{{_lt:{END}}}, "
            f'id:{{_gt:"{last}"}}{extra}}}'
        )
        call = f"{entity}(where:{where}, order_by:{{id:asc}}, limit:1000)"
        got = ask(f"{{{call}{{{FIELDS[entity]}}}}}")[entity]
        size += len(json.dumps(got))
        rows += got
        if len(got) < 1000:
            return rows, size
        last = got[-1]["id"]
        if size > 50_000_000:
            raise SystemExit("more than the approved size")
    raise SystemExit("more pages than planned")


def main(step, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (low, high), *parts = STEPS[step]
    numbers = {}
    for entity, clock, extra in parts:
        rows, size = pages(entity, clock, extra, low, high)
        table = pd.DataFrame(rows)
        table["account"] = [numbers.setdefault(a.lower(), len(numbers)) for a in table["account"]]
        table = table.drop(columns="id")
        table.to_parquet(folder / f"{entity}.parquet")
        many = table["account"].nunique()
        print(entity, len(table), "rows", many, "accounts", round(size / 1e6, 1), "MB as sent")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
