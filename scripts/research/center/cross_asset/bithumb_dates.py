"""Dates of the first won market at Bithumb against the age of the Binance perpetual. Dates only.

No request goes to any Bithumb address (403 on 29 December 2026; its terms also bar copying
without consent). The dates are notice dates from open collections.

    python bithumb_dates.py load    # once; writes dates.parquet and provenance.jsonl to
                                    # ext/ca_listing_dates/
    python bithumb_dates.py count   # reads only the store
"""

import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext"
OUT = STORE / "ca_listing_dates"
API = "https://ticklisting.com/api/v1/announcements"
RAW = "https://raw.githubusercontent.com/"
AGENT = {"User-Agent": "research-client"}
KST = "Asia/Seoul"

# coin at Bithumb -> other names of the SAME coin's perpetual (renames, swaps of 1 to 1 or 1 to n)
ALIAS = {
    "RENDER": ["RNDR"],
    "POL": ["MATIC"],
    "S": ["FTM"],
    "KAIA": ["KLAY"],
    "BEAM": ["BEAMX"],
    "RON": ["RONIN"],
    "BTT": ["BTTC"],
    "A": ["EOS"],
    "SKY": ["MKR"],
}
# same symbol, another asset: (coin, perpetual name) pairs that must not be matched
NOT_SAME = {("LUNA", "LUNA"): "2022-05-28"}  # from this day LUNA is the new chain (perp LUNA2)

# not a first won market, found by hand: ACE has traded at Bithumb since 18 December 2023; the
# collection entry of 11 December 2026 is the restart after a halt (etnews 20261123000091)
FALSE_FIRST = [("ACE", "2026-12-11")]


def fetch(url, log):
    """One request, logged; any refusal ends the run."""
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60) as r:
        body = r.read()
        log.append(
            {
                "url": url,
                "read_utc": datetime.now(UTC).isoformat(timespec="seconds"),
                "status": r.status,
                "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
            }
        )
    time.sleep(4)
    return body


def table(url, cols, log):
    """A CSV with only the named columns; price columns are never parsed."""
    return pd.read_csv(io.BytesIO(fetch(url, log)), usecols=cols, dtype=str)


def row(venue, coin, quote, when, basis, kind, source, url="", title="", day_only=False):
    t = pd.Timestamp(when)
    t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    return {
        "venue": venue,
        "coin": str(coin).strip().upper(),
        "quote": quote,
        "first_day_utc": t.strftime("%Y-%m-%d"),
        "first_day_kst": t.strftime("%Y-%m-%d") if day_only else str(t.tz_convert(KST).date()),
        "notice_time_utc": None if day_only else t.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "time_basis": basis,
        "kind": kind,
        "source": source,
        "official_url": url if isinstance(url, str) else "",
        "title": title if isinstance(title, str) else "",
    }


