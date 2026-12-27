# ruff: noqa  (exploratory search code)
"""Reduce the minute archive ONCE to one row per stock and day with trade size, signed volume, auction and off-hours figures.

CUT: only files up to 2021 are opened and the reader filters ts < 2022-01-01. Prices as traded that day; every ratio of prices taken
from this table is inside one day (or next to the closing auction, with action days removed later through us_panel).
Run: python reduce.py <part> <parts>   (single thread each, at most two at a time)
"""
import sys, time, os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

STORE = Path(os.environ["QUANTDESK_STORE"])
BARS = STORE / "ext/alpaca_minutes/bars"
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/pressure/parts")
END = pd.Timestamp("2022-01-01")
ENTRY = {"0931": 1, "0936": 6, "1001": 31, "1031": 61, "1541": 371}
N = 390


def one(t, early):
    fs = [f for f in sorted((BARS / t).glob("20*.parquet")) if int(f.stem) <= 2021]
    if not fs:
        return None
    d = pd.concat([pq.read_table(f, columns=["ts", "open", "high", "low", "close", "volume", "trades"], filters=[("ts", "<", END)]).to_pandas() for f in fs],
                  ignore_index=True).sort_values("ts")
    day = d.ts.dt.normalize()
    keep = ~day.isin(early)
    d, day = d[keep], day[keep]
    if len(d) < 2000:
        return None
    assert d.ts.max() < END
    m = (d.ts.dt.hour * 60 + d.ts.dt.minute).to_numpy() - 570
    days, di = np.unique(day.to_numpy(), return_inverse=True)
    n = len(days)
    o, h, l, c, v, tr = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume", "trades"))
    dv = v * (o + h + l + c) / 4
    S = lambda mask, x: np.bincount(di[mask], x[mask], n)

    def last_of(mask, x):
        r = np.full(n, np.nan); r[di[mask]] = x[mask]                 # sorted by time: the last one wins
        return r

    r = pd.DataFrame({"date": days, "t": t})
    pre, reg, cont = m < 0, (m >= 0) & (m < N), (m >= 1) & (m < 380)
    auc, post = (m >= N) & (m < N + 10), m >= N + 10
    r["pre_dv"], r["pre_tr"], r["pre_last"], r["pre_n"] = S(pre, dv), S(pre, tr), last_of(pre, c), np.bincount(di[pre], minlength=n)
    r["o930"], r["dv930"], r["tr930"] = last_of(m == 0, o), S(m == 0, dv), S(m == 0, tr)
    r["last"], r["high"], r["low"] = last_of(reg, c), np.nan, np.nan
    g = pd.DataFrame({"i": di[reg], "h": h[reg], "l": l[reg]}).groupby("i").agg(h=("h", "max"), l=("l", "min"))
    r.loc[g.index, "high"], r.loc[g.index, "low"] = g.h, g.l
    r["reg_sh"], r["reg_dv"], r["reg_n"] = S(reg, v), S(reg, dv), np.bincount(di[reg], minlength=n)
    r["c_sh"], r["c_dv"], r["c_tr"] = S(cont, v), S(cont, dv), S(cont, tr)
    sz = pd.Series(v[cont] / np.maximum(tr[cont], 1)).groupby(di[cont]).median()
    r.loc[sz.index, "sz_med"] = sz
    pc = np.r_[np.nan, c[:-1]]
    pc[np.r_[True, di[1:] != di[:-1]]] = np.nan
    r["sg_tick"] = S(cont, dv * np.nan_to_num(np.sign(c - pc)))
    r["sg_bar"] = S(cont, dv * np.sign(c - o))
    # auction: all prints 16:00 to 16:09, price of the largest bar
    r["a_sh"], r["a_dv"], r["a_tr"] = S(auc, v), S(auc, dv), S(auc, tr)
    k = np.flatnonzero(auc); k = k[np.argsort(v[k], kind="stable")]
    a = np.full(n, np.nan); a[di[k]] = c[k]; r["a_px"] = a
    r["post_dv"], r["post_tr"], r["post_last"], r["post_n"] = S(post, dv), S(post, tr), last_of(post, c), np.bincount(di[post], minlength=n)
    # fills: open of the first bar at or after the minute, within five
    idx = np.flatnonzero(reg)
    key = di[idx] * 1000 + m[idx]
    for nme, k0 in ENTRY.items():
        q = np.arange(n) * 1000 + k0
        j = np.searchsorted(key, q)
        jj = np.minimum(j, len(key) - 1)
        ok = (j < len(key)) & (key[jj] - q >= 0) & (key[jj] - q < 5)
        r["F" + nme] = np.where(ok, o[idx[jj]], np.nan)
        r["D" + nme] = np.where(ok, dv[idx[jj]], np.nan)
    f = r.select_dtypes("float64").columns
    r[f] = r[f].astype("float32")
    return r


if __name__ == "__main__":
    part, parts = int(sys.argv[1]), int(sys.argv[2])
    OUT.mkdir(parents=True, exist_ok=True)
    np.seterr(all="ignore")
    cal = pd.read_parquet(STORE / "ext/alpaca_minutes/sessions.parquet")
    early = pd.DatetimeIndex(cal[cal.early_close].date)
    cov = pd.read_parquet(STORE / "ext/alpaca_minutes/coverage.parquet")
    names = sorted(cov.index[(cov["group"] != "etf") & (cov["first"] < "2021-12-01")]) + ["SPY"]
    names = names[part::parts]
    if len(sys.argv) > 3: names = names[:int(sys.argv[3])]
    buf, j, t0 = [], 0, time.time()
    for i, t in enumerate(names):
        x = one(t, early)
        if x is not None: buf.append(x)
        if len(buf) >= 150 or i == len(names) - 1:
            pd.concat(buf, ignore_index=True).to_parquet(OUT / f"p{part}_{j:03d}.parquet"); buf = []; j += 1
            print(i + 1, len(names), round(time.time() - t0), flush=True)
