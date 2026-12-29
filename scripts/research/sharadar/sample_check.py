# ruff: noqa: E501
"""What the free sample of Sharadar says about the paid set: prices against ours, vanished companies,
S&P 500 members with a price. Counts and differences only, no price and no list is printed.

    QUANTDESK_STORE=... python scripts/research/sharadar/sample_check.py
"""
import glob
import os
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import us_panel

S = Path(os.environ["QUANTDESK_STORE"])
RAW = S / "ext/sharadar_sample/raw"


def prices() -> None:
    x = pd.read_csv(RAW / "stocks.csv", parse_dates=["date"])
    names = sorted(x.ticker.unique())
    p = us_panel.load(["r1000"], start="2022-01-03", lookback=2, extra=names)
    have = [n for n in names if n in p.close.columns]
    theirs = x.pivot(index="date", columns="ticker", values="closeadj")[have].pct_change()
    ours = p.close[have].pct_change(fill_method=None)
    raw = x.pivot(index="date", columns="ticker", values="closeunadj")[have]
    d = theirs.index.intersection(ours.index)[1:]
    gap = (theirs.loc[d] - ours.loc[d]).abs().stack()
    level = (raw.loc[d] / p.price.reindex(index=d, columns=have) - 1).abs().stack()
    print(f"1. PRICES: {len(have)} of {len(names)} companies, {len(gap)} days in common, to {d[-1]:%d %b %Y}")
    for limit in (0.0005, 0.001, 0.01):
        print(f"   daily return differs by more than {limit:.2%}: {(gap > limit).sum()} days")
    print(f"   traded price differs by more than 0.1%: {(level > .001).sum()} days")
    total = (1 + theirs.loc[d]).prod() / (1 + ours.loc[d]).prod() - 1
    print(f"   whole span, largest gap of a company: {total.abs().max():.2%}, middle {total.abs().median():.3%}")


def companies() -> pd.DataFrame:
    t = pd.read_csv(RAW / "tickers.csv", low_memory=False, parse_dates=["firstpricedate", "lastpricedate"])
    t = t[t.table == "stocks"]
    c = t[t.category.str.contains("Domestic Common")]
    print("\n2. US COMMON SHARES listed at year end, and vanished in the year")
    rows = {}
    for y in range(1998, 2027):
        end = pd.Timestamp(y, 12, 31) if y < 2026 else c.lastpricedate.max()
        on = (c.firstpricedate <= end) & (c.lastpricedate >= end - pd.Timedelta(days=5))
        gone = (c.isdelisted == "Y") & (c.lastpricedate.dt.year == y)
        rows[y] = {"listed": int(on.sum()), "vanished": int(gone.sum())}
    r = pd.DataFrame(rows).T
    r["share"] = (r.vanished / r.listed.shift()).round(3)
    print(r.T.to_string())
    return t


def dead(t: pd.DataFrame) -> None:
    e = pd.read_parquet(S / "ext/us_panel/ends.parquet")
    e = e.assign(ticker=e.label.astype(str).str.split("[/~@#|]").str[0], last=pd.to_datetime(e["last"]))
    last = t.groupby("ticker").lastpricedate.apply(list).to_dict()
    old = t.dropna(subset=["relatedtickers"])
    for names, day in zip(old.relatedtickers, old.lastpricedate, strict=True):
        for n in str(names).split():
            last.setdefault(n, []).append(day)
    ends = t.lastpricedate.dropna().sort_values()
    print(f"\n3. OUR VANISHED COMPANIES since 2016: {len(e)}")

    def near(n: str, day: pd.Timestamp, days: int) -> bool:
        return any(abs((x - day).days) <= days for x in last.get(n, []))
    known = np.array([n in last for n in e.ticker])
    same = np.array([near(n, d, 7) for n, d in zip(e.ticker, e["last"], strict=True)])
    print(f"   symbol (now or former) in their list: {known.mean():.1%}; last day within a week: {same.mean():.1%}")
    print(e.assign(same=same).groupby(e["last"].dt.year).same.agg(["size", "mean"]).round(3).T.to_string())
    print(f"   their last days run from {ends.iloc[0]:%Y} to {ends.iloc[-1]:%Y}")


def members(t: pd.DataFrame) -> None:
    m = pd.read_csv(RAW / "sp500.csv", parse_dates=["date"])
    h = m[m.action == "historical"]
    span = t.set_index("ticker")[["firstpricedate", "lastpricedate"]]
    own = pd.read_csv(S / "meta/sp500_membership.csv", parse_dates=["start", "end"])
    files = sorted(glob.glob("history/snapshots/*/mom_rot_sp500/coverage.csv"))
    cov = pd.read_csv(files[-1]).set_index("year")["share"] if files else pd.Series(dtype=float)
    print("\n4. S&P 500 MEMBERS at the last snapshot of a year")
    rows = {}
    for y in range(1998, 2027):
        days = h.date[h.date.dt.year == y]
        if days.empty:
            continue
        day = days.max()
        names = h.ticker[h.date == day].unique()
        s = span.reindex(names)
        ok = (s.firstpricedate <= day) & (s.lastpricedate >= day - pd.Timedelta(days=5))
        mine = set(own.ticker[(own.start <= day) & (own.end.isna() | (own.end > day))])
        rows[y] = {"members": len(names), "with a price there": round(ok.mean(), 3),
                   "in our list too": round(len(mine & set(names)) / len(names), 3),
                   "with a price at ours": cov.get(y, np.nan)}
    print(pd.DataFrame(rows).T.to_string())


if __name__ == "__main__":
    pd.set_option("display.width", 230)
    prices()
    table = companies()
    dead(table)
    members(table)