def load():
    if (OUT / "dates.parquet").exists():
        sys.exit("dates.parquet exists; nothing is overwritten")
    log, rows = [], []
    for venue in ("bithumb", "upbit"):
        cursor, pages = None, 0
        while pages < 30:
            url = f"{API}?venue={venue}&limit=100" + (f"&cursor={cursor}" if cursor else "")
            d = json.loads(fetch(url, log))
            for x in d["data"]:
                for coin in x["tickers"]:
                    rows.append(
                        row(
                            venue,
                            coin,
                            "+".join(x["quotes"]),
                            x["announced_at"],
                            x["time_basis"],
                            x["kind"],
                            "ticklisting",
                            x["official_url"],
                            x["official_title"],
                        )
                    )
            cursor, pages = d.get("next_cursor"), pages + 1
            if not cursor:
                break

    x = table(
        RAW + "pianist161/crypto-exchange-listings/main/listings.csv",
        ["exchange", "ticker", "kind", "market", "title", "announcement_url", "announced_at"],
        log,
    )
    for r in x[x.exchange.str.lower().eq("bithumb") & x.announced_at.notna()].itertuples():
        rows.append(
            row(
                "bithumb",
                r.ticker,
                "KRW" if "KRW" in str(r.market) else "",
                r.announced_at,
                "collection",
                "listing" if r.kind == "spot" else r.kind,
                "newcoinlistings",
                r.announcement_url,
                r.title,
            )
        )
    x = table(
        RAW + "cryptomarkets-cc/price-after-listing/HEAD/data/price-after-listing.csv",
        ["exchange", "event", "coin", "published_utc", "notice"],
        log,
    )
    for r in x[x.exchange.str.lower().eq("bithumb")].itertuples():
        kind = "listing" if r.event == "listing" else "delisting"
        rows.append(
            row(
                "bithumb",
                r.coin,
                "",
                r.published_utc,
                "collection",
                kind,
                "price-after-listing",
                r.notice,
            )
        )
    x = table(
        RAW + "cryptomarkets-cc/crypto-new-listings/HEAD/data/listings.csv",
        ["published_utc", "exchange", "assets", "market", "title", "notice"],
        log,
    )
    for r in x[x.exchange.str.lower().eq("bithumb") & x.market.eq("spot")].itertuples():
        for coin in re.split(r"[ ,;|]+", str(r.assets)):
            quote = "KRW" if re.search("KRW|원화", str(r.title)) else ""
            rows.append(
                row(
                    "bithumb",
                    coin,
                    quote,
                    r.published_utc,
                    "collection",
                    "listing",
                    "crypto-new-listings",
                    r.notice,
                    r.title,
                )
            )
    x = table(
        RAW + "web3coverage/web3-open-data/HEAD/korea-exchange-listings/listings.csv",
        ["exchange", "symbol", "name", "listing_date"],
        log,
    )
    for r in x[x.exchange.str.lower().eq("bithumb")].itertuples():
        rows.append(
            row(
                "bithumb",
                r.symbol,
                "KRW",
                r.listing_date,
                "first trading day (collection)",
                "listing",
                "web3coverage",
                title=r.name,
                day_only=True,
            )
        )

    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(OUT / "dates.parquet", index=False)
    with open(OUT / "provenance.jsonl", "x") as f:
        f.writelines(json.dumps(x) + "\n" for x in log)
    print(len(rows), "rows,", len(log), "requests")


def perps():
    """Stretches of days with a trade, per USDT perpetual. Reads time and trade count only.

    A symbol can be used a second time (LIT) and the archive can go on with empty bars after a
    delisting, so a stretch ends at a week without trades.
    """
    um = STORE / "crypto_archive/raw/data/futures/um"
    stamps = {}
    for f in um.glob("*/klines/*USDT/1d/*.zip"):
        name = f.name.split("USDT-1d-")[0]
        with zipfile.ZipFile(f) as z, z.open(z.namelist()[0]) as h:
            for line in h.read().splitlines():
                x = line.split(b",")
                if x[0].isdigit() and int(x[8]) > 0:
                    stamps.setdefault(name, set()).add(int(x[0]))
    out = {}
    for name, v in stamps.items():
        days = pd.to_datetime(sorted(v), unit="ms").normalize()
        parts = [[days[0], days[0]]]
        for d in days[1:]:
            if (d - parts[-1][1]).days > 7:
                parts.append([d, d])
            parts[-1][1] = d
        out[name] = parts
    return out


def base(symbol):
    return re.sub(r"^(1000000|1000(?=[A-Z])|1M(?=BABY))", "", symbol)


def state(coin, day, perp):
    """'old' (perp at least 30 days), 'young', or 'none' (no perp yet, or ended)."""
    names = {coin, *ALIAS.get(coin, [])}
    if coin == "LUNA":
        names = {"LUNA2"} if day >= pd.Timestamp(NOT_SAME["LUNA", "LUNA"]) else {"LUNA"}
    # the symbol itself first; a 1000X name only without a plain one (BOB is not 1000000BOB)
    exact = [n for n in perp if n in names] or [n for n in perp if base(n) in names]
    hits = [
        (first, name)
        for name in exact
        for first, last in perp[name]
        if first <= day <= last + pd.Timedelta(days=3)
    ]
    if not hits:
        return "none", "", None
    first, name = min(hits)
    age = (day - first).days
    return ("old" if age >= 30 else "young"), name, age


