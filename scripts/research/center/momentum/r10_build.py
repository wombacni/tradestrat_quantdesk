# ruff: noqa: E501, E731
"""momentum-r10: the rule of round 8 on 2022 to 2026. Frame of eligible share-days with the signal, and, behind a lock, the prices of the day.

`frame(window)` knows nothing after 9:27 of the day. `prices(window, frame, word)` joins openings and closes; for the later window it asks
`lock.allowed(word)` first. Mended against round 8: results by company number of that day (no ticker), amended filings out, other sources
matched by company and by the raw close of the day before."""

import glob
import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import r10_lock as lock
import yaml
from r08_cases import il
from r08_frame import RULE, later_print, signal

from quantdesk.store import ticker_to_file

ROOT = Path(__file__).resolve().parents[4]
CFG = yaml.safe_load((ROOT / "config/research/mo_results_auction_short_later.yaml").read_text())
S = Path(os.environ.get("QUANTDESK_STORE", "/nowhere"))
R8, OUT = S / "nl_results/center/mo_r08", S / "nl_results/center/mo_r10"
RAW = S / "ext/sec_fundamentals/raw"
LIM = pd.Timestamp("2022-01-01")
SPAN = {k: tuple(pd.Timestamp(x) for x in v) for k, v in CFG["windows"].items()}
NY = lambda t: pd.to_datetime(t, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).astype("datetime64[ns]")
clock = lambda t: pd.Timedelta(t + ":00")


def shut(end, word):
    """True if prices up to `end` may not be loaded. Asks for the date, not for the name of the window."""
    return pd.Timestamp(end) >= LIM and not lock.allowed(word)


# ================================================================== known by 9:27
def numbers(member, lists, issuers, calendar, symbols):
    """Company number of each (date, label). First the number of the index list nearest in time (before the day, else after), if that company reports on the day
    or within the next 100 days UNDER THE SYMBOL the share traded under that day (calendar rows whose symbol is `as_of`). The lists often name a predecessor, dead or living under another
    symbol (old Chubb, Tegna for Gannett); then the number of the company that reported under that symbol nearest in time, within 200 days. Else the list's number, else the issuers table.
    Identity only: no result, no price is used. symbols: label, symbol, a, b (traded under it from a to before b)."""
    zf = lambda v: v.astype(str).str.zfill(10)
    lists, member = (q.assign(date=q.date.astype("datetime64[ns]")) for q in (lists, member))
    m = lists.dropna(subset=["cik"])[["date", "label", "cik"]].assign(cik=lambda v: zf(v.cik)).sort_values("date").drop_duplicates(["date", "label"])
    x = member[["date", "label"]].reset_index(drop=True).assign(i=lambda v: range(len(v))).sort_values("date")
    a, b = (pd.merge_asof(x, m, on="date", by="label", direction=d) for d in ("backward", "forward"))
    x["listed"] = a.cik.fillna(b.cik).to_numpy()
    e = calendar.assign(date=pd.to_datetime(calendar.first_tradeable_session).astype("datetime64[ns]"), cik=zf(calendar.cik)).dropna(subset=["date"]).sort_values("date")
    span = pd.Timedelta(days=200)
    y = x.merge(symbols, on="label").query("date >= a and date < b").drop_duplicates("i").sort_values("date")
    t = e[e.ticker_confidence == "as_of"][["date", "ticker", "cik"]].drop_duplicates()
    near = dict(on="date", direction="nearest", tolerance=span)
    own = pd.merge_asof(y, t.assign(hit=True), left_by=["listed", "symbol"], right_by=["cik", "ticker"], on="date", direction="forward", tolerance=pd.Timedelta(days=100)).set_index("i").hit
    other = pd.merge_asof(y, t.drop_duplicates(["date", "ticker"]), left_by="symbol", right_by="ticker", **near).set_index("i").cik
    x["alive"], x["reported"] = x.i.map(own).eq(True), x.i.map(other)
    i = issuers.dropna().drop_duplicates("primary_ticker").set_index("primary_ticker").cik
    x["cik"] = x.listed.where(x.alive).fillna(x.reported).fillna(x.listed).fillna(x.label.where(~x.label.str.contains("@")).map(zf(i)))
    return x.sort_values("i")[["date", "label", "cik"]].reset_index(drop=True)


