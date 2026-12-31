"""Part A of the request `ma_pool_house`: fees that reached the pools of GMX version 2 by day and
market, 1 October 2023 to 31 December 2024, into the store.

One request at a time, half a second apart, stop at the first refusal. Every query carries a first
and a last second: rows of the period `total` have the time 0 and hold all years to today, so a
query without a first second would open 2025 and 2026.
"""

import json
import os
import time
import urllib.request
from pathlib import Path

import pandas as pd

URL = "https://gmx-io-628c7d7.dedicated.hyperindex.xyz/v1/graphql"
CHAIN = 42161
START, END = 1696118400, 1735689600  # 1 October 2023, 1 January 2025 (left out)
WANTED = {
    "CollectedFeesInfo": (
        "timestampGroup",
        "id address entityType feeUsdForPool feeUsdPerPoolValue borrowingFeeUsdForPool",
    ),
    "PositionFeesInfoWithPeriod": (
        "timestamp",
        "id totalBorrowingFeeUsd totalPositionFeeUsd totalPositionFeeUsdForPool"
        " totalLiquidationFeeUsd",
    ),
    "SwapFeesInfoWithPeriod": ("timestamp", "id totalFeeUsdForPool totalFeeReceiverUsd"),
}


def ask(entity, clock, fields, after):
    where = (
        f'chainId:{{_eq:{CHAIN}}}, period:{{_eq:"1d"}}, {clock}:{{_gte:{START}, _lt:{END}}}'
        f', id:{{_gt:"{after}"}}'
    )
    query = f"{{{entity}(where:{{{where}}}, order_by:{{id:asc}}, limit:1000){{{clock} {fields}}}}}"
    head = {"content-type": "application/json", "user-agent": "research-script"}
    request = urllib.request.Request(URL, json.dumps({"query": query}).encode(), head)
    with urllib.request.urlopen(request, timeout=90) as answer:  # an HTTP error stops the program
        body = json.load(answer)
    if body.get("errors"):
        raise SystemExit(f"refused or wrong: {str(body['errors'])[:300]}")
    time.sleep(0.5)
    return body["data"][entity]


def main():
    folder = Path(os.environ["QUANTDESK_STORE"]) / "ext/ma_pool_house"
    folder.mkdir(parents=True, exist_ok=True)
    for entity, (clock, fields) in WANTED.items():
        path = folder / f"{entity}.parquet"
        if path.exists():
            continue
        rows, after = [], ""
        while True:
            got = ask(entity, clock, fields, after)
            rows += got
            if len(got) < 1000:
                break
            after = got[-1]["id"]
        table = pd.DataFrame(rows).rename(columns={clock: "second"})
        assert table.second.between(START, END - 1).all() and not table.id.duplicated().any()
        for column in table:
            if "Usd" in column:
                table[column] = table[column].astype(float) / 1e30
        table.to_parquet(path, index=False)
        print(entity, len(table), "rows")


if __name__ == "__main__":
    main()
