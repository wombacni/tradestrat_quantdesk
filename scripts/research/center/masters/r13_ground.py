# ruff: noqa: E501
"""Round masters-r13: the ground. One row for each company and month on which a decision could be made, 2009 to 2021, with what
was known of its share that evening. No return after a decision is computed or written here.

Days. t = the third session of a month: by then the last sale of the month before is on file (due two business days after the
trade), so "he did not sell" can be known. The order goes in on t+1, filled at its close (lag 1). A holding month runs from the
close of t+1 to the close of the next month's t+1.

One line a company (the one with the most dollars traded in the last 63 sessions). Who vanished later is in. Size is dollars
traded, since the bought file has no market value. Industry is today's label, pressed into twelve groups.

    python r13_ground.py <scratch>/build          writes ground.parquet and days.parquet there
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds

SHARES = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean"
FIRST, LAST = pd.Timestamp("2007-06-01"), pd.Timestamp("2021-12-31")
LIQUID, PRICE = 1e6, 5.0
GROUPS = {
    "Money": ["Banking", "Insurance", "Trading"], "Property": ["Real Estate", "Construction", "Construction Materials"],
    "Energy": ["Petroleum and Natural Gas", "Coal"], "Utilities": ["Utilities"], "Telecom and media": ["Communication", "Entertainment", "Printing and Publishing", "Recreation"],
    "Software and services": ["Business Services", "Personal Services"], "Hardware": ["Computers", "Electronic Equipment", "Measuring and Control Equipment"],
    "Drugs": ["Pharmaceutical Products"], "Health": ["Medical Equipment", "Healthcare"], "Shops": ["Retail", "Wholesale", "Restaraunts Hotels Motels", "Apparel"],
    "Consumer": ["Food Products", "Candy & Soda", "Beer & Liquor", "Tobacco Products", "Consumer Goods", "Agriculture", "Textiles"],
}
GROUP = {k: g for g, v in GROUPS.items() for k in v}  # everything else: Industry


def days() -> pd.DatetimeIndex:
    """Trading days to the end of 2021, from the bought file itself (days on which more than a thousand shares have a price)."""
    d = ds.dataset(str(SHARES / "stocks.parquet")).to_table(columns=["date"], filter=between()).to_pandas().date.value_counts()
    return pd.DatetimeIndex(sorted(pd.to_datetime(d[d > 1000].index)))


def between() -> ds.Expression:
    a, b = (pa.scalar(x.date(), type=pa.date32()) for x in (FIRST, LAST))
    return (ds.field("date") >= a) & (ds.field("date") <= b)


def calendar(d: pd.DatetimeIndex) -> pd.DataFrame:
    """t and the day of the fill for each month."""
    s = pd.Series(np.arange(len(d)), index=d)
    at = s.groupby(d.year * 12 + d.month - 1).nth(2)
    return pd.DataFrame({"m": at.index.year * 12 + at.index.month - 1, "t": at.index, "i": at.to_numpy()}).assign(fill=lambda x: d[x.i + 1]).reset_index(drop=True)


def names() -> pd.DataFrame:
    k = pd.read_parquet(SHARES / "tickers.parquet", columns=["table", "ticker", "category", "secfilings", "famaindustry"])
    k = k[(k["table"] == "stocks") & k.category.str.startswith("Domestic") & k.category.str.contains("Common Stock")]
    k["cik"] = pd.to_numeric(k.secfilings.str.extract(r"CIK=(\d+)")[0])
    k["industry"] = k.famaindustry.map(GROUP).fillna("Industry")
    return k.dropna(subset=["cik"]).drop_duplicates("ticker")[["ticker", "cik", "industry"]]


def wide(field: str, tickers: list[str], d: pd.DatetimeIndex) -> pd.DataFrame:
    p = ds.dataset(str(SHARES / "stocks.parquet")).to_table(columns=["ticker", "date", field], filter=between() & ds.field("ticker").isin(tickers)).to_pandas()
    p["date"] = pd.to_datetime(p.date)
    return p.pivot_table(index="date", columns="ticker", values=field, aggfunc="last").reindex(d).astype("float32")


def main() -> None:
    out = Path(sys.argv[1])
    d, k = days(), names()
    c = calendar(d)
    c = c[(c.t >= "2009-01-01") & (c.fill <= LAST)]
    t = k.ticker.tolist()
    adj = wide("closeadj", t, d)
    t = adj.columns.tolist()
    close, volume = wide("close", t, d), wide("volume", t, d)
    dollars = (close * volume).rolling(63, min_periods=40).median()
    raw = wide("closeunadj", t, d)
    daily = adj.pct_change(fill_method=None).clip(-.5, 1)
    swing = daily.rolling(252, min_periods=200).std()
    rows = []
    for m, day, i, fill in c[["m", "t", "i", "fill"]].itertuples(index=False):
        r = pd.DataFrame({"ticker": t, "dollars": dollars.iloc[i].to_numpy(), "price": raw.iloc[i].to_numpy(), "swing": swing.iloc[i].to_numpy(),
                          "year": (adj.iloc[i - 21] / adj.iloc[i - 252] - 1).to_numpy(), "month": (adj.iloc[i] / adj.iloc[i - 21] - 1).to_numpy(),
                          "half": (adj.iloc[i] / adj.iloc[i - 126] - 1).to_numpy()})
        rows.append(r[r.price.notna()].assign(m=m, t=day, fill=fill))
    g = pd.concat(rows).merge(k, on="ticker").sort_values("dollars", ascending=False, na_position="last").drop_duplicates(["cik", "m"])
    g["liquid"] = (g.dollars > LIQUID) & (g.price >= PRICE)
    g["full"] = g.liquid & g[["year", "month", "half", "swing"]].notna().all(axis=1)
    g = g.sort_values(["m", "cik"]).reset_index(drop=True)
    g["cik"] = g.cik.astype("int64")
    u = g[g.full].copy()
    for a in ("dollars", "year", "month", "half", "swing"):
        g.loc[u.index, "p_" + a] = u.groupby("m")[a].rank(pct=True)
    g["place"] = np.nan
    g.loc[u.index, "place"] = u.groupby("m").dollars.rank(ascending=False)
    g.to_parquet(out / "ground.parquet")
    c.to_parquet(out / "days.parquet")
    n = g[g.full].groupby(g.m // 12).agg(rows=("cik", "size"), companies=("cik", "nunique"))
    n["a month"] = (n.rows / g[g.full].groupby(g.m // 12).m.nunique()).round(0).astype(int)
    print(f"decisions from {c.t.min().date()} to {c.t.max().date()}, {len(c)} months; last price read {d.max().date()}")
    print("companies above 1m dollars a day (median of 63 sessions), 5 dollars and a year of prices\n" + n.to_string())
    print("liquid, but less than a year of prices (new listings): share", round(1 - g.full.sum() / g.liquid.sum(), 3))
    print("industry groups, share of rows:", g[g.full].industry.value_counts(normalize=True).round(3).to_dict())


if __name__ == "__main__":
    main()
