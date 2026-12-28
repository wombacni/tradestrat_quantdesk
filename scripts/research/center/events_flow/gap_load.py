# ruff: noqa: E501, E731, B023
"""The readers of `ef_gap_auction`. First half: what is known by 9:27 of the day (may be read before the freeze). Second half: auctions, minute
bars after the opening, closes; everything that holds a price after the opening asks for the freeze first (gap_common.guard).

Every reader takes `cut`: nothing known only after that moment is read. The look-ahead test runs the first half with cut = 9:27 of a day and
compares with the full read. No reader returns a row from 2022 on."""

import glob
import json
import os
from concurrent.futures import ProcessPoolExecutor

import gap_common as g
import gap_prints as pr
import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

from quantdesk.store import ticker_to_file

NY = "America/New_York"
T927, T920 = g.minute(g.CFG["signal"]["price_seen_by"]), g.minute(g.CFG["signal"]["shown_seen_by"])
KNOWN = pd.Timedelta(minutes=g.minute(g.CFG["signal"]["results_known_by"]))
CLOSE = pd.Timedelta(hours=16)
PROCS = 2


def end(cut) -> pd.Timestamp:
    """First moment that is not read."""
    return g.LIM if cut is None else min(pd.Timestamp(cut), g.LIM)


# ================================================================== known by 9:27

def sessions() -> pd.DataFrame:
    c = pd.read_parquet(g.store() / "ext/alpaca_minutes/sessions.parquet", columns=["date", "early_close"])
    return c[c.date < g.LIM].set_index("date").sort_index()


def members(days: pd.DatetimeIndex) -> pd.DataFrame:
    """date, label, grp (1 S&P 500 or Nasdaq-100, 2 S&P 400, 3 S&P 600; the larger list wins), ndx. Names and dates only."""
    made = g.store() / "members_made.parquet"
    if made.exists():
        m = pd.read_parquet(made)
        g.guard(m.label)
        return m
    import sys

    sys.path.insert(0, str(g.ROOT / "scripts/research/search/intraday_stocks"))
    import lib as il

    from quantdesk import universes

    m = il.members(days).stack()
    m = m[m > 0].rename("grp").rename_axis(["date", "label"]).reset_index()
    n = universes.interval_mask(universes.intervals("ndx100"), days).stack()
    n = n[n].rename("ndx").rename_axis(["date", "label"]).reset_index()
    m = m.merge(n, on=["date", "label"], how="left")
    m["ndx"] = m.ndx.notna()
    return m


def panel(fields, labels, cut=None) -> dict[str, pd.DataFrame]:
    """Wide tables of us_panel; a day counts as known after its close, so the day of the cut is left out."""
    have = set(ds.dataset(g.store() / "ext/us_panel/price.parquet").schema.names)
    cols = [x for x in labels if x in have]
    out = {}
    for f in fields:
        t = pd.read_parquet(g.store() / f"ext/us_panel/{f}.parquet", columns=[*cols, "date"], filters=[("date", "<", end(cut).normalize())])
        t = t if t.index.name == "date" else t.set_index("date")
        g.before_end(t.index)
        out[f] = t[cols].astype("float64")
    return out


def names_of(label: str) -> list[tuple]:
    """(symbol, first, stop) under which the company traded, from the state of the minute loader; else the label itself."""
    f = g.store() / "ext/alpaca_minutes/state" / f"{ticker_to_file(label)}.json"
    parts = (json.loads(f.read_text()).get("parts") if f.exists() else None) or [[label.split("@")[0], "2016-01-01", ""]]
    return [(s, pd.Timestamp(a), pd.Timestamp(b) if b else pd.Timestamp.max) for s, a, b in parts]


