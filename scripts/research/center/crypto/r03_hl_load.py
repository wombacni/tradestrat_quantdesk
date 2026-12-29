# ruff: noqa: E501
"""Market state of Hyperliquid by the hour, request `cr_hl_state`: days before 1 January 2025 only.

    python r03_hl_load.py state <first day> <last day>     one file a month in ext/cr_hl_state/state
    python r03_hl_load.py book <YYYYMMDD> <hour>           half-spread and depth of one drawn hour, ext/cr_hl_state/book

A row "hour" H is the LAST state before H, so it is known at H; `*_h` are means or extremes over the sixty minutes before H, `funding_first`
is the rate shown in the first minute of that hour. Any refusal of the server stops the program.
"""

from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

BASE = "https://aws-public-blockchain.s3.us-east-2.amazonaws.com/"
OUT = Path(os.environ["QUANTDESK_STORE"]) / "ext/cr_hl_state"
LAST = pd.Timestamp("2024-12-31")
KEEP = ["time", "coin", "funding", "open_interest", "day_ntl_vlm", "premium", "oracle_px", "mark_px", "mid_px", "impact_bid_px", "impact_ask_px"]


def get(name: str) -> bytes:
    for n in range(6):
        try:
            with urllib.request.urlopen(BASE + name, timeout=120) as a:
                return a.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return b""
            raise
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            time.sleep(5 * (n + 1))
    raise SystemExit("no connection")


def hourly(d: pd.DataFrame) -> pd.DataFrame:
    d = d.sort_values(["coin", "time"])
    d["gap"] = d.impact_ask_px / d.impact_bid_px - 1
    d["basis"] = d.mid_px / d.oracle_px - 1
    d["hour"] = d.time.dt.floor("h") + pd.Timedelta(hours=1)
    g = d.groupby(["coin", "hour"], sort=False)
    last = g.tail(1).set_index(["coin", "hour"]).drop(columns=["gap", "basis"])
    past = g.agg(premium_h=("premium", "mean"), basis_h=("basis", "mean"), gap_h=("gap", "mean"), funding_first=("funding", "first"),
                 mark_low=("mark_px", "min"), mark_high=("mark_px", "max"), minutes=("mark_px", "count"))
    return last.join(past)


def state(a: str, b: str) -> None:
    days = pd.date_range(a, b)
    assert days[-1] <= LAST and days[0] >= pd.Timestamp("2023-05-20"), "closed years"
    (OUT / "state").mkdir(parents=True, exist_ok=True)
    seen = 0
    for m, part in days.to_series().groupby(days.to_period("M")):
        target = OUT / f"state/{m}.parquet"
        if target.exists():
            continue
        frames, log = [], []
        for d in part:
            raw = get(f"v1.1/hyperliquid/parquet/asset_ctxs/date={d:%Y-%m-%d}/data.parquet")
            seen += len(raw)
            if not raw:
                log.append({"day": f"{d:%Y-%m-%d}", "bytes": 0})
                continue
            t = pq.ParquetFile(io.BytesIO(raw)).read(columns=KEEP).to_pandas()
            t["time"] = pd.to_datetime(t.time, utc=True).dt.tz_localize(None).astype("datetime64[ms]")
            n, end = len(t), d + pd.Timedelta(days=1)
            out = int(((t.time < d) | (t.time >= end)).sum())
            t = t[(t.time >= d) & (t.time < end)].drop_duplicates(["time", "coin"])
            frames.append(hourly(t))
            log.append({"day": f"{d:%Y-%m-%d}", "bytes": len(raw), "rows": n, "outside_the_day": out, "twice": n - out - len(t),
                        "coins": int(t.coin.nunique()), "minutes": int(t.time.nunique())})
            time.sleep(0.3)
        x = pd.concat(frames).reset_index()
        assert not x.duplicated(["coin", "hour"]).any()
        x.to_parquet(target.with_suffix(".part"), compression="zstd")
        target.with_suffix(".part").rename(target)
        with open(OUT / "provenance.jsonl", "a") as f:
            f.writelines(json.dumps(r) + "\n" for r in log)
        print(m, len(x), "rows,", round(seen / 1e6), "MB read", flush=True)


def book(day: str, hour: str) -> None:
    assert pd.Timestamp(day) <= LAST, "closed years"
    (OUT / "book").mkdir(parents=True, exist_ok=True)
    pre = f"v1.1/hyperliquid/mainnet/market_data/{day}/{int(hour)}/l2Book/"
    names = re.findall(r"<Key>(.*?)</Key>", get(f"?list-type=2&prefix={pre}").decode())
    rows, seen = [], 0
    for k in names:
        raw = get(k)
        seen += len(raw)
        text = subprocess.run(["lz4", "-dc"], input=raw, capture_output=True, check=True).stdout
        got = []
        for line in text.splitlines()[::10]:
            z = json.loads(line)
            bid, ask = z["raw"]["data"]["levels"]
            if not bid or not ask:
                continue
            mid = (float(bid[0]["px"]) + float(ask[0]["px"])) / 2
            row = [(float(ask[0]["px"]) - float(bid[0]["px"])) / 2 / mid * 1e4]
            for usd in (2500, 6000, 20000):                                   # half the cost of buying and selling at once, in bp
                cost = 0.0
                for side in (bid, ask):
                    left, paid = float(usd), 0.0
                    for q in side:
                        p = float(q["px"])
                        take = min(left, p * float(q["sz"]))
                        paid += take * abs(p / mid - 1)
                        left -= take
                        if left <= 0:
                            break
                    cost += np.nan if left > 0 else paid / usd * 1e4
                row.append(cost / 2)
            got.append(row)
        if got:
            g = np.array(got)
            rows.append({"coin": Path(k).stem, "pictures": len(g), **dict(zip(("top", "usd2500", "usd6000", "usd20000"), np.nanmedian(g, 0), strict=True)),
                         "not_filled_2500": np.isnan(g[:, 1]).mean()})
        time.sleep(0.1)
    pd.DataFrame(rows).to_parquet(OUT / f"book/{day}_{int(hour):02d}.parquet")
    print(day, hour, len(rows), "coins,", round(seen / 1e6, 1), "MB")


if __name__ == "__main__":
    {"state": state, "book": book}[sys.argv[1]](*sys.argv[2:])
