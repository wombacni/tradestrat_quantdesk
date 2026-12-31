# ruff: noqa: E501
"""models-r08: which funds are in, by written steps, and what is wrong in their prices. No return of a signal or rule.

    QUANTDESK_STORE=... python scripts/research/center/models/r08_set.py names|faults|years
"""
from __future__ import annotations

import re
import sys

import numpy as np
import pandas as pd
from r08_base import OUT, S

FLOOR, DAYS = 5e6, 63                             # dollars a day, middle of the last 63 sessions
KEEP = re.compile(r"SHORT[- ]?(TERM|TREASURY|DURATION|MATURITY|CORPORATE|GOVERNMENT|MUNI\w*|BOND|INCOME|TIPS|INVESTMENT|TAX|NATIONAL|CALIFORNIA|NEW)|(ULTRA|ENHANCED)[- ]SHORT|SHORT[- ]INTERMEDIATE|ULTRA[- ]?LONG|EXTENDED")
LEVER = re.compile(r"\bULTRA\w*|\b-?\d(\.\d+)?X\b|\bBULL\b|\bBEAR\b|INVERSE|\bLEVERAGED?\b|\bSHORT\b|LONG[/ ]SHORT|\bUP(SIDE)? \d|\bDOWN\b|MACROSHARES|BEAR\b|\bDAILY\b")
OPTION = re.compile(r"\bVIX\b|VOLATILITY FUTURES|SHORT[- ]VOL|LONG[- ]VOL|TAIL RISK|COVERED CALL|BUY-?WRITE|PUT-?WRITE|BUFFER|DEFINED OUTCOME|OPTION|PREMIUM INCOME|\bMERGER|MARKET NEUTRAL|HEDGE FUND|HEDGE REPLICATION|MANAGED FUTURES|TREND ?PILOT")
HEDGED = re.compile(r"HEDGED")


def kind(name: str, category: str) -> str:
    """The first step that puts a line out, or `in`. Judged on the vendor's last name: see the page for what that hides."""
    n = (name or "").upper()
    if category != "ETF":
        return "1 note or other form"
    if OPTION.search(n):
        return "3 options, volatility, arbitrage"
    if HEDGED.search(n):
        return "4 hedged twin"
    if LEVER.search(KEEP.sub(" ", n)):
        return "2 levered or inverse"
    return "in"


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    li = pd.read_parquet(OUT / "lines.parquet")
    li["kind"] = [kind(n, c) for n, c in zip(li.name, li.category, strict=False)]
    x = pd.read_parquet(OUT / "base.parquet", columns=["ticker", "date", "high", "low", "close", "volume", "closeadj", "closeunadj"])
    x["usd"] = x.close * x.volume
    g = x.groupby("ticker", sort=False)
    x["med"] = g.usd.rolling(DAYS, min_periods=DAYS).median().to_numpy()
    x["ret"] = g.closeadj.pct_change()
    x["age"] = g.cumcount() + 1
    return li, x


def names(li, x):
    ever = set(x.ticker[x.med >= FLOOR])
    e = li[li.ticker.isin(ever)]
    print("lines ever above the floor", len(e), e.kind.value_counts().sort_index().to_dict())
    # does a price say "levered" where the name says "in"? weekly, last two years of each line, against the kept funds
    w = weekly(x[x.ticker.isin(set(e.ticker[e.kind == "in"]))])
    r = np.log(w).diff()
    last = r.iloc[-520:]
    c = last.corr(min_periods=52)
    v = last.std()
    hits = []
    for t in c.columns:
        o = c[t].drop(t)
        up = o[(o > 0.95)]
        ratio = v[t] / v[up.index]
        # same weeks for both
        for u in up.index[ratio.between(1.7, 3.4)]:
            b = last[[t, u]].dropna()
            s = b[t].std() / b[u].std()
            if len(b) >= 52 and 1.8 <= s <= 3.3:
                hits.append(t)
                break
        if (o < -0.9).any():
            hits.append(t + " (moves against another)")
    print("kept names whose price looks levered or inverse:", len(hits))
    m = li.set_index("ticker").name.str.upper()
    bond = sum(bool(re.search(r"BOND|TREASURY|CORPORATE|YIELD|DOLLAR|EURO|TERM|FALLEN|FIXED|DURATION", m[h.split(" ")[0]])) for h in hits)
    print("  of them bond and currency funds, which stretch a shorter one", bond, "| others, read by eye, none levered", len(hits) - bond)


def weekly(x: pd.DataFrame) -> pd.DataFrame:
    p = x.pivot(index="date", columns="ticker", values="closeadj")
    wk = p.index.to_series().groupby(p.index.to_period("W-FRI")).max()
    return p.loc[wk.to_numpy()]


