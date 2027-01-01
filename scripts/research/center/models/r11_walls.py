"""models-r11: the cheap questions to the walls, counts only. No return of a rule; no price after 31 December 2021.

C  reverse splits: what one share bought before it is worth after rounding up, in dollars a year (counts of splits also after 2021)
H  closing funds: how many, dollars traded in their last ten sessions
K  lines no fund index holds (bonds of 25 dollars, units, notes): how many, dollars a day
"""
# ruff: noqa: E501 (long report strings)
import os
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

S = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean"
END = pd.Timestamp("2021-12-31")


def days(table: str, tickers: set, start="2009-01-01", columns=("ticker", "date", "volume", "closeunadj")) -> pd.DataFrame:
    f = [("date", ">=", pd.Timestamp(start)), ("date", "<=", END), ("ticker", "in", sorted(tickers))]
    d = pq.read_table(S / f"{table}.parquet", columns=list(columns), filters=f).to_pandas()
    return d.assign(date=pd.to_datetime(d.date).astype("datetime64[ns]"))


if __name__ == "__main__":
    t = pd.read_parquet(S / "tickers.parquet")
    a = pd.read_parquet(S / "actions.parquet")
    a["date"] = pd.to_datetime(a.date).astype("datetime64[ns]")
    common = set(t[(t.table == "stocks") & t.category.str.contains("Common")].ticker)
    r = a[(a.action == "split") & (a.value < 0.999) & a.ticker.isin(common)].drop_duplicates(["ticker", "date"])
    print("C reverse splits of common shares by year:", r.groupby(r.date.dt.year).size().loc[2009:].to_dict())
    print("  ratio (old for one new), middle by year:", (1 / r.value).groupby(r.date.dt.year).median().round(0).loc[2009:].to_dict())
    d = days("stocks", set(r.ticker)).sort_values("date")
    d["usd"] = d.volume * d.closeunadj
    # price on the day before the split and on the day it takes effect, as traded
    r = r[(r.date >= "2009-02-01") & (r.date <= END)].sort_values("date")
    before = pd.merge_asof(r, d[["ticker", "date", "closeunadj"]], on="date", by="ticker", allow_exact_matches=False, tolerance=pd.Timedelta("7D"))
    r = before.rename(columns={"closeunadj": "pre"})
    r = pd.merge_asof(r, d[["ticker", "date", "closeunadj"]], on="date", by="ticker", direction="forward", tolerance=pd.Timedelta("7D")).dropna(subset=["pre", "closeunadj"])
    r["gift"] = r.pre * (1 / r.value - 1)          # value of one new share at the old price, less the one old share paid
    y = r.groupby(r.date.dt.year)
    print("  with prices:", y.size().to_dict())
    print("  gift of one rounded-up share, middle, dollars:", y.gift.median().round(1).to_dict())
    print("  all gifts of a year, each capped at 50 dollars:", y.gift.apply(lambda x: x.clip(upper=50).sum()).round(0).to_dict())
    f = t[(t.table == "funds")].drop_duplicates("ticker")
    f = f.assign(last=pd.to_datetime(f.lastpricedate))
    dead = f[(f.isdelisted == "Y") & f.category.isin(["ETF", "ETN"]) & (f["last"] >= "2010-01-01") & (f["last"] <= "2021-12-01")]
    print("H closed funds by last day:", dead.groupby(dead["last"].dt.year).size().to_dict())
    d = days("funds", set(dead.ticker)).sort_values("date")
    d["usd"] = d.volume * d.closeunadj
    tail = d.groupby("ticker").tail(10).groupby("ticker").usd.agg(["mean", "median"])
    print("  dollars a day in the last ten sessions, quarters of the funds:", tail["mean"].quantile([.25, .5, .75]).round(-2).to_dict())
    k = f[f.category.isin(["ETD", "UNIT", "ETN"])]
    d = days("funds", set(k.ticker), "2019-01-01").merge(k[["ticker", "category"]], on="ticker")
    d["usd"] = d.volume * d.closeunadj
    m = d.groupby(["category", "ticker"]).agg(usd=("usd", "mean"), price=("closeunadj", "median"), n=("usd", "size"))
    print("K lines with prices 2019 to 2021:", m.groupby("category").size().to_dict(), "| dollars a day, quarters:\n", m.groupby("category").usd.quantile([.25, .5, .75]).round(-2).unstack())
    d = days("funds", set(k[k.category == "ETD"].ticker), "2005-01-01")
    print("  bonds of 25 dollars with a price, by year:", d.groupby(d.date.dt.year).ticker.nunique().to_dict())
