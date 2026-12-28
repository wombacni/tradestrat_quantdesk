# ruff: noqa  (checker's own recomputation of ef_gap_auction, from the plan alone)
"""Stock-day table: member days with everything known the evening before, at 9:27, at the auctions.

Years 2017-2021 only; every reader is cut and asserted at 2021-12-31.
Out: $QUANTDESK_STORE/nl_results/center/ef_gap_auction_check/stockday.parquet
"""
import os
import sys
import glob
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as pads
import yaml

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/research/search/intraday_stocks"))
import lib  # members()
from quantdesk import alpaca_daily, minute_store as ms, store as qstore, us_panel

STORE = Path(os.environ["QUANTDESK_STORE"])
EXT = STORE / "ext"
OUT = STORE / "nl_results/center/ef_gap_auction_check"
OUT.mkdir(parents=True, exist_ok=True)
CUT = pd.Timestamp("2021-12-31")
START = pd.Timestamp("2017-02-01")

FALSE_DAYS = [("WRK", "2016-05-16"), ("EBIX", "2016-08-02"), ("RRD", "2016-10-03"), ("TGNA", "2017-06-01"),
              ("SRC", "2018-06-01"), ("ARNC", "2020-04-01"), ("AAN", "2020-12-01"),
              ("JWN", "2018-03-26"), ("WYN", "2018-06-01"), ("GRUB", "2021-06-15")]


def cut(x, col):
    x = x[x[col] <= CUT]
    assert not len(x) or x[col].max() <= CUT
    return x


def wide(name, cols):
    t = pd.read_parquet(EXT / f"us_panel/{name}.parquet", columns=cols, filters=[("date", "<=", CUT)])
    assert t.index.max() <= CUT
    return t