def results(days, calendar, filings):
    """(company number, day) with results known in time: calendar rows before the open or after the close announced by 9:27; 8-K item 2.02 accepted from 16:00 of the
    session before to 9:20. Amended filings (`/A`, is_amendment) never count."""
    e = calendar[calendar.session.isin(["pre_market", "after_close"]) & ~calendar.form.astype(str).str.endswith("/A")]
    e = e.assign(date=pd.to_datetime(e.first_tradeable_session).astype("datetime64[ns]"), acc=NY(e.announced_at))
    e = e[~(e.acc > e.date + clock(CFG["known_by"]["results_announced"]))]
    k = filings[(filings.item_code == "2.02") & ~filings.is_amendment.astype(bool)]
    acc = NY(k.accepted_at)
    i = (days + clock(CFG["known_by"]["results_filed"])).searchsorted(acc)
    ok = (i > 0) & (i < len(days))
    k, acc, i = k[ok], acc[ok], i[ok]
    k = k.assign(date=days[i])[acc.to_numpy() >= (days[i - 1] + pd.Timedelta(hours=16)).to_numpy()]
    r = pd.concat([e[["cik", "date"]], k[["cik", "date"]]]).dropna()
    return r.assign(cik=r.cik.astype(str).str.zfill(10)).drop_duplicates()


def symbols_of(names):
    n = []
    for lab in names:
        f = S / "ext/alpaca_minutes/state" / f"{ticker_to_file(lab)}.json"
        parts = (json.loads(f.read_text()).get("parts") if f.exists() else None) or [[lab.split("@")[0], "2016-01-01", ""]]
        n += [(lab, s, pd.Timestamp(x), pd.Timestamp(y) if y else pd.Timestamp.max) for s, x, y in parts]
    return pd.DataFrame(n, columns=["label", "symbol", "a", "b"])


def out_days(names, days, close_before):
    """Ex-days of splits, spin-offs, special dividends and new shares, and of dividends over 0.1% of the price: announced ahead. As round 8, without its end in 2021."""
    a = pd.read_parquet(S / "ext/alpaca_daily/corporate_actions.parquet", columns=["type", "symbol", "source_symbol", "ex_date", "rate", "special"])
    a = a[a.ex_date.astype(str).between(str(days[0].date()), str(days[-1].date()))]        # as text: one row of the vendor is dated 3026
    a["date"] = pd.to_datetime(a.ex_date).astype("datetime64[ns]")
    a["symbol"] = a.symbol.where(a.symbol.notna() & (a.symbol != ""), a.source_symbol)
    cash, special = a.type == "cash_dividends", a.special.astype(str).str.lower().eq("true")
    own = a.type.str.contains("split|spin|stock_dividend|rights", case=False, na=False)
    n = symbols_of(names)
    tie = lambda q: q.merge(n, on="symbol").query("date >= a and date < b")
    ev = tie(a[own | (cash & special)])[["label", "date"]]
    m = pd.read_parquet(S / "ext/alpaca_minutes/events.parquet", columns=["ticker", "date"]).rename(columns={"ticker": "label"})
    new = pd.DataFrame([("WYN", pd.Timestamp("2018-06-01")), ("GRUB", pd.Timestamp("2021-06-15"))], columns=["label", "date"])
    dv = tie(a[cash & ~special]).groupby(["label", "date"], as_index=False).rate.sum()
    dv = dv.merge(close_before.stack().rename("yc").rename_axis(["date", "label"]).reset_index(), on=["date", "label"])
    ev = pd.concat([ev, m, new, dv[dv.rate > RULE["dividend"] * dv.yc][["label", "date"]]]).drop_duplicates()
    ev = ev[ev.date.isin(days) & ev.label.isin(names)]
    hit = np.zeros((len(days), len(names)), bool)
    hit[days.get_indexer(ev.date), pd.Index(names).get_indexer(ev.label)] = True
    return pd.DataFrame(hit, index=days, columns=names)


