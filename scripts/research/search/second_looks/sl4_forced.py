# ruff: noqa: E501
"""SL4, HO11 d: stocks sold by 13F managers who had to sell across the board (24 quarters)."""

import gc
import sys

import numpy as np
import pandas as pd
import sl

sys.path.insert(0, str(sl.SEARCH / "holdings"))
import hlib as h  # noqa: E402
from s03_screens import top  # noqa: E402

h.log = lambda idea, variant, period, figure: sl.log(idea, variant, period, figure)
KEEP = ["mgr", "sec", "shares", "value", "flag"]


def reports(q, day):
    """Books of quarter q as public at the end of day (hlib.book, without its cache)."""
    n = (day - pd.Timestamp("1970-01-01")).days
    parts = []
    for f in sorted((h.OUT / "q13" / f"{q:%Y%m%d}").glob("*.parquet")):
        parts.append(pd.read_parquet(f, filters=[("day", "<=", n)]))
    d = pd.concat(parts, ignore_index=True)
    d = d.sort_values(["mgr", "sec", "rev", "day"], kind="stable").drop_duplicates(["mgr", "sec"], keep="last")
    return d[d["up"] & (d["shares"] > 0)][KEEP].reset_index(drop=True)


def signals(limit=None):
    s = h.stocks()
    n, rows = len(s["names"]), h.signal_rows()[:limit]
    press, plain, elig = [], [], []
    for t in rows:
        day = s["days"][t]
        q = h.quarter_of(day)
        b, o = reports(q, day), reports(q - pd.offsets.QuarterEnd(1), day)
        col = h.columns(b, t)
        f = []
        for x in (b, o):
            x["col"] = x["sec"].map(col)
            f.append(x[~x["flag"] & x["col"].notna()].astype({"col": int}).groupby(["mgr", "col"], as_index=False)[["shares", "value"]].sum())
        x, y = f
        px = (x["value"] / x["shares"]).groupby(x["col"]).median()
        j = y[y["mgr"].isin(x["mgr"].unique())].merge(x[x["mgr"].isin(y["mgr"].unique())], on=["mgr", "col"], how="outer", suffixes=("0", "")).fillna(0)
        r = (j["shares"] / j["shares0"].replace(0, np.nan))[(j["shares"] > 0) & (j["shares0"] > 0)].groupby(j["col"]).median()
        j["s0"] = j["shares0"] * j["col"].map(r.where((r - 1).abs() > 0.15, 1.0)).fillna(1.0)
        old = j[j["s0"] > 0]
        net = ((j["shares"] - j["s0"]) * j["col"].map(px)).groupby(j["mgr"]).sum() / j.groupby("mgr")["value0"].sum()
        cut = (old["shares"] < 0.98 * old["s0"]).groupby(old["mgr"]).agg(["mean", "size"])
        broad = cut.index[(cut["mean"] >= 2 / 3) & (cut["size"] >= 20)]
        forced = net.index[(net < -0.10) & net.index.isin(broad)]
        sold = (j["s0"] - j["shares"]).clip(lower=0).where(j["mgr"].isin(forced), 0.0)
        press.append((sold.groupby(j["col"]).sum() / j.groupby("col")["s0"].sum()).replace(np.inf, np.nan).reindex(range(n)).to_numpy())
        owners = old.groupby("col").size().reindex(range(n)).fillna(0).to_numpy()
        elig.append(h.eligible(t) & (owners >= 10))
        plain.append(len(forced))
        print(day.date(), "managers", len(net), "forced", len(forced), "top fifty sold share over", round(float(np.sort(np.nan_to_num(np.where(elig[-1], press[-1], 0)))[-50]), 3), flush=True)
        del b, o, x, y, j, old, f
        gc.collect()
    return rows, press, elig


rows, press, elig = signals(int(sys.argv[1]) if len(sys.argv) > 1 else None)
if len(sys.argv) == 1:
    np.savez_compressed(sl.OUT / "forced.npz", rows=rows, press=np.array(press), elig=np.array(elig))
    import s05_checks
    from s05_checks import past_match  # noqa: E402

    s05_checks.log = h.log
    w = top([np.where(e, x, np.nan) for e, x in zip(elig, press, strict=True)], elig, rows=rows)
    h.screen("HO11", "SL4 d sold by managers selling across the board (13F)", rows, w, elig)
    past_match("HO11", "SL4 d past-return match", rows, w, elig)