def read_auctions():
    a = pads.dataset(str(EXT / "alpaca_auctions/raw")).to_table(
        columns=["label", "symbol", "date", "side", "t", "x", "p", "s", "c"],
        filter=pads.field("date") <= "2021-12-31").to_pandas()
    a["date"] = pd.to_datetime(a["date"])
    a = cut(a, "date")
    a = a.drop_duplicates(["label", "date", "side", "t", "x", "p", "s", "c"])
    a["ny"] = pd.to_datetime(a["t"], format="ISO8601", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    have = a[["label", "date", "symbol"]].drop_duplicates(["label", "date"])

    def pick(side, first, second):
        z = a[(a.side == side) & a.c.isin([first, second])].copy()
        z["rank"] = np.where(z.c == first, 0, 1)
        z = z.sort_values(["label", "date", "rank", "s", "ny", "x"], ascending=[True, True, True, False, True, True])
        return z.drop_duplicates(["label", "date"])[["label", "date", "ny", "x", "p", "s"]]

    op = pick("o", "O", "Q")
    late = op.ny > op.date + pd.Timedelta("15:30:00")
    print("openings after 15:30:", int(late.sum()))
    op = op[~late]
    cl = pick("c", "6", "M")
    return have, op, cl


def one_label(job):
    label, pcols, rows, op, cl, splits, cal = job
    # rows: date, pcol (member days of this label)
    days = pd.DatetimeIndex(rows.date)
    out = rows[["date", "label"]].copy()
    op = op.set_index("date")
    cl = cl.set_index("date")
    # raw daily bars of the panel column
    raw = {}
    for pc in pcols:
        try:
            r = alpaca_daily.read_bars(pc, False, STORE)
            r = r[r.index <= CUT]
            raw[pc] = r[["open", "close", "volume"]]
        except (FileNotFoundError, KeyError):
            raw[pc] = pd.DataFrame(columns=["open", "close", "volume"])
    n = len(rows)
    ro, rc, rc_prev = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    pos = cal.get_indexer(days)
    prev = cal[pos - 1]
    for pc in pcols:
        m = (rows.pcol == pc).to_numpy()
        r = raw[pc]
        if not len(r):
            continue
        ro[m] = r.open.reindex(days[m]).to_numpy(float)
        rc[m] = r.close.reindex(days[m]).to_numpy(float)
        rc_prev[m] = r.close.reindex(prev[m]).to_numpy(float)
    out["raw_open"], out["raw_close"], out["raw_close_prev"] = ro, rc, rc_prev
    # official prints
    o = op.reindex(days)
    out["oo"], out["oo_size"], out["oo_x"], out["oo_time"] = o.p.to_numpy(), o.s.to_numpy(), o.x.to_numpy(), o.ny.to_numpy()
    c = cl.reindex(days)
    cp = cl.reindex(prev)
    oc = c.p.to_numpy(float)
    ocp = cp.p.to_numpy(float)
    out["oc_from_auction"] = ~np.isnan(oc)
    out["oc"] = np.where(np.isnan(oc), rc, oc)
    out["oc_prev"] = np.where(np.isnan(ocp), rc_prev, ocp)
    # median size of the last 20 official opening prints before D, split-adjusted to D
    seq = op.sort_index()
    idx = seq.index
    size = seq.s.to_numpy(float)
    factor = np.ones(len(seq))          # shares of the end per share of that day
    fd = np.ones(n)
    for d, f in splits:
        factor = np.where(idx < d, factor * f, factor)
        fd = np.where(days < d, fd * f, fd)
    adj = size * factor
    med = np.full(n, np.nan)
    k = idx.searchsorted(days, side="left")
    for i in range(n):
        lo = max(0, k[i] - 20)
        if k[i] - lo >= 10:
            med[i] = np.median(adj[lo:k[i]]) / fd[i]
    out["usual_size"] = med
    # minute bars: last pre-market trade, and the range of the print's minute and the one before
    x = np.full(n, np.nan)
    hi2 = np.full(n, np.nan)
    lo2 = np.full(n, np.nan)
    d = EXT / "alpaca_minutes/bars" / qstore.ticker_to_file(label)
    years = sorted(set(days.year))
    for y in years:
        f = d / f"{y}.parquet"
        if not f.exists():
            continue
        assert y <= 2021
        b = pd.read_parquet(f, columns=["ts", "high", "low", "close"])
        b = b.sort_values("ts")
        ts = b.ts.to_numpy("datetime64[ns]")
        day = ts.astype("datetime64[D]")
        tod = (ts - day.astype("datetime64[ns]")).astype("timedelta64[s]").astype(np.int64)
        pre = (tod >= 4 * 3600) & (tod < 9 * 3600 + 27 * 60)
        last = pd.Series(b.close.to_numpy()[pre], index=pd.DatetimeIndex(day[pre].astype("datetime64[ns]")))
        last = last[~last.index.duplicated(keep="last")]
        iy = np.flatnonzero(days.year == y)
        x[iy] = last.reindex(days[iy]).to_numpy(float)
        high, low = b.high.to_numpy(), b.low.to_numpy()
        tm = out.oo_time.to_numpy("datetime64[ns]")[iy]
        for i, t in zip(iy, tm):
            if np.isnat(t):
                continue
            m0 = t.astype("datetime64[m]").astype("datetime64[ns]")
            a0 = np.searchsorted(ts, m0 - np.timedelta64(60, "s"), side="left")
            a1 = np.searchsorted(ts, m0, side="right")
            if a1 > a0:
                hi2[i] = high[a0:a1].max()
                lo2[i] = low[a0:a1].min()
    out["pre"], out["hi2"], out["lo2"] = x, hi2, lo2
    out["has_minutes"] = d.exists()
    return out


def main():
    cal = pd.DatetimeIndex(pd.read_parquet(EXT / "us_panel/price.parquet", columns=["date"],
                                           filters=[("date", "<=", CUT)]).index)
    sess = ms.sessions(end=CUT, store=STORE, source="alpaca")
    sc = sess.index[(sess.index >= "2016-01-04")]
    print("calendar check: panel-only", len(cal.difference(sc)), "minute-only", len(sc.difference(cal)))
    days = cal[(cal >= START) & (cal <= CUT)]
    early = set(sess.index[sess.early_close])
    days = pd.DatetimeIndex([d for d in days if d not in early])
    print("sessions (no early close):", len(days), "all:", int(((cal >= START)).sum()))

    mem = lib.members(days)
    s = mem.stack()
    s = s[s > 0].rename("grp").rename_axis(["date", "label"]).reset_index()
    print("member days:", len(s))

    # panel column of each member day (ticker changes where the label has no column)
    import pyarrow.parquet as pq
    have = set(pq.read_schema(EXT / "us_panel/price.parquet").names) - {"date"}
    ch = yaml.safe_load((ROOT / "config/ticker_changes.yaml").read_text())
    rows = ch.get("changes", ch.get("renames"))
    s["pcol"] = s.label.where(s.label.isin(have))
    for r in rows:
        if r["new"] in have:
            continue
        sel = (s.label == r["new"]) & (s.date >= pd.Timestamp(r["from"])) & (s.date < pd.Timestamp(r["to"])) & s.pcol.isna()
        if sel.any() and r["old"] in have:
            s.loc[sel, "pcol"] = r["old"]
            print("mapped", r["new"], "->", r["old"], int(sel.sum()))
    un = s[s.pcol.isna()]
    print("member days without a panel column:", len(un), un.label.value_counts().to_dict())
    s = s[s.pcol.notna()].reset_index(drop=True)

    # ---------------- evening, on the panel
    cols = sorted(set(s.pcol))
    px = wide("price", cols)
    cl, hi, lo, opn, vol = (wide(n, cols) for n in ("close", "high", "low", "open", "volume"))
    pc = cl.shift()
    tr = np.maximum(np.maximum((hi - lo).to_numpy(), (hi - pc).abs().to_numpy()), (lo - pc).abs().to_numpy())
    bad = (hi.isna() | lo.isna() | pc.isna()).to_numpy()
    tr[bad] = np.nan
    tr = pd.DataFrame(tr, index=cl.index, columns=cols)
    atr = tr.rolling(14, min_periods=14).mean() / cl                      # at D-1
    T = (px * vol).rolling(20, min_periods=20).median()
    r201 = lo <= 0.9 * pc
    # last close: price of D-1, at most five calendar days old
    lastdate = pd.DataFrame(np.where(px.notna(), px.index.to_numpy()[:, None], np.datetime64("NaT")),
                            index=px.index, columns=cols).ffill()
    lastpx = px.ffill()
    ev = {"C": lastpx.shift(), "Cdate": lastdate.shift(), "atr": atr.shift(), "T": T.shift(),
          "r201": r201.shift(fill_value=False),
          "pgap": opn / pc - 1}
    ri = cl.index.get_indexer(s.date)
    ci = pd.Index(cols).get_indexer(s.pcol)
    for k, v in ev.items():
        s[k] = v.to_numpy()[ri, ci]
    s["r201"] = s["r201"].astype(bool)

    # ---------------- auctions
    have_a, op, clo = read_auctions()
    sym = have_a.set_index(["label", "date"]).symbol
    key = pd.MultiIndex.from_arrays([s.label, s.date])
    s["has_auction_data"] = key.isin(sym.index)
    s["sym"] = sym.reindex(key).to_numpy()
    s = s.sort_values(["label", "date"]).reset_index(drop=True)
    s["sym"] = s.groupby("label").sym.ffill()
    s["sym"] = s.groupby("label").sym.bfill()
    s["sym"] = s.sym.fillna(s.label.str.split("@").str[0])

    # ---------------- actions
    ca = pd.read_parquet(EXT / "alpaca_daily/corporate_actions.parquet",
                         columns=["type", "ex_date", "symbol", "source_symbol", "new_symbol", "old_symbol", "rate",
                                  "special", "new_rate", "old_rate"])
    ca = ca[(ca.ex_date >= "2016-01-01") & (ca.ex_date <= "2021-12-31")].copy()
    ca["date"] = pd.to_datetime(ca.ex_date)
    norm = lambda z: z.astype("string").str.replace("-", ".", regex=False)
    keys = []
    for t, col in (("forward_splits", "symbol"), ("reverse_splits", "symbol"), ("stock_dividends", "symbol"),
                   ("unit_splits", "old_symbol"), ("unit_splits", "new_symbol"), ("spin_offs", "source_symbol")):
        z = ca[(ca.type == t) & ca[col].notna()]
        keys.append(pd.DataFrame({"date": z.date, "sym": norm(z[col]), "kind": t}))
    div = ca[(ca.type == "cash_dividends") & ca.symbol.notna()].copy()
    div["sym"] = norm(div.symbol)
    spec = div[div.special.astype(str) == "True"]
    keys.append(pd.DataFrame({"date": spec.date, "sym": spec.sym, "kind": "special"}))
    keys = pd.concat(keys)
    bykey = keys.drop_duplicates(["date", "sym"]).set_index(["date", "sym"]).kind
    nsym = s.sym.str.replace("-", ".", regex=False)
    k2 = pd.MultiIndex.from_arrays([s.date, nsym])
    s["ex_kind"] = bykey.reindex(k2).to_numpy()
    orddiv = div[div.special.astype(str) != "True"].groupby(["date", "sym"]).rate.sum()
    s["div"] = orddiv.reindex(k2).fillna(0.0).to_numpy()
    # events of the minute store (minute labels) and the panel's "new share" rows
    e = pd.read_parquet(EXT / "alpaca_minutes/events.parquet")
    e = e[e.date <= CUT]
    e = e[e.kind.isin(["distribution", "new_company", "split"])].drop_duplicates(["ticker", "date"])
    hit = pd.MultiIndex.from_arrays([s.label, s.date]).isin(pd.MultiIndex.from_arrays([e.ticker, e.date]))
    s.loc[hit & s.ex_kind.isna().to_numpy(), "ex_kind"] = "event"
    dec = pd.read_parquet(EXT / "us_panel/decisions.parquet")
    dec = dec[(dec.date <= CUT) & (dec.why == "new share: no return")]
    hit = pd.MultiIndex.from_arrays([s.pcol, s.date]).isin(pd.MultiIndex.from_arrays([dec.label, dec.date]))
    s.loc[hit & s.ex_kind.isna().to_numpy(), "ex_kind"] = "new share"
    s["A"] = s.C - s["div"]
    s.loc[(s["div"] / s.C >= 0.05) & s.ex_kind.isna(), "ex_kind"] = "div5"
    # false days of the panel: the day and the 14 sessions after
    s["false_day"] = False
    for name, d0 in FALSE_DAYS:
        i0 = cal.searchsorted(pd.Timestamp(d0))
        win = cal[i0:i0 + 15]
        sel = ((s.pcol == name) | (s.label == name)) & s.date.isin(win)
        s.loc[sel, "false_day"] = True
    print("false-day member days", int(s.false_day.sum()))

    # ---------------- per label: raw daily, prints, minutes
    splits_a = ca[ca.type.isin(["forward_splits", "reverse_splits", "stock_dividends"])].copy()
    splits_a["sym"] = norm(splits_a.symbol)
    splits_a["f"] = np.where(splits_a.type == "stock_dividends", 1 + splits_a.rate.astype(float),
                             splits_a.new_rate / splits_a.old_rate)
    splits_a = splits_a[splits_a.f.notna() & (splits_a.f > 0)].drop_duplicates(["sym", "date"])
    spl = {k: list(zip(v.date, v.f)) for k, v in splits_a.groupby("sym")}
    op_g = dict(tuple(op.groupby("label")))
    cl_g = dict(tuple(clo.groupby("label")))
    empty_o, empty_c = op.iloc[:0], clo.iloc[:0]
    jobs = []
    for label, rows_ in s.groupby("label", sort=True):
        syms = set(rows_.sym.str.replace("-", ".", regex=False))
        sp = sorted({p for y in syms for p in spl.get(y, [])})
        jobs.append((label, sorted(set(rows_.pcol)), rows_[["date", "label", "pcol"]], op_g.get(label, empty_o),
                     cl_g.get(label, empty_c), sp, cal))
    print("labels", len(jobs), flush=True)
    with ProcessPoolExecutor(2) as ex:
        parts = []
        for i, p in enumerate(ex.map(one_label, jobs, chunksize=4)):
            parts.append(p)
            if i % 300 == 0:
                print("label", i, flush=True)
    y = pd.concat(parts, ignore_index=True)
    s = s.merge(y, on=["date", "label"], how="left", validate="1:1")

    # ---------------- results known between 16:00 of D-1 and 9:20 of D
    allc = pd.DatetimeIndex(sess.index)
    allc = allc[(allc >= "2016-12-01") & (allc <= CUT)]
    deadline = (allc + pd.Timedelta("09:20:00")).to_numpy("datetime64[ns]")
    opens = (allc - pd.Timedelta(0)).to_numpy("datetime64[ns]")

    def to_day(t):
        t = t.to_numpy("datetime64[ns]")
        i = np.searchsorted(deadline, t, side="left")
        ok = (i > 0) & (i < len(allc))
        ii = np.clip(i, 1, len(allc) - 1)
        ok &= t >= opens[ii - 1] + np.timedelta64(16, "h")
        return pd.Series(np.where(ok, opens[ii], np.datetime64("NaT")))

    ny = lambda z: z.dt.tz_convert("America/New_York").dt.tz_localize(None)
    k8 = pads.dataset(str(EXT / "sec_fundamentals/raw/ZipLime__sec-8k-events/data/items")).to_table(
        columns=["cik", "item_code", "accepted_at", "is_amendment"], filter=pads.field("item_code") == "2.02").to_pandas()
    k8 = k8[~k8.is_amendment & k8.accepted_at.notna()].reset_index(drop=True)
    k8["at"] = ny(k8.accepted_at)
    k8 = k8[k8["at"] <= CUT + pd.Timedelta("1D")].reset_index(drop=True)
    k8["date"] = to_day(k8["at"])
    k8["cik"] = k8.cik.astype("int64")
    k8 = k8[k8.date.notna()][["cik", "date"]].drop_duplicates()
    ec = pd.read_parquet(EXT / "sec_fundamentals/raw/ZipLime__earnings-calendar/data/earnings/part-00000.parquet",
                         columns=["cik", "ticker", "announced_at", "session", "first_tradeable_session"])
    ec["first"] = pd.to_datetime(ec.first_tradeable_session)
    ec["at"] = ny(ec.announced_at)
    ec = ec[(ec["at"] <= CUT + pd.Timedelta("1D"))].reset_index(drop=True)
    ec["tk"] = ec.ticker.str.replace("-", ".", regex=False)
    ec["cik"] = pd.to_numeric(ec.cik, errors="coerce")
    a1 = ec.assign(date=to_day(ec["at"]))
    a1 = a1[a1.date.notna()]
    a2 = ec[(ec.session == "pre_market") & (ec["first"] <= CUT) & ec["first"].notna()].assign(date=lambda z: z["first"])
    cr = pd.concat([a1, a2])[["cik", "tk", "date"]]
    cr_t = pd.MultiIndex.from_frame(cr[["tk", "date"]].dropna().drop_duplicates())

    # company numbers of a stock: membership file (panel label), security master and calendar (ticker)
    m = pd.read_parquet(EXT / "us_smid_universe/clean/membership.parquet", columns=["label", "cik"]).dropna().drop_duplicates()
    ids = pd.read_parquet(EXT / "sec_fundamentals/raw/ZipLime__security-master/data/identifiers",
                          columns=["cik", "kind", "value", "valid_from", "valid_to", "is_current"])
    ids = ids[ids.kind == "ticker"].copy()
    ids["tk"] = ids.value.str.replace("-", ".", regex=False)
    ids["cik"] = ids.cik.astype("int64")
    st = s[["label", "pcol", "date", "sym"]].copy()
    st["tk"] = st.sym.str.replace("-", ".", regex=False)
    st["row"] = np.arange(len(st))
    pairs = [st[["row", "pcol", "date"]].merge(m.rename(columns={"label": "pcol"}), on="pcol")[["row", "date", "cik"]]]
    # security master: ticker valid on the day (90 days of slack)
    u = st[["tk"]].drop_duplicates().merge(ids, on="tk")
    j = st[["row", "tk", "date"]].merge(u[["tk", "cik", "valid_from", "valid_to", "is_current"]], on="tk")
    vf = pd.to_datetime(j.valid_from) - pd.Timedelta("90D")
    vt = pd.to_datetime(j.valid_to) + pd.Timedelta("90D")
    j = j[(j.date >= vf) & ((j.date <= vt) | j.is_current)]
    pairs.append(j[["row", "date", "cik"]])
    del j
    # calendar: ticker -> company, within 200 days
    cc = ec[["tk", "cik", "at"]].dropna()
    rng = cc.groupby(["tk", "cik"])["at"].agg(["min", "max"]).reset_index()
    j = st[["row", "tk", "date"]].merge(rng, on="tk")
    j = j[(j.date >= j["min"] - pd.Timedelta("200D")) & (j.date <= j["max"] + pd.Timedelta("200D"))]
    pairs.append(j[["row", "date", "cik"]])
    del j
    pairs = pd.concat(pairs, ignore_index=True).drop_duplicates(["row", "cik"])
    pairs["cik"] = pairs.cik.astype("int64")
    hit = pairs.merge(k8, on=["cik", "date"])
    res = np.zeros(len(s), bool)
    res[hit.row.to_numpy()] = True
    n8 = int(res.sum())
    hit = pairs.merge(cr.dropna(subset=["cik"]).assign(cik=lambda z: z.cik.astype("int64"))[["cik", "date"]].drop_duplicates(), on=["cik", "date"])
    res[hit.row.to_numpy()] = True
    res |= pd.MultiIndex.from_arrays([st.tk, st.date]).isin(cr_t)
    s["results"] = res
    matched = np.zeros(len(s), bool)
    matched[pairs.row.to_numpy()] = True
    print("results flags", int(res.sum()), "by 8-K", n8, "stocks without a company number: share", round(1 - matched.mean(), 4))
    assert s.date.max() <= CUT
    s.to_parquet(OUT / "stockday.parquet", index=False)
    print("written", len(s))


if __name__ == "__main__":
    main()