def frame(window):
    a, b = SPAN[window]
    ses = pd.read_parquet(S / "ext/alpaca_minutes/sessions.parquet").date
    days = pd.DatetimeIndex(ses[(ses >= a - pd.Timedelta(days=200)) & (ses <= b)])
    d = pd.read_parquet(R8 / "pre.parquet", columns=["date", "label", "pre27", "dv27", "usd"], filters=[("date", ">=", days[0]), ("date", "<=", b)])
    names = sorted(d.label.unique())
    P = {}
    for f in ("close", "price", "low", "suspect"):
        t = pd.read_parquet(S / f"ext/us_panel/{f}.parquet", filters=[("date", ">=", days[0]), ("date", "<=", b)])
        P[f] = (t if t.index.name == "date" else t.set_index("date")).reindex(index=days, columns=names).astype("float64")
    wide = lambda c: d.pivot(index="date", columns="label", values=c).reindex(index=days, columns=names)
    grp = il.members(days).reindex(index=days, columns=names, fill_value=0)
    out = out_days(names, days, P["price"].shift(1))
    z = signal(wide("pre27"), wide("dv27"), wide("usd"), P["price"], P["close"], P["low"], P["suspect"], grp, out, days)
    z = z[(z.date >= a) & (z.date <= b)]
    lists = pd.read_parquet(S / "ext/us_smid_universe/clean/membership.parquet", columns=["date", "label", "cik"])
    lists["date"] = pd.to_datetime(lists.date).astype("datetime64[ns]")
    iss = pd.read_parquet(glob.glob(str(RAW / "ZipLime__security-master/data/issuers/*.parquet"))[0], columns=["cik", "primary_ticker"])
    z["date"] = z.date.astype("datetime64[ns]")
    cal = pd.read_parquet(sorted((RAW / "ZipLime__earnings-calendar/data").rglob("*.parquet"))[0], columns=["cik", "ticker", "ticker_confidence", "form", "session", "first_tradeable_session", "announced_at"])
    z = z.merge(numbers(z, lists, iss, cal, symbols_of(names)), on=["date", "label"], how="left")
    fil = pd.concat([pd.read_parquet(p, columns=["cik", "item_code", "is_amendment", "accepted_at"], filters=[("item_code", "==", "2.02")]) for p in sorted(glob.glob(str(RAW / "ZipLime__sec-8k-events/data/items/*.parquet")))], ignore_index=True)
    r = results(days, cal, fil).assign(res=True)
    z = z.merge(r, on=["cik", "date"], how="left")
    z["res"] = z.res.eq(True)
    return z.sort_values(["date", "label"], ignore_index=True)


# ================================================================== other sources: the same company, by the close of the day before
def same_company(z, lines, within):
    """For each (date, label, cik, yc) the line of the other source with the same company number or the same letters whose raw close of the day before is nearest ours,
    and within `within`; at most one. lines: date, ticker, cik, before, plus whatever is wanted."""
    x = z[["date", "label", "cik", "yc"]].reset_index()
    x["short"] = x.label.str.split("@").str[0]
    c = pd.concat([x.dropna(subset=["cik"]).merge(lines, on=["date", "cik"]), x.merge(lines.drop(columns="cik"), left_on=["date", "short"], right_on=["date", "ticker"])], ignore_index=True)
    c["off"] = (c.before / c.yc - 1).abs()
    c = c[c.off <= within].sort_values(["index", "off", "ticker"]).drop_duplicates("index").set_index("index")
    return c.drop(columns=["date", "label", "cik", "yc", "short"]).reindex(z.index)


def bought(window, word=None):
    """Bought data: raw close of the day before (known), exchange, company number; the day's opening only with the word of the head for the later window."""
    a, b = SPAN[window]
    cols = ["ticker", "date", "open", "close", "closeunadj"]
    if shut(b, word):
        cols = ["ticker", "date", "closeunadj"]
    d = pd.read_parquet(S / "ext/sharadar/clean/stocks.parquet", columns=cols, filters=[("date", ">=", a - pd.Timedelta(days=10)), ("date", "<=", b)]).sort_values(["ticker", "date"])
    d["date"] = pd.to_datetime(d.date).astype("datetime64[ns]")
    d["before"] = d.groupby("ticker").closeunadj.shift(1)
    if "open" in d:
        d["bought"] = d.open * d.closeunadj / d.close
    t = pd.read_parquet(S / "ext/sharadar/clean/tickers.parquet", columns=["table", "ticker", "exchange", "secfilings"])
    t = t[t.table == "stocks"].drop_duplicates("ticker").set_index("ticker")
    d["exch"] = d.ticker.map(t.exchange).map({"NASDAQ": "Nasdaq", "NYSE": "NYSE"}).fillna("other")
    d["cik"] = d.ticker.map(t.secfilings.astype(str).str.extract(r"CIK=(\d+)")[0].str.zfill(10))
    d["ticker"] = d.ticker.str.replace(".", "-", regex=False)
    return d.drop(columns=[c for c in ("open", "close", "closeunadj") if c in d])


