# ruff: noqa: E501
"""Yardsticks of `ef_results_fall_short`: opens from 10:01 on and the official close of every stock of step 1 on the days of the cases, and of SPY.
One small table in the store (`yard.parquet`). No signal is formed here."""

import sys
import time
from concurrent.futures import ProcessPoolExecutor

import fall_common as f
import numpy as np
import pandas as pd

M0, M1 = f.CFG["ladder"]["seen_bar"], f.CFG["order"]["live"][1]


def one(job):
    t, days = job
    try:
        b = f.minutes(t, days, ("open", "close", "volume", "vwap"))
    except (ValueError, FileNotFoundError):
        return None
    try:
        close, src = f.official(t).reindex(days), "daily"
    except FileNotFoundError:
        close, src = pd.Series(np.nan, index=days), "auction bar"
    rows = []
    for d, g in b.groupby("date"):
        reg = g[(g.m >= 0) & (g.m < 390)]
        r = {"date": d, "t": t, "close": close.get(d, np.nan), "src": src, "last": reg.close.iloc[-1] if len(reg) else np.nan}
        if not np.isfinite(r["close"]):
            r["close"], r["src"] = (f.auction_bar(g), "auction bar") if t != "SPY" else (r["last"], "last bar")
        for m in range(M0, M1 + 1):
            r[f"o{m}"] = f.open_at(reg, m)
        rows.append(r)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    c = pd.read_parquet(f.OUT / "cases.parquet", columns=["date", "t"])
    d = f.old_rows([])
    d = d[d.date.isin(c.date)]
    jobs = [(t, pd.DatetimeIndex(sorted(g.date))) for t, g in d.groupby("t")] + [("SPY", pd.DatetimeIndex(sorted(c.date.unique())))]
    if len(sys.argv) > 1:
        jobs = jobs[: int(sys.argv[1])] + jobs[-1:]
    print("names", len(jobs), "stock-days", len(d), flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(2) as ex:
        out = [x for x in ex.map(one, jobs, chunksize=8) if x is not None]
    y = pd.concat(out, ignore_index=True).merge(d[["date", "t", "grp"]], on=["date", "t"], how="left")
    assert y.date.max() <= f.END
    print("rows", len(y), "without a bar", len(d) - y.grp.notna().sum(), "source of the close", y.src.value_counts().to_dict(), "seconds", round(time.time() - t0))
    if len(sys.argv) == 1:
        y.to_parquet(f.OUT / "yard.parquet")
