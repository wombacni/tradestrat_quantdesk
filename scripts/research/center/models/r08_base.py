# ruff: noqa: E501
"""models-r08: the bought fund prices as wide tables, days to 31 December 2021 only. Prints statistics, no table of the vendor.

    QUANTDESK_STORE=... python scripts/research/center/models/r08_base.py        # builds, prints the first count
Writes $QUANTDESK_STORE/nl_results/center/ml_funds_wide/{base,lines}.parquet (never in git).
"""
from __future__ import annotations

import datetime as dt
import os
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

LAST = dt.date(2021, 12, 31)                      # nothing later is read off the disk into the table
S = Path(os.environ["QUANTDESK_STORE"])
RAW, OUT = S / "ext/sharadar/clean", S / "nl_results/center/ml_funds_wide"


def lines() -> pd.DataFrame:
    """One row a line of category ETF. `last` later than LAST is cut to LAST: a later ending is not known here."""
    t = pd.read_parquet(RAW / "tickers.parquet", columns=["table", "permaticker", "ticker", "name", "category", "exchange", "firstpricedate", "lastpricedate"])
    t = t[(t.table == "funds") & t.category.isin(["ETF", "ETN", "ETMF"])]
    t = t[pd.to_datetime(t.firstpricedate) <= pd.Timestamp(LAST)].drop(columns="table")
    t["first"], t["last"] = pd.to_datetime(t.firstpricedate), pd.to_datetime(t.lastpricedate)
    t["ended"] = t["last"] < pd.Timestamp(LAST)
    t.loc[~t.ended, "last"] = pd.Timestamp(LAST)
    return t.drop(columns=["firstpricedate", "lastpricedate"]).reset_index(drop=True)


def base(names: set[str]) -> pd.DataFrame:
    x = pq.read_table(RAW / "funds.parquet", columns=["ticker", "date", "open", "high", "low", "close", "volume", "closeadj", "closeunadj"],
                      filters=[("date", "<=", LAST), ("ticker", "in", sorted(names))]).to_pandas()
    x["date"] = pd.to_datetime(x["date"])
    assert x["date"].max() <= pd.Timestamp(LAST)
    return x.sort_values(["ticker", "date"], ignore_index=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    li = lines()
    x = base(set(li.ticker))
    li.to_parquet(OUT / "lines.parquet")
    x.to_parquet(OUT / "base.parquet")
    print("lines", len(li), li.groupby(["category", "ended"]).size().to_dict(), "permaticker twice", int(li.permaticker.duplicated().sum()), "ticker twice", int(li.ticker.duplicated().sum()))
    print("days", len(x), x["date"].min().date(), x["date"].max().date(), "lines with days", x.ticker.nunique())
    g = x.groupby("ticker")["date"].agg(["min", "max", "size"]).join(li.set_index("ticker")[["first", "last"]])
    print("first day differs from list", int((g["min"] != g["first"]).sum()), "last day differs", int((g["max"] != g["last"]).sum()))
    cal = pd.Index(sorted(x["date"].unique()))
    want = cal.searchsorted(g["max"]) - cal.searchsorted(g["min"]) + 1
    print("sessions", len(cal), "lines with a hole", int((want != g["size"]).sum()), "days missing inside", int((want - g["size"]).sum()))
    x["y"] = x["date"].dt.year
    print(x.groupby("y").agg(lines=("ticker", "nunique"), first=("date", "min"), last=("date", "max"), novol=("volume", lambda v: round(float((v <= 0).mean()), 3)), nonpos=("close", lambda v: int((v <= 0).sum()))).to_string())