def crosses(window, word=None):
    """Nasdaq-100 auctions of the exchange. `before` = its closing auction of the day before."""
    a, b = SPAN[window]
    k = pd.read_parquet(S / "ext/databento/crosses.parquet", columns=["date", "ticker", "open_cross", "close_cross", "official"], filters=[("date", ">=", a - pd.Timedelta(days=10)), ("date", "<=", b)])
    k["date"] = k.date.astype("datetime64[ns]")
    k = k[k.official].drop_duplicates(["ticker", "date"]).sort_values(["ticker", "date"])
    k["before"], k["has"] = k.groupby("ticker").close_cross.shift(1), k.open_cross > 0
    if shut(b, word):
        k = k.drop(columns=["open_cross", "close_cross"])
    return k.drop(columns="official").assign(cik=None)


def _first_bar(job):
    label, a, b, word = job
    if b >= LIM:
        lock.require(word)
    out = []
    for y in range(a.year, b.year + 1):
        f = S / "ext/alpaca_minutes/bars" / ticker_to_file(label) / f"{y}.parquet"
        if f.exists():
            d = pq.read_table(f, columns=["ts", "open"], filters=[("ts", ">=", a), ("ts", "<", b + pd.Timedelta(days=1))]).to_pandas().sort_values("ts")
            m = d.ts.dt.hour * 60 + d.ts.dt.minute
            d = d[(m >= 570) & (m < 960)]
            out.append(pd.DataFrame({"date": d.ts.dt.normalize(), "first_bar": d.open}).drop_duplicates("date"))
    return pd.concat(out, ignore_index=True).assign(label=label) if out else None


def fingerprint(c):
    """Number of cases, of days, and a sum over date and label."""
    t = "\n".join(sorted(c.date.dt.strftime("%Y-%m-%d") + " " + c.label.astype(str)))
    return len(c), c.date.nunique(), hashlib.sha256(t.encode()).hexdigest()[:16]


# ================================================================== the prices of the day (locked for the later window)
def choose(z):
    """Opening price used, its source, the closing price used, by the order of the settings. Never by size or direction."""
    z = z.copy()
    z["exchange"] = z.exch.where(z.exch.isin(["NYSE", "Nasdaq"]), CFG["unknown_exchange"])
    z["source"], z["opening"] = None, np.nan
    for n in CFG["opening"]:
        q = z.opening.isna() & (z[n + "_px"] > 0)
        z.loc[q, "opening"], z.loc[q, "source"] = z[n + "_px"][q], n
    z["closing"] = z.exchange_close.where(z.exchange_close > 0, z.daily_close)
    return z


def deduction(z):
    f = lambda s, e: 0. if s == "exchange" else float(CFG["deduct_bp"][s][e])
    return pd.Series([f(s, e) if s else np.nan for s, e in zip(z.source, z.exchange, strict=True)], z.index)


def prices(window, z, word=None, official=False):
    """`official`: 2017 to 2021 with the auctions of every exchange (round 8); else the prices the later years have, in the same order."""
    a, b = SPAN[window]
    if b >= LIM or z.date.max() >= LIM:
        lock.require(word)
    sh, cr = same_company(z, bought(window, word), CFG["match"]["close_within"]), same_company(z, crosses(window, word), CFG["match"]["close_within"])
    z = z.assign(bought_px=sh.bought, exch=sh.exch, exchange_px=cr.open_cross, exchange_close=cr.close_cross)
    with ProcessPoolExecutor(2) as pool:
        f = pd.concat([x for x in pool.map(_first_bar, [(n, a, b, word) for n in sorted(z.label.unique())], chunksize=8) if x is not None], ignore_index=True)
    z = z.merge(f.rename(columns={"first_bar": "first_bar_px"}), on=["date", "label"], how="left")
    p = pd.read_parquet(S / "ext/us_panel/price.parquet", filters=[("date", ">=", a), ("date", "<=", b)])
    p = p if p.index.name == "date" else p.set_index("date")
    nxt = p.bfill(limit=20).shift(-1)                                         # no close that day: the next one within 20 sessions
    long = lambda t, n: t.stack().rename(n).rename_axis(["date", "label"]).reset_index()
    z = z.merge(long(p, "daily_close"), on=["date", "label"], how="left").merge(long(nxt, "next_close"), on=["date", "label"], how="left")
    z["late_exit"] = z.daily_close.isna() & ~(z.exchange_close > 0)
    z["daily_close"] = z.daily_close.fillna(z.next_close)
    if window == "old":
        o = later_print(pd.read_parquet(R8 / "auctions.parquet"))
        z = z.merge(o[["label", "date", "o_px", "o_ex", "o_min", "exit", "c_px"]], on=["label", "date"], how="left")
        if official:
            z = z.assign(exchange_px=z.o_px, exchange_close=z.exit)
    return choose(z)
