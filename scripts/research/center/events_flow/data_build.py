# ruff: noqa  (exploratory research code)
"""One row per stock and day, 2016-01 to 2021-12-31, for the fill checks of events_flow-r01. Data only: no price after an event is
related to the event. CUT: every reader gets END and is asserted. Output: $QUANTDESK_STORE/nl_results/center/ef_r01/day.parquet."""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import minute_store as ms
from quantdesk.store import ticker_to_file

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "search" / "intraday_stocks"))
import lib as il  # members of the day (names and dates only)

STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = STORE / "nl_results/center/ef_r01"
END = pd.Timestamp("2021-12-31")
LIM = pd.Timestamp("2022-01-01")
KB = (1, 1.5, 2, 3, 4)


def daily(label):
    """Raw daily bars (ext/alpaca_daily) up to END."""
    f = STORE / "ext/alpaca_daily/bars/raw" / f"{ticker_to_file(label)}.parquet"
    if not f.exists():
        return None
    d = pd.read_parquet(f, columns=["ts", "open", "high", "low", "close", "volume"], filters=[("ts", "<", LIM)])
    assert d.empty or d.ts.max() < LIM
    d.index = d.ts.dt.normalize()
    return d


def panel():
    out = {}
    for c in ("price", "open", "high", "low", "close"):
        x = pd.read_parquet(STORE / f"ext/us_panel/{c}.parquet", filters=[("date", "<=", END)])
        assert x.index.max() <= END
        out[c] = x
    return out


def one(job):
    label, P, grp, spl = job
    d = STORE / "ext/alpaca_minutes/bars" / ticker_to_file(label)
    files = [d / f"{y}.parquet" for y in range(2016, 2022) if (d / f"{y}.parquet").exists()]
    if not files:
        return None
    b = pd.concat([pd.read_parquet(f, columns=["ts", "open", "high", "low", "close", "volume", "vwap"], filters=[("ts", "<", LIM)]) for f in files], ignore_index=True)
    if b.empty:
        return None
    assert b.ts.max() < LIM
    b["date"] = b.ts.dt.normalize()
    b["m"] = (b.ts.dt.hour * 60 + b.ts.dt.minute - 570).astype("int16")
    b = b[(b.m >= 0) & (b.m < 400)]
    reg = b[b.m < 390]
    g = reg.groupby("date")
    r = pd.DataFrame({"hi": g.high.max(), "lo": g.low.min(), "last": g.close.last(), "vol": g.volume.sum()})
    f = reg.loc[g.m.idxmin()].set_index("date")
    for c in ("m", "open", "high", "low", "close", "volume"):
        r["f_" + c] = f[c]
    early = reg[reg.m < 15]
    x = early.loc[early.groupby("date").volume.idxmax()].set_index("date")
    for c in ("m", "open", "high", "low", "close", "volume", "vwap"):
        r["big_" + c] = x[c]
    au = b[(b.m >= 390) & (b.m <= 394)]
    if len(au):
        y = au.loc[au.groupby("date").volume.idxmax()].set_index("date")
        r["auct"], r["auct_open"] = y.vwap, y.open
        r["bar1600_open"] = b[b.m == 390].set_index("date").open
    else:
        r["auct"] = r["auct_open"] = r["bar1600_open"] = np.nan
    r["lo_0935"] = reg[(reg.m >= 5) & (reg.m < 360)].groupby("date").low.min()
    r["lo_0930"] = reg[reg.m < 5].groupby("date").low.min()

    dd = daily(label)
    if dd is not None:
        for c in ("open", "high", "low", "close", "volume"):
            r["d_" + c] = dd[c].reindex(r.index)
    else:
        for c in ("open", "high", "low", "close", "volume"):
            r["d_" + c] = np.nan
    if P is not None:
        p = P.dropna(subset=["close"])
        prev = p.close.shift(1)
        tr = np.maximum(p.high, prev) - np.minimum(p.low, prev)
        atr = tr.rolling(14).mean().shift(1)
        q = pd.DataFrame({"prevc": p.price.shift(1), "atr_rel": atr / prev, "prevdate": p.index.to_series().shift(1)}, index=p.index)
        r = r.join(q)
    else:
        r["prevc"], r["atr_rel"], r["prevdate"] = np.nan, np.nan, pd.NaT
    # limit order during the session: first bar 9:35..15:29 that trades through the limit
    reg = reg[(reg.m >= 5) & (reg.m < 360)]
    for k in KB:
        lim = np.floor(r.prevc * (1 - k * r.atr_rel) * 100 + 1e-6) / 100
        thr = np.minimum(lim - .01, lim * (1 - 2e-4))
        hit = reg[reg.low.to_numpy() <= reg.date.map(thr).to_numpy() + 1e-9]
        h = hit.drop_duplicates("date").set_index("date")
        n = str(k).replace(".", "")
        r["b_m" + n] = h.m
        r["b_dv" + n] = h.vwap * h.volume
        r["b_early" + n] = r.lo_0930 <= thr + 1e-9
    r["label"] = label
    r["grp"] = grp.reindex(r.index).fillna(0).astype("int8") if grp is not None else 0
    r["split_day"] = r.index.isin(spl)
    r.index.name = "date"
    return r.reset_index()


def main():
    man = pd.read_csv(STORE / "ext/alpaca_minutes/manifest.csv", usecols=["label", "group"])
    cal = ms.sessions("2016-01-01", END, source="alpaca")
    days = cal.index
    mem = il.members(days)
    P = panel()
    ev = ms.read_events(source="alpaca", kinds=["split", "distribution", "new_company"])
    ev = ev[ev.date <= END]
    ca = pd.read_parquet(STORE / "ext/alpaca_daily/corporate_actions.parquet", columns=["type", "symbol", "source_symbol", "ex_date"])
    ca = ca[ca["type"].str.contains("split|spin", case=False, na=False)]
    ca["ex_date"] = pd.to_datetime(ca.ex_date, errors="coerce")
    ca = ca[ca.ex_date <= END]
    ca["symbol"] = ca.symbol.fillna(ca.source_symbol)
    jobs = []
    for label in man[man.group != "etf"].label:
        if label not in mem.columns or not mem[label].any():
            continue
        p = None
        if label in P["price"].columns:
            p = pd.DataFrame({c: P[c][label] for c in P})
        sym = label.split("@")[0]
        spl = pd.DatetimeIndex(sorted(set(ev[ev.ticker == label].date) | set(ca[ca.symbol == sym].ex_date.dropna())))
        jobs.append((label, p, mem[label], spl))
    print("labels", len(jobs), flush=True)
    out = []
    with ProcessPoolExecutor(4) as ex:
        for i, x in enumerate(ex.map(one, jobs, chunksize=4)):
            if x is not None:
                out.append(x)
            if i % 200 == 199:
                print(i + 1, flush=True)
    r = pd.concat(out, ignore_index=True)
    assert r.date.max() <= END
    for c in r.select_dtypes("float64").columns:
        if c.startswith("b_m"):
            r[c] = r[c].astype("float32")
    r["early_close"] = r.date.isin(cal.index[cal.early_close])
    r.to_parquet(OUT / "day.parquet")
    # member-days of the day, with or without bars
    s = mem.stack()
    s = s[s > 0].rename("grp").rename_axis(["date", "label"]).reset_index()
    s.to_parquet(OUT / "member_days.parquet")
    print("rows", len(r), "member-days", len(s))


if __name__ == "__main__":
    main()
