# ruff: noqa: E501
"""events_flow-r03, second count: the pin rule with the market's swing beside it, positions open at a time, falls of
pinned shares (alone, together), the trading spread inside the pin window, industries with several pins. COUNT ONLY.

Falls after a pin are counted in 1999 to 2009 only, as signals of card 2: numbers by size, never what came after them,
never a mean. Statistics only.

    QUANTDESK_STORE=... PYTHONPATH=. python scripts/research/center/events_flow/r03_count2.py
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("r03_count", HERE / "r03_count.py")
c1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c1)
panel = c1.panel


def describe(name: str, x: pd.DataFrame, d: dict) -> None:
    y = c1.outcome(x, d)
    print(f"{name}: pins {len(x)}, 1999-2009 {len(y)}, 2010-2021 {len(x) - len(y)}; taken over within 250 sessions {y.deal.mean():.3f}, sessions left, quartiles {np.percentile(y.left[y.deal], [25, 50, 75])}")
    print("  by year", x.groupby("year").size().to_dict())
    print("  hit rate by year", y.groupby("year").deal.mean().round(2).to_dict())


def open_until(x: pd.DataFrame, d: dict) -> np.ndarray:
    """Session on which a position ends: last price, a fall of a tenth below the best close since the signal, or 250 sessions."""
    out = []
    n = len(d["dates"])
    for c, t in zip(x.c, x.t, strict=True):
        r = d["ret"][t + 1:min(t + 251, n), c]
        gone = np.isnan(r)
        z = int(np.argmax(gone)) if gone.any() else len(r)
        p = np.cumprod(1 + r[:z])
        low = np.flatnonzero(p / np.maximum.accumulate(np.r_[1.0, p])[1:] < 0.90) if z else []
        out.append(t + (int(low[0]) + 1 if len(low) else z))
    return np.array(out)


def main() -> None:
    d = c1.load()
    a = c1.signals(d, c1.BASE | {"days": 15})
    a = a[~a.again & (a.year >= 1999)].copy()
    b = c1.signals(d, c1.BASE)
    b = b[~b.again & (b.year >= 1999)].copy()
    describe("A: 15 calm sessions", a, d)
    describe("B: 10 calm sessions, own swing below the market's middle share", b[b.sd < b.sd_market], d)
    describe("C: 10 calm sessions, own swing below 0.6%", b[b.sd < 0.006], d)
    describe("A with 5m dollars a day", a[a.usd >= 5e6], d)

    dev = a[a.year <= 2009].copy()
    dev["end"] = open_until(dev, d)
    n = len(d["dates"])
    year = pd.to_datetime(d["dates"]).year
    active = np.zeros(n)
    for t, e in zip(dev.t, dev.end, strict=True):
        active[t + 1:e + 1] += 1
    s = pd.Series(active).groupby(year).agg(["mean", "min"])
    print("A: positions open, mean and least by year", s.loc[1999:2009].round(0).astype(int).to_dict("index"))

    # falls of pinned shares below their own middle close of the ten sessions before
    ndev = int((year <= 2009).sum())
    below = np.full((ndev, len(dev)), np.nan, np.float32)
    for k, (c, t, e) in enumerate(zip(dev.c, dev.t, dev.end, strict=True)):
        e = min(e, ndev - 1)
        r = np.nan_to_num(d["ret"][t - 14:e + 1, c])
        p = np.cumprod(1 + r)
        mid = pd.Series(p).rolling(10).median().shift(1).to_numpy()
        below[t + 1:e + 1, k] = (p / mid - 1)[15:]
    have = np.isfinite(below).sum(1)
    share = np.where(have >= 10, np.nansum(below <= -0.01, axis=1) / np.maximum(have, 1), 0)
    week = pd.to_datetime(d["dates"][:ndev]).to_period("W").astype(str).to_numpy()
    for x in (0.015, 0.02, 0.03):
        hit = (below <= -x) & (below > -0.10)
        first = hit.copy()
        for k in range(hit.shape[1]):                       # a new fall counts after 20 sessions without a counted one
            last = -99
            for i in np.flatnonzero(hit[:, k]):
                first[i, k] = i - last > 20
                if first[i, k]:
                    last = i
        i, _ = np.nonzero(first)
        together = share[i] >= 0.25
        print(f"falls of at least {x:.1%}, less than 10%: {len(i)} in {len(np.unique(week[i]))} weeks; a quarter of the pins down with it: {together.sum()} in {len(np.unique(week[i[together]]))} weeks; alone: {(~together).sum()} in {len(np.unique(week[i[~together]]))} weeks")
        print("   by year", pd.Series(year[i]).value_counts().sort_index().to_dict(), "together", pd.Series(year[i[together]]).value_counts().sort_index().to_dict())
    print("days on which a quarter of the pins stand 1% lower, by year", pd.Series(year[:ndev][share >= 0.25]).value_counts().sort_index().to_dict())
    breaks = [(below[:, k] <= -0.10).any() for k in range(below.shape[1])]
    print("pins that at some time stood a tenth lower", int(np.sum(breaks)), "of", len(breaks))

    # the spread inside the pin window (jump + 2 to the signal), nothing later
    sym = d["lines"].symbol.to_numpy()
    names = pa.array(sorted(set(sym[a.c])))
    f = pq.ParquetFile(panel.store() / "clean/stocks.parquet")
    parts = []
    for g in range(f.num_row_groups):
        t = f.read_row_group(g, columns=["ticker", "date", "high", "low", "close", "closeunadj", "volume"])
        t = t.filter(pc.and_(pc.is_in(t["ticker"], value_set=names), pc.less_equal(t["date"], pa.scalar(pd.Timestamp("2021-12-31").date(), pa.date32()))))
        parts.append(t.to_pandas(date_as_object=False))
    px = {k: g.sort_values("date") for k, g in pd.concat(parts).groupby("ticker")}
    rows = []
    for c, t, y in zip(a.c, a.t, a.year, strict=True):
        g = px[sym[c]]
        z = g[(g.date >= d["dates"][t - 14]) & (g.date <= d["dates"][t]) & (g.volume > 0) & (g.low > 0)]
        if len(z) < 12:
            continue
        h, lo, cl = np.log(z.high.to_numpy()), np.log(z.low.to_numpy()), np.log(z.close.to_numpy())
        mid = (h + lo) / 2
        ar = 4 * (cl[:-1] - mid[:-1]) * (cl[:-1] - mid[1:])           # Abdi and Ranaldo 2017
        beta = (h[:-1] - lo[:-1]) ** 2 + (h[1:] - lo[1:]) ** 2        # Corwin and Schultz 2012
        gamma = (np.maximum(h[:-1], h[1:]) - np.minimum(lo[:-1], lo[1:])) ** 2
        k = 3 - 2 * np.sqrt(2)
        al = (np.sqrt(2 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
        cs = np.maximum(2 * (np.exp(al) - 1) / (1 + np.exp(al)), 0)
        rows.append((y, np.sqrt(max(ar.mean(), 0)), cs.mean(), np.median(h - lo), 0.01 / z.closeunadj.iloc[-1]))
    q = pd.DataFrame(rows, columns=["year", "abdi_ranaldo", "corwin_schultz", "day_range", "cent"])
    q["span"] = pd.cut(q.year, [1998, 2000, 2002, 2009, 2021], labels=["1999-2000", "2001-02", "2003-09", "2010-21"])
    print("spread inside the pin window, basis points; middle, then mean, then upper quarter")
    for name, fn in (("middle", "median"), ("mean", "mean"), ("upper quarter", lambda v: v.quantile(0.75))):
        print(name, "\n", (q.groupby("span", observed=True)[["abdi_ranaldo", "corwin_schultz", "day_range", "cent"]].agg(fn) * 1e4).round(1).to_string())

    # industries (first three figures of the SIC code of today) with several pins within a year
    sic = d["lines"].sic.str[:3].to_numpy()
    p = a.assign(ind=sic[a.c])
    per = p.groupby(["year", "ind"]).size()
    print("industry-years with at least 2 pins", per[per >= 2].groupby("year").size().to_dict(), "; at least 3", per[per >= 3].groupby("year").size().to_dict())


if __name__ == "__main__":
    main()