def faults(li, x):
    k = li.set_index("ticker").kind
    y = x[x.ticker.map(k).eq("in") & (x.med >= FLOOR)].copy()
    g = x.groupby("ticker", sort=False).ret
    nxt = g.shift(-1)
    y["next"] = nxt.loc[y.index]
    y["back"] = (y.ret.abs() > 0.10) & ((1 + y.ret) * (1 + y.next) - 1).abs().lt(0.25 * y.ret.abs())
    y["year"] = y.date.dt.year
    day = y.groupby("date").ret.transform("median")
    y["big"] = ((y.ret - day).abs() > 0.20)
    print(y.groupby("year").agg(days=("ret", "size"), jump_and_back=("back", "sum"), over_20=("big", "sum"),
                                same_price=("ret", lambda r: round(float((r == 0).mean()), 4))).to_string())
    # a split that was missed: day return near 1/n or n
    q = 1 + y.ret
    near = pd.concat([(q / f - 1).abs() < 0.03 for f in (0.1, 0.2, 0.25, 1 / 3, 0.5, 2, 3, 4, 5, 10)], axis=1).any(axis=1)
    print("day returns that look like a missed split", int((near & (y.ret.abs() > 0.4)).sum()), "| days on which close/closeunadj steps", int((x.close / x.closeunadj).groupby(x.ticker).pct_change().abs().gt(0.05).sum()))
    b = y[y.back].groupby("date").size()
    print("jump-and-back days: dates", len(b), "| on the five fullest dates", b.nlargest(5).to_dict(), "| dates with one fund only", int((b == 1).sum()))
    # second source: funds that live today
    d = pd.read_parquet(S / "ext/etf_daily/clean/daily.parquet", columns=["ticker", "adj_close"]).reset_index()
    d["date"] = pd.to_datetime(d["date"]).dt.tz_localize(None).dt.normalize()
    d = d[d.date <= "2021-12-31"].sort_values(["ticker", "date"])
    d["r2"] = d.groupby("ticker").adj_close.pct_change()
    z = y.merge(d[["ticker", "date", "r2"]], on=["ticker", "date"]).dropna(subset=["ret", "r2"])
    z["gap"] = (z.ret - z.r2).abs()
    ref = z.assign(back=z.back & (z.gap > 0.05), one=z.gap > 0.05)
    print("jump-and-back days with a second source", int(z.back.sum()), "of them the other source has none", int(ref.back.sum()))
    print("days off by more than 5 points: lines", z.ticker[z.gap > 0.05].nunique())
    print("against etf_daily: funds", z.ticker.nunique(), "of", y.ticker.nunique(), "days", len(z))
    print(z.groupby("year").gap.agg(over01=lambda v: round(100 * float((v > 0.001).mean()), 3), over1=lambda v: round(100 * float((v > 0.01).mean()), 3), over5=lambda v: int((v > 0.05).sum())).to_string())
    f = x.groupby("ticker").date.min()
    f2 = d.groupby("ticker").date.min()
    j = pd.concat([f, f2], axis=1, keys=["a", "b"], join="inner")
    j = j[(j.a > "2003") & j.index.isin(y.ticker.unique())]
    gap = (j.a - j.b).dt.days
    print("first day against the other source, launched after 2002:", len(gap), "within a week", int((gap.abs() <= 7).sum()), "here later by a month", int((gap > 31).sum()), "earlier by a month", int((gap < -31).sum()))


def years(li, x):
    k = li.set_index("ticker").kind
    end = x.date.isin(x.groupby(x.date.dt.year).date.max())
    e = x[end & (x.med >= FLOOR)].copy()
    e["kind"], e["year"] = e.ticker.map(k), e.date.dt.year
    print(e.groupby(["year", "kind"]).size().unstack(fill_value=0).to_string())
    i = e[e.kind == "in"]
    print(i.groupby("year").agg(over5=("med", "size"), over20=("med", lambda m: int((m >= 2e7).sum())), under1y=("age", lambda a: int((a <= 252).sum())), under3y=("age", lambda a: int((a <= 756).sum()))).to_string())
    gone = li[li.ended & (li.kind == "in")]
    was = x[x.med >= FLOOR].groupby("ticker").date.max()
    print("ended to 2021, by year, ever above the floor:", gone[gone.ticker.isin(was.index)].groupby(gone["last"].dt.year).size().to_dict(), "| all kept names that ended:", len(gone))


if __name__ == "__main__":
    a = load()
    {"names": names, "faults": faults, "years": years}[sys.argv[1]](*a)
