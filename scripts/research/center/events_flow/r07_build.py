# ruff: noqa: E501
"""events_flow-r07, count only: one row per share and day with the prices BEFORE the closing auction, the official closing print and the bar that holds it.

No price after the print's own minute is read, no later opening, no return after the auction. 2022 and later is not opened.
Output: $QUANTDESK_STORE/nl_results/center/ef_r07/close.parquet (not for git). Run: python r07_build.py   (two processes)."""

import glob
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

from quantdesk.store import ticker_to_file

S = Path(os.environ["QUANTDESK_STORE"])
OUT = S / "nl_results/center/ef_r07"
LIM, FIRST = pd.Timestamp("2022-01-01"), pd.Timestamp("2017-01-01")
SEEN = {"1545": 945, "1550": 950, "1555": 955, "1557": 957, "1600": 960}      # last trade in a bar that has ENDED by that minute


def closes() -> pd.DataFrame:
    """Official closing print of the day: the largest `6` of any exchange, else the largest `M` (final rule of the data sheet)."""
    p = pd.concat([pd.read_parquet(f, columns=["label", "date", "t", "x", "p", "s", "c"], filters=[("side", "==", "c"), ("c", "in", ["6", "M"])])
                   for f in glob.glob(str(S / "ext/alpaca_auctions/raw/*.parquet"))], ignore_index=True)
    p["date"] = pd.to_datetime(p.date).astype("datetime64[ns]")
    assert p.date.max() < LIM
    p = p[p.p > 0]
    t = pd.to_datetime(p.t, utc=True, format="ISO8601").dt.tz_convert("America/New_York")
    p["cm"] = (t.dt.hour * 60 + t.dt.minute).astype("int16")
    p["six"] = p.c == "6"
    p = p.sort_values(["six", "s", "cm"], ascending=[False, False, True])
    # a second, different price among prints at least half as large: sign of a corrected or doubtful close
    top = p.drop_duplicates(["label", "date"])
    q = p.merge(top[["label", "date", "p", "s"]], on=["label", "date"], suffixes=("", "_top"))
    q = q[(q.s >= q.s_top / 2) & ((q.p / q.p_top - 1).abs() > 1e-3)].groupby(["label", "date"]).size().rename("rivals").reset_index()
    return top.drop(columns=["t", "six"]).rename(columns={"p": "auc", "s": "auc_size", "x": "ex", "c": "code"}).merge(q, on=["label", "date"], how="left").fillna({"rivals": 0})


def one(job):
    label, c = job
    folder = S / "ext/alpaca_minutes/bars" / ticker_to_file(label)
    files = [str(folder / f"{y}.parquet") for y in range(2017, 2022) if (folder / f"{y}.parquet").exists()]
    if not files:
        return None
    t = pc.field("ts")
    m = pc.add(pc.multiply(pc.hour(t), 60), pc.minute(t))
    b = ds.dataset(files).to_table(columns=["ts", "high", "low", "close", "volume", "vwap"], filter=(t < pc.scalar(LIM)) & (m >= 900) & (m < 1000)).to_pandas()
    if b.empty:
        return None
    assert b.ts.max() < LIM
    b = b.sort_values("ts")
    b["date"], b["m"] = b.ts.dt.normalize(), b.ts.dt.hour * 60 + b.ts.dt.minute
    r = c[["date"]].drop_duplicates().set_index("date")
    for k, v in SEEN.items():
        q = b[b.m < v].drop_duplicates("date", keep="last").set_index("date")
        r[f"p{k}"], r[f"age{k}"] = q.close, v - 1 - q.m
    q = b[b.m < 960].drop_duplicates("date", keep="last").set_index("date")
    r["vw1600"], r["lo1559"], r["hi1559"] = q.vwap, q.low, q.high
    w = b.merge(c[["date", "cm"]], on="date")
    w = w[(w.m == w.cm)].set_index("date")                                      # the print's own minute, nothing later
    r["b_lo"], r["b_hi"], r["b_vol"] = w.low, w.high, w.volume
    return r.reset_index().assign(label=label)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    c = closes()
    print("closing prints", len(c), c.groupby(["ex", "code"]).size().to_dict(), flush=True)
    by = {k: v for k, v in c.groupby("label")}
    jobs = list(by.items())[: int(sys.argv[1]) if len(sys.argv) > 1 else None]
    out = []
    with ProcessPoolExecutor(2) as pool:
        for i, x in enumerate(pool.map(one, jobs, chunksize=8)):
            if x is not None:
                out.append(x)
            if i % 200 == 0:
                print(i, len(jobs), flush=True)
    r = pd.concat(out, ignore_index=True).merge(c, on=["label", "date"])
    d = pd.read_parquet(S / "nl_results/center/ef_r01/day.parquet", columns=["date", "label", "d_close", "d_volume", "grp", "split_day", "early_close"])
    d = d.sort_values(["label", "date"])
    d["usd"] = d.d_close * d.d_volume
    d["adv"] = d.groupby("label").usd.transform(lambda v: v.rolling(20, min_periods=15).median().shift(1))
    px = pd.read_parquet(S / "ext/us_panel/close.parquet", filters=[("date", "<", LIM), ("date", ">=", pd.Timestamp("2016-06-01"))])
    px = px if px.index.name == "date" else px.set_index("date")
    sig = np.log(px.astype("float64")).diff().rolling(60, min_periods=40).std().shift(1).stack().rename("sig").rename_axis(["date", "label"]).reset_index()
    r = r.merge(d.drop(columns=["usd", "d_volume"]), on=["label", "date"], how="left").merge(sig, on=["label", "date"], how="left")
    r = r[r.date >= FIRST]
    f = r.select_dtypes("float64").columns.difference(["auc", "p1545", "p1600"])
    r[f] = r[f].astype("float32")
    r.to_parquet(OUT / ("close.parquet" if len(sys.argv) == 1 else "try.parquet"), index=False)
    print(len(r), r.date.min(), r.date.max(), r[["p1545", "p1600", "auc", "b_lo", "grp", "adv", "sig"]].notna().mean().round(4).to_dict())
