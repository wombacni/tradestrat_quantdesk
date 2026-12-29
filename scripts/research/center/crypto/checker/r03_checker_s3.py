"""Checker: fetch a drawn day again from the open bucket and compare with the lead's table.

Reads the four columns needed, keeps nothing on disk. At most three days (argv).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
from pyarrow import fs

LOOK = Path(os.environ["QUANTDESK_STORE"]) / "ext/cr_hl_state/look"
KEY = "aws-public-blockchain/v1.1/hyperliquid/parquet/asset_ctxs/date={}/data.parquet"


def main() -> None:
    s3 = fs.S3FileSystem(anonymous=True, region="us-east-2")
    for day in sys.argv[1:4]:
        t = pq.read_table(KEY.format(day), filesystem=s3,
                          columns=["time", "coin", "funding", "day_ntl_vlm"]).to_pandas()
        t["time"] = pd.to_datetime(t.time)
        if t.time.dt.tz is not None:
            t["time"] = t.time.dt.tz_localize(None)
        t["funding"] = t.funding.astype(float)
        t["day_ntl_vlm"] = t.day_ntl_vlm.astype(float)
        t = t.sort_values(["coin", "time"])
        t["hour"] = t.time.dt.floor("h") + pd.Timedelta(hours=1)
        own = t.groupby(["coin", "hour"]).agg(own_rate=("funding", "last"),
                                              own_usd=("day_ntl_vlm", "last"),
                                              minute=("time", "max")).reset_index()
        his = pd.read_parquet(LOOK / f"hl_{day}.parquet")
        j = own.merge(his, on=["coin", "hour"], how="outer", indicator=True)
        b = j[j._merge == "both"]
        d_r = (b.own_rate - b.rate).abs()
        d_u = (b.own_usd - b.usd_day).abs()
        print(day, "raw rows", len(t), "own", len(own), "his", len(his), "both", len(b),
              "only one", int((j._merge != "both").sum()),
              "rate differs", int((d_r > 1e-10).sum()), "max", d_r.max(),
              "usd differs", int((d_u > 0.01).sum()), "max", round(d_u.max(), 2),
              "hours", own.hour.nunique(), "latest minute of last hour",
              str(own.minute.max()), "coins", own.coin.nunique())
        # rate shown at the start of the hour against the one before the next stamp
        first = t.groupby(["coin", "hour"]).funding.first()
        last = t.groupby(["coin", "hour"]).funding.last()
        print("   day sum, first against last minute, mean abs points a year:",
              round(float((first - last).groupby("coin").sum().abs().mean() * 36500), 3))


if __name__ == "__main__":
    main()
