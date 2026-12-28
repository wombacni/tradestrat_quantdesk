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


def filings(labels, cut=None) -> pd.DataFrame:
    """8-K filings by label with the time of acceptance in New York and whether they carry results (item 2.02)."""
    raw = g.store() / "ext/sec_fundamentals/raw"
    out = []
    for p in sorted(glob.glob(str(raw / "ZipLime__sec-8k-events/data/items/*.parquet"))):
        out.append(pd.read_parquet(p, columns=["accession_no", "cik", "item_code", "is_amendment", "accepted_at", "filing_date"],
                                   filters=[("filing_date", ">=", (g.START - pd.Timedelta(days=60)).date()), ("filing_date", "<=", g.END.date())]))
    n = pd.concat(out, ignore_index=True)
    n = n[~n.is_amendment.astype(bool)]
    n["acc"] = pd.to_datetime(n.accepted_at, utc=True).dt.tz_convert(NY).dt.tz_localize(None)
    n = n[n.acc < end(cut)]
    n["cik"] = n.cik.astype(str).str.zfill(10)
    n = n.assign(res=n.item_code == "2.02").groupby(["accession_no", "cik"], as_index=False).agg(acc=("acc", "min"), res=("res", "max"))
    m = pd.read_parquet(g.store() / "ext/us_smid_universe/clean/membership.parquet", columns=["label", "cik"]).dropna()
    m = m.assign(cik=m.cik.astype(str).str.zfill(10)).drop_duplicates()
    issuers = glob.glob(str(raw / "ZipLime__security-master/data/issuers/*.parquet"))
    if issuers:
        i = pd.read_parquet(issuers[0], columns=["cik", "primary_ticker"]).rename(columns={"primary_ticker": "label"})
        i["cik"] = i.cik.astype(str).str.zfill(10)
        m = pd.concat([m, i[i.label.isin(set(labels) - set(m.label))][["label", "cik"]]])
    r = n.merge(m[m.label.isin(set(labels))], on="cik")[["label", "acc", "res"]]
    g.before_end(r.acc)
    return r


def results_calendar(labels, cut=None) -> pd.DataFrame:
    """Days on which a results release falls before the opening (or after the close before): the date is announced ahead."""
    f = sorted((g.store() / "ext/sec_fundamentals/raw/ZipLime__earnings-calendar/data").rglob("*.parquet"))[0]
    e = pd.read_parquet(f, columns=["ticker", "first_tradeable_session", "session"])
    e["date"] = pd.to_datetime(e.first_tradeable_session)
    e = e[(e.date <= end(cut).normalize()) & (e.date < g.LIM) & e.session.isin(["pre_market", "after_close"]) & e.ticker.isin(set(labels))]
    return e.rename(columns={"ticker": "label"})[["label", "date"]].drop_duplicates()


