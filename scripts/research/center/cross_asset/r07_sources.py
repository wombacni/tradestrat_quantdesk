# ruff: noqa: E501
"""Do two free lists of notices name the same coins at the same time? Dates and names only; price columns are not parsed."""

import io
import os
import re
import sys
import urllib.request

import pandas as pd

RAW = "https://raw.githubusercontent.com/"
FILES = {
    "web3coverage": ("web3coverage/web3-open-data/HEAD/korea-exchange-listings/listings.csv", ["exchange", "symbol", "listing_date"]),
    "cryptomarkets": ("cryptomarkets-cc/crypto-new-listings/HEAD/data/listings.csv", ["published_utc", "exchange", "assets", "market", "title"]),
    "newcoinlistings": ("pianist161/crypto-exchange-listings/main/listings.csv", ["exchange", "ticker", "kind", "market", "announced_at"]),
}
t = pd.read_parquet(os.environ["QUANTDESK_STORE"] + "/ext/ca_listing_dates/dates.parquet")
t = t[(t.source == "ticklisting") & t.kind.isin(["listing", "trading-start", "pair-added"])]
t = t.assign(time=pd.to_datetime(t.notice_time_utc, utc=True))
print("TickListing, listings of 2025 and 2026 by how the time is known")
print(t[t.first_day_utc >= "2025"].groupby(["venue", t.first_day_utc.str[:4], "time_basis"]).size().to_string())


def pull(name):
    path, cols = FILES[name]
    keep = f"{sys.argv[1]}/{name}.csv"
    if not os.path.exists(keep):
        q = urllib.request.Request(RAW + path, headers={"User-Agent": "research-client"})
        pd.read_csv(io.BytesIO(urllib.request.urlopen(q, timeout=60).read()), usecols=cols, dtype=str).to_csv(keep, index=False)
    x = pd.read_csv(keep, dtype=str)
    x["venue"] = x.exchange.str.lower()
    return x[x.venue.isin(["upbit", "bithumb"])]


w = pull("web3coverage").rename(columns={"symbol": "coin"})
w["time"] = pd.to_datetime(w.listing_date, utc=True)
c = pull("cryptomarkets")
c = c[c.market.eq("spot")].assign(coin=lambda d: d.assets.map(lambda s: re.split(r"[ ,;|]+", str(s)))).explode("coin")
c["time"] = pd.to_datetime(c.published_utc, utc=True, format="mixed")
n = pull("newcoinlistings")
n = n[n.kind.eq("spot") & n.announced_at.notna()].rename(columns={"ticker": "coin"})
n["time"] = pd.to_datetime(n.announced_at, utc=True, format="mixed")
last = t.time.max()
for name, x in (("web3coverage (days only)", w), ("cryptomarkets", c), ("newcoinlistings", n)):
    x = x[(x.time <= last) & (x.time >= "2025-01-01")]
    for v, g in x.groupby("venue"):
        a = t[t.venue == v]
        off = []
        for r in g.itertuples():
            d = (a[a.coin == r.coin].time - r.time).abs()
            off.append(d.min().total_seconds() / 60 if len(d) else float("nan"))
        o = pd.Series(off)
        near = o[o < 3 * 1440]
        print(f"{name:26s} {v:8s} {g.time.min().date()} to {g.time.max().date()} entries {len(g):4d}, also in TickListing within 3 days {len(near):4d};"
              f" minutes apart: middle {near.median():.1f}, nine tenths below {near.quantile(0.9):.1f}, more than 60: {int((near > 60).sum())}")
        span = a[(a.time >= g.time.min()) & (a.time <= g.time.max()) & ~a.coin.isin(g.coin)]
        print(f"{'':36s}in TickListing but not there: {span.coin.nunique()} coins")