def actions(labels, cut=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(events, dividends) by label and ex-day. An ex-day is announced before; actions with an ex-day after the day of the cut are not read."""
    last = min(end(cut), g.LIM - pd.Timedelta(seconds=1)).normalize()
    a = pd.read_parquet(g.store() / "ext/alpaca_daily/corporate_actions.parquet", columns=["type", "symbol", "source_symbol", "ex_date", "rate", "special"])
    a["date"] = pd.to_datetime(a.ex_date, errors="coerce")
    a = a[a.date <= last]
    a["symbol"] = a.symbol.where(a.symbol.notna() & (a.symbol != ""), a.source_symbol)
    cash = a.type == "cash_dividends"
    special = cash & a.special.astype(str).str.lower().eq("true")            # stored as text
    own = a.type.str.contains("split|spin|stock_dividend|rights", case=False, na=False)
    n = pd.DataFrame([(lab, s, x, y) for lab in labels for s, x, y in names_of(lab)], columns=["label", "symbol", "a", "b"])

    def by_label(q):
        q = q.merge(n, on="symbol")
        return q[(q.date >= q.a) & (q.date < q.b)]

    ev = by_label(a[own | special])[["label", "date"]]
    m = pd.read_parquet(g.store() / "ext/alpaca_minutes/events.parquet", columns=["ticker", "date"]).rename(columns={"ticker": "label"})
    m = m[(m.date <= last) & m.label.isin(set(labels))]
    new = pd.DataFrame([(k, pd.Timestamp(v)) for k, v in g.BLD["universe"]["new_share_days"].items()], columns=["label", "date"])
    ev = pd.concat([ev, m, new[(new.date <= last) & new.label.isin(set(labels))]]).drop_duplicates()
    dv = by_label(a[cash & ~special]).groupby(["label", "date"], as_index=False).rate.sum()
    g.before_end(ev.date)
    return ev, dv


def _pre(job):
    """Last trade of the morning by 9:27 and by 9:20: close of the last bar that ended by then, from 4:00 on. Later bars are never loaded."""
    label, stop = job
    folder = g.store() / "ext/alpaca_minutes/bars" / ticker_to_file(label)
    files = [str(folder / f"{y}.parquet") for y in range(g.START.year, g.END.year + 1) if (folder / f"{y}.parquet").exists()]
    if not files:
        return None
    t = pc.field("ts")
    m = pc.add(pc.multiply(pc.hour(t), 60), pc.minute(t))
    b = ds.dataset(files).to_table(columns=["ts", "close"], filter=(t < pc.scalar(stop)) & (m >= 240) & (m < T927)).to_pandas()
    g.before_end(b.ts)
    b["date"], b["m"] = b.ts.dt.normalize(), b.ts.dt.hour * 60 + b.ts.dt.minute + 1       # minute in which the bar has ended
    b = b.sort_values("ts")
    r = None
    for name, by in (("927", T927), ("920", T920)):
        q = b[b.m <= by].drop_duplicates("date", keep="last").set_index("date")
        q = pd.DataFrame({f"pre_{name}": q.close, f"age_{name}": (by - q.m).astype(float)})
        r = q if r is None else r.join(q, how="outer")
    return r.rename_axis("date").reset_index().assign(label=label)


def premarket(labels, cut=None) -> pd.DataFrame:
    """Kept in the store after the first full read (own folder)."""
    keep = g.out() / "pre.parquet"
    if cut is None and keep.exists():
        return pd.read_parquet(keep)
    jobs = [(x, end(cut)) for x in labels]
    if len(jobs) > 40:
        with ProcessPoolExecutor(PROCS) as ex:
            r = [x for x in ex.map(_pre, jobs, chunksize=8) if x is not None]
    else:
        r = [x for x in map(_pre, jobs) if x is not None]
    r = pd.concat(r, ignore_index=True)
    g.before_end(r.date)
    if cut is None:
        r.to_parquet(keep, compression="zstd", index=False)
    return r


RAW = "ext/sec_fundamentals/raw"


def company_numbers(labels) -> pd.DataFrame:
    """label, cik: from the membership lists; for labels they do not hold, the security master by ticker."""
    m = pd.read_parquet(g.store() / "ext/us_smid_universe/clean/membership.parquet", columns=["label", "cik"]).dropna()
    m = m.assign(cik=m.cik.astype(str).str.zfill(10)).drop_duplicates()
    issuers = glob.glob(str(g.store() / RAW / "ZipLime__security-master/data/issuers/*.parquet"))
    if issuers:
        i = pd.read_parquet(issuers[0], columns=["cik", "primary_ticker"]).rename(columns={"primary_ticker": "label"})
        i["cik"] = i.cik.astype(str).str.zfill(10)
        m = pd.concat([m, i[i.label.isin(set(labels) - set(m.label))][["label", "cik"]]])
    return m[m.label.isin(set(labels))].drop_duplicates()


def new_york(t: pd.Series) -> pd.Series:
    return pd.to_datetime(t, utc=True).dt.tz_convert(NY).dt.tz_localize(None).astype("datetime64[ns]")


def filings(labels, cut=None) -> pd.DataFrame:
    """8-K filings (no amendments) by label with the time of acceptance in New York and whether they carry results (item 2.02)."""
    out = []
    for p in sorted(glob.glob(str(g.store() / RAW / "ZipLime__sec-8k-events/data/items/*.parquet"))):
        out.append(pd.read_parquet(p, columns=["accession_no", "cik", "item_code", "is_amendment", "accepted_at", "filing_date"],
                                   filters=[("filing_date", ">=", (g.START - pd.Timedelta(days=60)).date()), ("filing_date", "<=", g.END.date())]))
    n = pd.concat(out, ignore_index=True)
    n = n[~n.is_amendment.astype(bool)]
    n["acc"] = new_york(n.accepted_at)
    n = n[n.acc < end(cut)]
    n["cik"] = n.cik.astype(str).str.zfill(10)
    n = n.assign(res=n.item_code == "2.02").groupby(["accession_no", "cik"], as_index=False).agg(acc=("acc", "min"), res=("res", "max"))
    r = n.merge(company_numbers(labels), on="cik")[["label", "acc", "res"]]
    g.before_end(r.acc)
    return r


def results_calendar(labels, cut=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The earnings calendar, tied to the stocks by company number and by ticker, both (point 7): (label, acc, res) = releases with their hour of
    announcement; (label, date) = releases \"before the open\" of a day, whatever their hour: the date is announced ahead."""
    f = sorted((g.store() / RAW / "ZipLime__earnings-calendar/data").rglob("*.parquet"))[0]
    e = pd.read_parquet(f, columns=["cik", "ticker", "form", "announced_at", "first_tradeable_session", "session"])
    e = e[~e.form.astype(str).str.endswith("/A")]
    e["acc"], e["date"], e["cik"] = new_york(e.announced_at), pd.to_datetime(e.first_tradeable_session).astype("datetime64[ns]"), e.cik.astype(str).str.zfill(10)
    e = e[(e.date >= g.START - pd.Timedelta(days=60)) & (e.date < g.LIM + pd.Timedelta(days=5)) & (e.acc < g.LIM)]
    n = pd.DataFrame([(lab, s, a, b) for lab in labels for s, a, b in {(lab, pd.Timestamp("2016-01-01"), pd.Timestamp.max), *names_of(lab)}], columns=["label", "ticker", "a", "b"])
    t = e.merge(n, on="ticker")
    t = t[(t.date >= t.a) & (t.date < t.b)]
    e = pd.concat([t, e.merge(company_numbers(labels), on="cik")])
    told = e[e.acc < end(cut)][["label", "acc"]].drop_duplicates().assign(res=True)
    ahead = e[(e.session == "pre_market") & (e.date <= end(cut).normalize()) & (e.date < g.LIM)][["label", "date"]].drop_duplicates()
    return told, ahead


def tied(labels) -> set[str]:
    """Labels that a filing or a calendar row can reach."""
    f = sorted((g.store() / RAW / "ZipLime__earnings-calendar/data").rglob("*.parquet"))[0]
    known = set(pd.read_parquet(f, columns=["ticker"]).ticker.dropna())
    return set(company_numbers(labels).label) | {lab for lab in labels if lab in known or any(s in known for s, _, _ in names_of(lab))}


def flags_of_filings(f: pd.DataFrame, cal: pd.DataFrame, days: pd.DatetimeIndex) -> pd.DataFrame:
    """Per label and day: res_known (item 2.02 accepted from 16:00 of the session before to 9:20, of an 8-K or of the calendar, or a calendar
    entry before the open of the day), other_8k (another 8-K in
    the same hours), res_late (item 2.02 after 9:20 and before 16:00 of the day itself; known only afterwards)."""
    f = f[f.acc <= days[-1] + CLOSE]
    i = (days + KNOWN).searchsorted(f.acc, side="left")             # first session whose 9:20 is not before the acceptance
    prev = np.maximum(i - 1, 0)
    evening = (i > 0) & (i < len(days)) & (f.acc.to_numpy() >= (days[prev] + CLOSE).to_numpy())
    during = (i > 0) & (f.acc.to_numpy() > (days[prev] + KNOWN).to_numpy()) & (f.acc.to_numpy() < (days[prev] + CLOSE).to_numpy())
    known, late = f[evening].assign(date=days[i[evening]]), f[during].assign(date=days[prev[during]])
    out = {"res_known": pd.concat([known[known.res][["label", "date"]], cal]), "other_8k": known[~known.res][["label", "date"]], "res_late": late[late.res][["label", "date"]]}
    r = None
    for k, q in out.items():
        q = q.drop_duplicates().assign(**{k: True})
        r = q if r is None else r.merge(q, on=["label", "date"], how="outer")
    return r


def evening_of(lab: str, days, P: dict, ev: np.ndarray, dv: pd.Series, cal: pd.DatetimeIndex) -> pd.DataFrame:
    """What the evening before says about one stock for each of `days`, from its last row before the day."""
    n = len(days)
    p = pd.DataFrame({k: v[lab] for k, v in P.items()}).dropna(subset=["close", "price"]) if lab in P["price"] else pd.DataFrame()
    r = pd.DataFrame({"date": days, "label": lab})
    if not len(p):
        return r.assign(days_old=np.nan, last=np.nan, div=0., atr=np.nan, turn=np.nan, event=False, false_window=False, rule201=False)
    prev = p.close.shift(1)
    tr = np.maximum(p.high, prev) - np.minimum(p.low, prev)
    t = pd.DataFrame({"last": p.price, "atr": tr.rolling(g.CFG["signal"]["atr_sessions"]).mean() / p.close,
                      "turn": (p.price * p.volume).rolling(20, min_periods=g.BLD["universe"]["least_turnover_sessions"]).median(),
                      "rule201": p.low / prev - 1 <= -.10 + 1e-9})
    i = p.index.searchsorted(days, side="left") - 1                 # last own session before the day
    ok = i >= 0
    for c in t:
        r[c] = np.where(ok, t[c].to_numpy()[np.maximum(i, 0)], np.nan if c != "rule201" else False)
    before = p.index[np.maximum(i, 0)]
    r["days_old"] = np.where(ok, (days - before).days, np.nan)
    r["rule201"] = r.rule201.astype(bool)
    r["event"] = np.searchsorted(ev, days.to_numpy(), "right") > np.searchsorted(ev, before.to_numpy(), "right")
    r["div"] = [float(dv[(dv.index > a) & (dv.index <= b)].sum()) for a, b in zip(before, days, strict=True)] if len(dv) else 0.
    r["event"] |= r["div"] >= g.BLD["universe"]["special_dividend_from"] * r["last"]
    r["false_window"] = False
    false = g.BLD["universe"]["false_days"].get(lab)
    if false is not None:
        k = cal.get_indexer([pd.Timestamp(false)])[0]
        d = cal.searchsorted(days)
        r["false_window"] = (d >= k) & (d <= k + g.CFG["signal"]["atr_sessions"]) if k >= 0 else False
    assert len(r) == n
    return r


def morning(cut=None, only: pd.DatetimeIndex | None = None, first: pd.Timestamp = g.START) -> pd.DataFrame:
    """The morning table (gap_orders.MORNING): one row per member and day, from data known by 9:27 of that day. `only`: these days."""
    s = sessions()
    cal = s.index
    days = cal[(cal >= first) & (cal <= end(cut))]
    if only is not None:
        days = days[days.isin(only)]
    m = members(cal[cal <= end(cut)])
    m = m[m.date.isin(days)]
    labels = sorted(m.label.unique())
    P = panel(("close", "high", "low", "price", "volume"), labels, cut)
    ev, dv = actions(labels, cut)
    ev, dv = {k: np.sort(v.date.to_numpy()) for k, v in ev.groupby("label")}, {k: v.set_index("date").rate for k, v in dv.groupby("label")}
    none, nodiv = np.array([], "datetime64[ns]"), pd.Series(dtype=float)
    parts = [evening_of(lab, pd.DatetimeIndex(np.sort(q.to_numpy())), P, ev.get(lab, none), dv.get(lab, nodiv), cal) for lab, q in m.groupby("label").date]
    r = pd.concat(parts, ignore_index=True).merge(m, on=["date", "label"])
    r["early"] = r.date.map(s.early_close).astype(bool)
    r = r.merge(premarket(labels, cut), on=["date", "label"], how="left")
    told, ahead = results_calendar(labels, cut)
    f = flags_of_filings(pd.concat([filings(labels, cut), told], ignore_index=True), ahead, cal[cal <= end(cut)])
    r = r.merge(f, on=["label", "date"], how="left")
    for c in ("res_known", "other_8k", "res_late"):
        r[c] = r[c].notna()
    g.before_end(r.date)
    return r.sort_values(["date", "label"], ignore_index=True)


# ================================================================== auctions and what comes after the opening

def _raw(columns, filters=None) -> pd.DataFrame:
    out = [pd.read_parquet(f, columns=columns, filters=filters) for f in sorted((g.store() / "ext/alpaca_auctions/raw").glob("*.parquet"))]
    p = pd.concat([x for x in out if len(x)], ignore_index=True).drop_duplicates()
    p["date"] = pd.to_datetime(p.date).astype("datetime64[ns]")
    g.before_end(p.date)
    return p


def prints(side: str) -> pd.DataFrame:
    """Raw auction prints of one side with an official or an ordinary auction code, minute of the day in New York. The closing side needs the freeze."""
    codes = [str(c) for c in g.CFG["false_prices"]["official_opening" if side == "o" else "official_close"]]
    if side == "c":
        g.guard(_raw(["label", "date"]).label)
    p = _raw(["label", "date", "side", "t", "x", "p", "s", "c"], [("side", "==", side), ("c", "in", codes)])
    t = pd.to_datetime(p.t, utc=True, format="ISO8601").dt.tz_convert(NY)
    m = t.dt.hour * 60 + t.dt.minute
    last = g.minute(g.CFG["fill"]["latest_opening"])
    m = m.where((m != last) | (t.dt.second == 0), last + .5)                                       # 15:30:01 is after 15:30
    p["min"] = m.where(t.dt.tz_localize(None).dt.normalize() == p.date, 10_000)                    # a stamp of another day never fills
    return p.drop(columns="t")


def answered(m: pd.DataFrame) -> np.ndarray:
    """Is there any auction row for this label and day? Without one the service gave no answer (point 11)."""
    k = _raw(["label", "date"])
    return pd.MultiIndex.from_frame(m[["label", "date"]]).isin(pd.MultiIndex.from_frame(k))


def _bars(label, year, lo, hi, cols):
    f = g.store() / "ext/alpaca_minutes/bars" / ticker_to_file(label) / f"{year}.parquet"
    if not f.exists():
        return pd.DataFrame(columns=["date", "m", *cols])
    t = pc.field("ts")
    m = pc.add(pc.multiply(pc.hour(t), 60), pc.minute(t))
    b = ds.dataset(str(f)).to_table(columns=["ts", *cols], filter=(t < pc.scalar(g.LIM)) & (m >= lo) & (m <= hi)).to_pandas()
    g.before_end(b.ts)
    b["date"], b["m"] = b.ts.dt.normalize(), b.ts.dt.hour * 60 + b.ts.dt.minute
    return b.drop(columns="ts")


def volumes(b: pd.DataFrame, q: pd.DataFrame) -> pd.DataFrame:
    """Sizes only: volume of the print's own minute, of the largest minute from 9:30 to 9:44, and whether these are the same. q: date, o_min."""
    q = q[["date", "o_min"]].reset_index(drop=True)
    r = q.merge(b[["date", "m", "volume"]].rename(columns={"m": "o_min", "volume": "own_vol"}), on=["date", "o_min"], how="left")
    lo, hi = g.BLD["prints"]["late_minutes"]
    e = b[(b.m >= lo) & (b.m <= hi)].groupby("date").volume.max()
    r["big_vol"] = r.date.map(e).astype(float)
    r["big_own"] = ((r.own_vol >= r.big_vol) & r.o_min.between(lo, hi)).fillna(False)
    return r


def later_prices(b: pd.DataFrame, q: pd.DataFrame) -> pd.DataFrame:
    """Low and high of the auction's minute and the one before (repair ii), average price of its minute, open of the first bar at least two minutes
    later. q: date, o_min."""
    q = q[["date", "o_min"]].reset_index(drop=True)
    j = b.merge(q, on="date")
    near = j[(j.m == j.o_min) | (j.m == j.o_min - 1)].groupby("date").agg(lo2=("low", "min"), hi2=("high", "max"))
    own = j[j.m == j.o_min].set_index("date").vwap
    nxt = j[(j.m >= j.o_min + g.BLD["second_bar_after"]) & (j.m < 960)].sort_values("m").drop_duplicates("date").set_index("date").open
    return q.assign(lo2=q.date.map(near.lo2), hi2=q.date.map(near.hi2), vwap=q.date.map(own).astype(float), second=q.date.map(nxt))


def _after(job):
    label, q, prices = job
    out = []
    for y, z in q.groupby(q.date.dt.year):
        hi = 584 if not prices else int(min(max(z.o_min.max() + 30, 600), 960))
        b = _bars(label, y, 569, max(hi, int(z.o_min.clip(upper=960).max())), ["volume"] if not prices else ["open", "high", "low", "vwap", "volume"])
        b = b[b.date.isin(z.date)]
        r = volumes(b, z)
        if prices:
            r = r.merge(later_prices(b, z), on=["date", "o_min"])
        out.append(r.assign(label=label))
    return pd.concat(out, ignore_index=True)


def around(opens: pd.DataFrame, prices: bool) -> pd.DataFrame:
    """Volumes around the opening print of each label and day; with prices=True also the later prices, which needs the freeze."""
    if prices:
        g.guard(opens.label)
    o = opens[opens.open.notna()]
    jobs = [(lab, q[["date", "o_min"]].astype({"o_min": int}), prices) for lab, q in o.groupby("label")]
    if len(jobs) > 40:
        with ProcessPoolExecutor(PROCS, initializer=_env, initargs=(os.environ["QUANTDESK_STORE"],)) as ex:
            r = list(ex.map(_after, jobs, chunksize=8))
    else:
        r = list(map(_after, jobs))
    return pd.concat(r, ignore_index=True).drop(columns="o_min")


def _env(path):
    os.environ["QUANTDESK_STORE"] = path


def raw_daily(labels) -> pd.DataFrame:
    """Raw daily open and close. Needs the freeze."""
    g.guard(pd.Series(list(labels)))
    out = []
    for lab in labels:
        f = g.store() / "ext/alpaca_daily/bars/raw" / f"{ticker_to_file(lab)}.parquet"
        if f.exists():
            d = pd.read_parquet(f, columns=["ts", "open", "close"], filters=[("ts", "<", g.LIM)])
            out.append(pd.DataFrame({"label": lab, "date": d.ts.dt.normalize(), "raw_open": d.open, "raw_close": d.close}))
    r = pd.concat(out, ignore_index=True)
    g.before_end(r.date)
    return r


def panel_steps(labels) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(label, date, p_gap = the panel's step of the night; level over price; last payment of ended series). Needs the freeze."""
    g.guard(pd.Series(list(labels)))
    P = panel(("open", "close", "price"), labels)
    prev = P["close"].ffill(limit=5).shift(1)
    long = lambda t, n: t.stack().rename(n).rename_axis(["date", "label"]).reset_index()
    from quantdesk import us_panel

    e = pd.read_parquet(g.store() / "ext/us_panel/ends.parquet", columns=["label", "last", "price", "reason", "paid"])
    e = e[e.label.isin(set(labels)) & (e["last"] < g.LIM)]
    table = us_panel.load_config()["delisting"]["tables"]["by_reason_v1"]
    e["paid"] = e.paid.where(e.paid.notna(), e.reason.map(table))
    return long(P["open"] / prev - 1, "p_gap"), long(P["close"] / P["price"], "f"), e


def crosses() -> pd.DataFrame:
    """Databento opening cross as traded, official ones only, from May 2018. An opening price only: allowed for the check before the freeze."""
    from quantdesk import minute_store as ms

    c = ms.read_crosses(start=g.BLD["cross_from"], end=g.END, adjusted=False, official_only=True, store=g.store())
    g.before_end(c.date)
    return c.assign(label=c.ticker.replace({"MYL": "VTRS"}), cross=c.open_cross)[["label", "date", "cross"]].dropna()


def _own_minutes(job):
    """Low and high of the print's own minute and the one before. Bars after the print's minute are never loaded: one read per year and minute."""
    label, q = job
    out = []
    for (y, om), z in q.groupby([q.date.dt.year, "o_min"]):
        b = _bars(label, y, om - 1, om, ["low", "high"])
        n = b[b.date.isin(z.date)].groupby("date").agg(lo2=("low", "min"), hi2=("high", "max"))
        out.append(z.assign(lo2=z.date.map(n.lo2), hi2=z.date.map(n.hi2), label=label))
    return pd.concat(out, ignore_index=True)


def own_minutes(x: pd.DataFrame) -> pd.DataFrame:
    """lo2, hi2 for the rows of x (label, date, o_min): what repair (ii) can see without a minute after the print."""
    jobs = [(lab, q[["date", "o_min"]].astype({"o_min": int})) for lab, q in x[x.o_min.notna()].groupby("label")]
    if len(jobs) > 40:
        with ProcessPoolExecutor(PROCS, initializer=_env, initargs=(os.environ["QUANTDESK_STORE"],)) as ex:
            r = list(ex.map(_own_minutes, jobs, chunksize=8))
    else:
        r = list(map(_own_minutes, jobs))
    return x[["label", "date"]].merge(pd.concat(r, ignore_index=True), on=["label", "date"], how="left")[["lo2", "hi2"]]


def closes_apart(m: pd.DataFrame) -> np.ndarray:
    """For each row: how far official close and raw daily close of the session BEFORE lie apart (unsigned share; NaN if one is missing). This is known
    the evening before. The closes themselves do not leave this function, so it may run before the freeze (repair iv, half D-1)."""
    key, cal = ["label", "date"], sessions().index
    nxt = pd.Series(cal[1:], index=cal[:-1])
    p = _raw([*key, "side", "x", "p", "s", "c"], [("side", "==", "c")]).assign(min=0)
    c = pr.official(p, "c", p[key].drop_duplicates())
    out = []
    for lab, q in c.groupby("label"):
        f = g.store() / "ext/alpaca_daily/bars/raw" / f"{ticker_to_file(lab)}.parquet"
        if f.exists():
            d = pd.read_parquet(f, columns=["ts", "close"], filters=[("ts", "<", g.LIM)])
            v = q.date.map(pd.Series(d.close.to_numpy(), index=d.ts.dt.normalize()))
            out.append(pd.DataFrame({"label": lab, "date": q.date.map(nxt), "apart": (q.close / v - 1).abs()}))
    r = pd.concat(out).dropna(subset=["date"])
    return m[key].merge(r, on=key, how="left").apart.to_numpy()


def night_steps(m: pd.DataFrame) -> pd.DataFrame:
    """Openings of the other sources against the close before: raw daily bars, the panel, and the second vendor (daily store). No price after an
    opening leaves the function: of the day itself only the opening is taken."""
    labels, days = sorted(m.label.unique()), pd.DatetimeIndex(sorted(m.date.unique()))
    P = panel(("open", "close"), labels)
    prev = P["close"].ffill(limit=5).shift(1)
    gap = (P["open"] / prev - 1).stack().rename("gap_panel").rename_axis(["date", "label"]).reset_index()
    from quantdesk import store as qs

    out = []
    for lab in labels:
        f = g.store() / "ext/alpaca_daily/bars/raw" / f"{ticker_to_file(lab)}.parquet"
        if f.exists():
            d = pd.read_parquet(f, columns=["ts", "open", "close"], filters=[("ts", "<", g.LIM)])
            q = pd.DataFrame({"raw_open": d.open.to_numpy(), "raw_before": d.close.shift(1).to_numpy()}, index=pd.DatetimeIndex(d.ts.dt.normalize()))
            s = qs.read_daily_one(lab, corrected=False) if "@" not in lab else pd.DataFrame()
            s = s[s.index < g.LIM] if len(s) else s
            q["gap_second"] = (s.open / s.close.shift(1) - 1).reindex(q.index) if len(s) else np.nan
            out.append(q[q.index.isin(days)].rename_axis("date").reset_index().assign(label=lab))
    r = pd.concat(out, ignore_index=True)
    g.before_end(r.date)
    return m[["label", "date"]].merge(r, on=["label", "date"], how="left").merge(gap, on=["label", "date"], how="left")[["raw_open", "raw_before", "gap_second", "gap_panel"]]


def splits(labels) -> pd.DataFrame:
    """label, date, factor = new shares for one old, from the event list of the minute bars and the action list."""
    e = pd.read_parquet(g.store() / "ext/alpaca_minutes/events.parquet", columns=["ticker", "date", "kind", "factor"])
    e = e[(e.kind == "split") & e.ticker.isin(set(labels))].rename(columns={"ticker": "label"})[["label", "date", "factor"]]
    a = pd.read_parquet(g.store() / "ext/alpaca_daily/corporate_actions.parquet", columns=["type", "symbol", "ex_date", "new_rate", "old_rate"])
    a = a[a.type.isin(["forward_splits", "reverse_splits"]) & (a.new_rate > 0) & (a.old_rate > 0)]
    a["date"], a["factor"] = pd.to_datetime(a.ex_date, errors="coerce"), a.new_rate / a.old_rate
    n = pd.DataFrame([(lab, s, x, y) for lab in labels for s, x, y in names_of(lab)], columns=["label", "symbol", "a", "b"])
    a = a.merge(n, on="symbol")
    r = pd.concat([e, a[(a.date >= a.a) & (a.date < a.b)][["label", "date", "factor"]]]).dropna()
    r = r[(r.date < g.LIM) & (r.factor > 0)].astype({"date": "datetime64[ns]"})
    return r.drop_duplicates(["label", "date"]).sort_values(["label", "date"], ignore_index=True)


def official_openings(m: pd.DataFrame) -> pd.DataFrame:
    """Official opening of each row of m, with the stock's usual size, taken from all days of the prints, also those outside the lists."""
    p = prints("o")
    p = p[p.label.isin(set(m.label))]
    every = pr.official(p, "o", p[["label", "date"]].drop_duplicates())
    u = pr.usual_size(every, splits(sorted(m.label.unique())))
    o = m[["label", "date"]].merge(every, on=["label", "date"], how="left").merge(u, on=["label", "date"], how="left")
    return o.assign(lex=o.lex.fillna("none"))


def openings(m: pd.DataFrame) -> pd.DataFrame:
    """Morning table with the official opening, volumes of the first minutes and the cross; no price after the print's own minute. For the checks
    before the freeze."""
    o = official_openings(m)
    x = m.merge(o, on=["label", "date"], how="left").merge(around(o, prices=False), on=["label", "date"], how="left")
    x["no_data"], x["big_own"] = ~answered(m), x.big_own.fillna(False).astype(bool)
    return x.merge(crosses(), on=["label", "date"], how="left")


def ends_of(x: pd.DataFrame, pay: pd.DataFrame, cal: pd.DatetimeIndex) -> pd.DataFrame:
    """Sessions left to the last trade of the company (0 = last day) and the reason of the end; companies that trade on after 2021 have none (point 25)."""
    e = pay.drop_duplicates("label").set_index("label")
    left = cal.searchsorted(x.label.map(e["last"]).fillna(pd.Timestamp("2100-01-01"))) - cal.searchsorted(x.date)
    known = x.label.isin(e.index).to_numpy() & (left >= 0)
    return x.assign(end_left=np.where(known, left, np.inf), end_reason=x.label.map(e.reason).where(known, "none").astype(str))


def market_table(m: pd.DataFrame) -> pd.DataFrame:
    """Morning table joined with auctions and later prices: the input of the test. Refuses real stocks before the freeze."""
    import gap_orders as od

    g.guard(m.label)
    key = ["label", "date"]
    labels, cal = sorted(m.label.unique()), sessions().index
    o = official_openings(m)                                                                      # one side after the other: memory
    c = pr.official(prints("c"), "c", m[key])
    x = m.assign(base=od.base_price(m)).merge(o, on=key, how="left").merge(c, on=key, how="left")
    x = x.merge(around(o, prices=True), on=key, how="left")
    d = raw_daily(labels).sort_values(key)
    before = d.assign(date=d.date.map(pd.Series(cal[1:], index=cal[:-1]))).rename(columns={"raw_close": "raw_before"})[[*key, "raw_before"]]
    y = c.assign(date=c.date.map(pd.Series(cal[1:], index=cal[:-1]))).rename(columns={"close": "close_before"})[[*key, "close_before"]]
    gap, level, pay = panel_steps(labels)
    x = x.merge(d, on=key, how="left").merge(before.dropna(subset=["date"]), on=key, how="left").merge(y.dropna(subset=["date"]), on=key, how="left").merge(gap, on=key, how="left")
    x["apart_before"] = (x.close_before / x.raw_before - 1).abs()
    x["no_data"] = ~answered(m) & x.raw_close.notna().to_numpy()                                  # it traded, and the service has nothing
    x["close_from"] = np.where(x.close.notna(), "code " + x.c_code.fillna("").astype(str), np.where(x.raw_close.notna(), "raw daily close", "none"))
    x["close"] = x.close.fillna(x.raw_close)
    cr = crosses() if (g.store() / "ext/databento/crosses.parquet").exists() else pd.DataFrame({"label": [], "date": pd.to_datetime([]), "cross": []})
    x = x.merge(cr.astype({"label": x.label.dtype}), on=key, how="left")
    x["big_own"] = x.big_own.fillna(False).astype(bool)
    assert len(x) == len(m)
    return pr.exits(ends_of(x.reset_index(drop=True), pay, cal), o, c, level, pay)


def spy() -> pd.DataFrame:
    """SPY: open to close and close to close (with dividends). Needs the freeze (it stands beside the result)."""
    g.require_freeze()
    d = raw_daily(["SPY"]).set_index("date")
    p = panel(("close",), ["SPY"])["close"]["SPY"]
    return pd.DataFrame({"day": d.raw_close / d.raw_open - 1, "whole": p / p.shift(1) - 1})


def tbills(days) -> np.ndarray:
    from quantdesk import evidence

    return evidence.tbill(days).to_numpy()