def flags_of_filings(f: pd.DataFrame, cal: pd.DataFrame, days: pd.DatetimeIndex) -> pd.DataFrame:
    """Per label and day: res_known (item 2.02 accepted from 16:00 of the session before to 9:20, or a calendar entry), other_8k (another 8-K in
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
        r["false_window"] = (d > k) & (d <= k + g.CFG["signal"]["atr_sessions"] + 1) if k >= 0 else False
    assert len(r) == n
    return r


def exchanges(labels) -> pd.Series:
    """Latest listing exchange in the security master (as in the data note)."""
    e = pd.read_csv(g.store() / "nl_results/center/ef_r01/exchange.csv", index_col=0).iloc[:, 0]
    return e.reindex(labels).fillna("unknown")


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
    r["master"] = r.label.map(exchanges(labels))
    r = r.merge(premarket(labels, cut), on=["date", "label"], how="left")
    f = flags_of_filings(filings(labels, cut), results_calendar(labels, cut), cal[cal <= end(cut)])
    r = r.merge(f, on=["label", "date"], how="left")
    for c in ("res_known", "other_8k", "res_late"):
        r[c] = r[c].notna()
    g.before_end(r.date)
    return r.sort_values(["date", "label"], ignore_index=True)


# ================================================================== auctions and what comes after the opening

def prints(side: str) -> pd.DataFrame:
    """Raw auction prints of one side with an official or an ordinary auction code, minute of the day in New York. The closing side needs the freeze."""
    codes = g.CFG["false_prices"]["official_condition"] if side == "o" else g.BLD["prints"]["closing_condition"]
    out = []
    for f in sorted((g.store() / "ext/alpaca_auctions/raw").glob("*.parquet")):
        p = pd.read_parquet(f, columns=["label", "date", "side", "t", "x", "p", "s", "c"], filters=[("side", "==", side), ("c", "in", codes)])
        if side == "c":
            g.guard(p.label) if len(p) else None
        p["date"] = pd.to_datetime(p.date)
        g.before_end(p.date)
        t = pd.to_datetime(p.t, utc=True).dt.tz_convert(NY)
        p["min"] = np.where(t.dt.date == p.date.dt.date, t.dt.hour * 60 + t.dt.minute, 10_000)     # a stamp of another day never fills
        out.append(p.drop(columns="t"))
    return pd.concat(out, ignore_index=True).drop_duplicates()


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
    r["big_vol"] = r.date.map(e)
    r["big_own"] = (r.own_vol >= r.big_vol).fillna(False)
    return r


def later_prices(b: pd.DataFrame, q: pd.DataFrame) -> pd.DataFrame:
    """Prices around and after the auction: low and high from one minute before to one after, average price of its minute, open of the first bar
    at least two minutes later. q: date, o_min."""
    q = q[["date", "o_min"]].reset_index(drop=True)
    j = b.merge(q, on="date")
    near = j[(j.m - j.o_min).abs() <= 1].groupby("date").agg(lo3=("low", "min"), hi3=("high", "max"))
    own = j[j.m == j.o_min].set_index("date").vwap
    nxt = j[(j.m >= j.o_min + g.BLD["second_bar_after"]) & (j.m < 960)].sort_values("m").drop_duplicates("date").set_index("date").open
    return q.assign(lo3=q.date.map(near.lo3), hi3=q.date.map(near.hi3), vwap=q.date.map(own).astype(float), second=q.date.map(nxt))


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


def openings(m: pd.DataFrame) -> pd.DataFrame:
    """Morning table with the official opening, volumes around it and the cross; no price after the opening. For the checks before the freeze."""
    o = pr.official(prints("o"), "o", m[["label", "date", "master"]])
    x = m.merge(o, on=["label", "date"], how="left").merge(around(o, prices=False), on=["label", "date"], how="left")
    return x.merge(crosses(), on=["label", "date"], how="left")


def market_table(m: pd.DataFrame) -> pd.DataFrame:
    """Morning table joined with auctions and later prices: the input of the test. Refuses real stocks before the freeze."""
    import gap_orders as od

    g.guard(m.label)
    listed = m[["label", "date", "master"]]
    o = pr.official(prints("o"), "o", listed)
    c = pr.official(prints("c"), "c", listed.assign(lex=o.set_index(["label", "date"]).lex.reindex(pd.MultiIndex.from_frame(listed[["label", "date"]])).to_numpy()))
    labels = sorted(m.label.unique())
    x = m.assign(base=od.base_price(m)).merge(o, on=["label", "date"], how="left").merge(c[["label", "date", "close", "c_size"]], on=["label", "date"], how="left")
    x = x.merge(around(o, prices=True), on=["label", "date"], how="left")
    d = raw_daily(labels).merge(c[["label", "date", "close"]], on=["label", "date"], how="left").sort_values(["label", "date"])
    d["apart_before"] = (d.close / d.raw_close - 1).abs().groupby(d.label).shift(1)
    gap, level, pay = panel_steps(labels)
    x = x.merge(d.drop(columns="close"), on=["label", "date"], how="left").merge(gap, on=["label", "date"], how="left")
    cr = crosses() if (g.store() / "ext/databento/crosses.parquet").exists() else pd.DataFrame({"label": [], "date": pd.to_datetime([]), "cross": []})
    x = x.merge(cr.astype({"label": x.label.dtype}), on=["label", "date"], how="left")
    x["big_own"] = x.big_own.fillna(False).astype(bool)
    return pr.exits(x.reset_index(drop=True), o, c, level, pay)


def spy() -> pd.DataFrame:
    """SPY: open to close and close to close (with dividends). Needs the freeze (it stands beside the result)."""
    g.require_freeze()
    d = raw_daily(["SPY"]).set_index("date")
    p = panel(("close",), ["SPY"])["close"]["SPY"]
    return pd.DataFrame({"day": d.raw_close / d.raw_open - 1, "whole": p / p.shift(1) - 1})


def tbills(days) -> np.ndarray:
    from quantdesk import evidence

    return evidence.tbill(days).to_numpy()