def firsts(d):
    """Earliest won notice of each coin at Bithumb, with what was said about the coin before."""
    b = d[d.venue == "bithumb"].copy()
    new = b.kind.isin(["listing", "pair-added", "trading-start"])
    # no quote given: kept as won unless the title names the bitcoin market only
    won = b["quote"].str.contains("KRW") | (b["quote"].eq("") & ~b.title.str.contains("BTC 마켓"))
    ev = b[new & won].sort_values(["first_day_utc", "source"]).drop_duplicates("coin").copy()
    for coin, day in FALSE_FIRST:
        ev = ev[~(ev.coin.eq(coin) & ev.first_day_utc.eq(day))]
    old = b[~new | ~won]
    seen = []
    for r in ev.itertuples():
        e = old[(old.coin == r.coin) & (old.first_day_utc < r.first_day_utc)]
        seen.append(",".join(sorted(set(e.kind))))
    ev["earlier"] = seen
    ev["day"] = pd.to_datetime(ev.first_day_utc)
    return ev


def upbit_first():
    bars, notices = {}, {}
    for f in (STORE / "upbit_daily_full").glob("*.parquet"):
        i = pd.read_parquet(f, columns=[]).index
        a = (i.tz_localize(None) if i.tz is not None else i).min().normalize()
        if a > pd.Timestamp("2021-01-10"):
            bars[f.stem] = a
    d = pd.read_parquet(OUT / "dates.parquet")
    u = d[(d.venue == "upbit") & d.kind.isin(["listing", "trading-start", "pair-added"])]
    u = u[u["quote"].str.contains("KRW") | u["quote"].eq("")]
    for coin, g in u.groupby("coin"):
        notices[coin] = pd.Timestamp(g.first_day_utc.min())
    return bars, notices


def near(coin, day, first):
    return coin in first and abs((first[coin] - day).days) <= 7


def count():
    d = pd.read_parquet(OUT / "dates.parquet")
    perp = perps()
    print("perpetuals with daily files", len(perp))
    ev = firsts(d)
    ev = ev[ev.day >= "2020-01-01"]
    st = [state(r.coin, r.day, perp) for r in ev.itertuples()]
    ev["state"], ev["perp"], ev["age"] = zip(*st, strict=True)
    ev["year"] = ev.day.dt.year
    bars, notices = upbit_first()
    ev["upbit_bar"] = [near(r.coin, r.day, bars) for r in ev.itertuples()]
    ev["upbit_any"] = [
        near(r.coin, r.day, bars) or near(r.coin, r.day, notices) for r in ev.itertuples()
    ]
    years = range(2020, 2027)
    print(pd.crosstab(ev.year, ev.state).reindex(years, fill_value=0).to_string())
    for label, a in [
        ("perp >= 30 days", ev[ev.state == "old"]),
        ("... and never named earlier", ev[(ev.state == "old") & ev.earlier.eq("")]),
    ]:
        print("\n##", label)
        for col in ("upbit_bar", "upbit_any"):
            left = a[~a[col]]
            t = pd.DataFrame(
                {
                    "cases": a.groupby("year").size(),
                    "days": a.groupby("year").day.nunique(),
                    "at_upbit": a[a[col]].groupby("year").size(),
                    "left": left.groupby("year").size(),
                    "left_days": left.groupby("year").day.nunique(),
                }
            )
            t = t.reindex(years).fillna(0).astype(int)
            print(col, "\n", t.to_string())
            print(
                "total",
                len(a),
                "days",
                a.day.nunique(),
                "upbit",
                int(a[col].sum()),
                "left",
                len(left),
                "left days",
                left.day.nunique(),
                "| to 2024",
                int((left.year <= 2024).sum()),
                "2025-26",
                int((left.year >= 2025).sum()),
                "after 2026-06-15",
                int((left.day > "2026-06-15").sum()),
            )
    print("\nearlier notices:", ev[ev.earlier != ""][["coin", "first_day_utc", "earlier"]].values)
    old = ev[ev.state == "old"].sort_values("day")
    old = old[["first_day_utc", "coin", "perp", "age", "source", "upbit_any", "title"]]
    other_day = d[(d.venue == "bithumb") & (d.first_day_utc != d.first_day_kst)]
    print("\nnotice on another day in Korea than in UTC:", len(other_day), "rows")
    if "--list" in sys.argv:
        print(old.to_string(index=False))


if __name__ == "__main__":
    {"load": load, "count": count}[sys.argv[1]]()
