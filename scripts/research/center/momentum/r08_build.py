# ruff: noqa: E501, E731, UP031, B905
"""momentum-r08, count only: one row per share and day with what is known before the opening auction (2016 to 2026).

From the regular session a row keeps the day's dollars traded (used only from the next day on), whether a bar exists, and the open of the
first regular bar (a candidate for the ENTRY price, never set against a later price here). No return after the opening is computed or stored.
Output: $QUANTDESK_STORE/nl_results/center/mo_r08/pre.parquet (not for git). Run: python r08_build.py [n labels]   (two processes)."""

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from quantdesk.store import ticker_to_file

S = Path(os.environ["QUANTDESK_STORE"])
OUT = S / "nl_results/center/mo_r08"
FIRST, LAST = 2016, 2026
OPEN, BY = 570, 567                                                # 9:30; 9:27: a bar counts when it has ended by then


def one(label):
    folder = S / "ext/alpaca_minutes/bars" / ticker_to_file(label)
    out = []
    for y in range(FIRST, LAST + 1):
        f = folder / f"{y}.parquet"
        if not f.exists():
            continue
        d = pq.read_table(f, columns=["ts", "open", "high", "low", "close", "volume"]).to_pandas().sort_values("ts")
        if d.empty:
            continue
        day = d.ts.dt.normalize().to_numpy()
        m = (d.ts.dt.hour * 60 + d.ts.dt.minute).to_numpy()
        usd = (d.volume * (d.open + d.high + d.low + d.close) / 4).to_numpy(float)
        days, i = np.unique(day, return_inverse=True)
        n = len(days)
        r = pd.DataFrame({"date": days, "label": label})
        for name, q in (("30", m < OPEN), ("27", m + 1 <= BY)):
            r[f"dv{name}"] = np.bincount(i[q], usd[q], n)
            last = np.full(n, np.nan)
            last[i[q]] = d.close.to_numpy(float)[q]                # sorted by time: the last one wins
            r[f"pre{name}"] = last
        age = np.full(n, np.nan)
        q = m + 1 <= BY
        age[i[q]] = BY - 1 - m[q]
        r["age27"] = age
        q = (m >= OPEN) & (m < 970)                                # the session and the closing auction, as P05 counted a usual day
        r["usd"] = np.bincount(i[q], usd[q], n)
        q = (m >= OPEN) & (m < 960)
        r["bars"] = np.bincount(i[q], minlength=n)
        k = np.flatnonzero(q)
        k = k[np.unique(i[k], return_index=True)[1]]               # first regular bar of the day
        r["m0"], r["o0"] = np.nan, np.nan
        r.loc[i[k], "m0"], r.loc[i[k], "o0"] = m[k], d.open.to_numpy(float)[k]
        q = (m >= 571) & (m < 576)
        r["bar0931"] = np.bincount(i[q], minlength=n) > 0
        out.append(r)
    return pd.concat(out, ignore_index=True) if out else None


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    cov = pd.read_parquet(S / "ext/alpaca_minutes/coverage.parquet")
    names = sorted(cov.index[cov["group"] != "etf"])
    names = names[: int(sys.argv[1])] if len(sys.argv) > 1 else names
    out = []
    with ProcessPoolExecutor(2) as pool:
        for j, x in enumerate(pool.map(one, names, chunksize=8)):
            if x is not None:
                out.append(x)
            if j % 300 == 0:
                print(j, len(names), flush=True)
    r = pd.concat(out, ignore_index=True)
    r.to_parquet(OUT / ("pre.parquet" if len(sys.argv) == 1 else "try.parquet"), index=False)
    print(len(r), r.label.nunique(), r.date.min(), r.date.max())
