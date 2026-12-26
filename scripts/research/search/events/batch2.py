# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""Second batch of screens; variants fixed here before any figure was seen.
usage: batch2.py divmonth|earpersist|peers|filings|ndx|taxloss|auctions|late|shares"""
import sys

import evlib as e
import numpy as np
import pandas as pd
from batch1 import FUND, actions, earn, items, react


def tl(x, lags=3):
    return round(e.tstat(x, lags), 2)


def monthly(idea, name, s, period, per_year=12):
    """Monthly return difference in bp: mean, t, halves, best-year share."""
    s = s.dropna()
    y = s.groupby(s.index.year).sum()
    h = len(s) // 2
    txt = (f"n {len(s)} mean {s.mean()*1e4:.1f} bp/month t {tl(s)}; first half {s.iloc[:h].mean()*1e4:.1f}, second "
           f"{s.iloc[h:].mean()*1e4:.1f}; positive years {(y > 0).mean():.0%}; best year {y.max() / y.sum() if y.sum() else 0:.0%}")
    print(f"  {name:62s} {txt}")
    e.log(idea, name, period, txt)


def wide():
    W = e.STORE / "daily_wide"
    c = pd.read_parquet(W / "close.parquet").loc["1999-01-04":"2021-12-31"]
    raw = pd.read_parquet(W / "close_raw.parquet").reindex_like(c)
    m = pd.read_csv(e.STORE / "meta/sp500_membership.csv")
    mem = pd.DataFrame(False, index=c.index, columns=c.columns)
    for r in m.itertuples():
        if r.ticker in mem:
            mem.loc[r.start:(r.end if isinstance(r.end, str) else None), r.ticker] = True
    k = mem.any()
    return c.loc[:, k], raw.loc[:, k], mem.loc[:, k]


def divmonth():
    """Expected dividend month (Hartzmark and Solomon 2013). S&P 500 members, 2001-2021, dividends read off adjusted
    against raw closes. A payer is in its month t if it went ex 3, 6, 9 or 12 months ago with a quarterly rhythm (an
    ex-day in month t-3 or t-12). A: expected payers minus the payers not expected (equal weights), monthly, traded at
    the month's turn (rule uses months to t-2 only, so lag 1 holds); B: buy 10 sessions before the expected ex-day
    (last year's + 364 days), sell at the close before it, against the equal weight; C: A in the top half by yield."""
    c, raw, mem = wide()
    d = (raw.shift() * (c / c.shift()) - raw)               # cash per share implied by the adjusted close
    dy = d / raw.shift()
    ex = (dy > 5e-4) & (dy < .05)
    split = (raw / raw.shift() - c / c.shift()).abs() > .06
    ex &= ~split
    mo = pd.PeriodIndex(c.index, freq="M")
    E = ex.groupby(mo).any()
    yld = dy.where(ex).groupby(mo).sum()
    last = c.groupby(mo).last()
    r = last.pct_change(fill_method=None)
    M = mem.groupby(mo).first() & last.shift().notna()
    payer = E.shift(1, fill_value=False)
    n12 = sum(E.shift(k, fill_value=False).astype(int) for k in range(1, 13))
    payer = (n12 >= 3) & (n12 <= 5) & M
    exp = payer & (E.shift(3, fill_value=False) | E.shift(12, fill_value=False))
    oth = payer & ~exp
    r = r.clip(-.9, 3)
    A = (r.where(exp).mean(axis=1) - r.where(oth).mean(axis=1))["2001":]
    A.index = A.index.to_timestamp()
    hit = E.where(exp).sum().sum() / exp.sum().sum()
    print("   expected month right", round(float(hit), 2), "; names a month", int(exp.sum(axis=1)["2001":].mean()),
          int(oth.sum(axis=1)["2001":].mean()))
    monthly("ev11", "A expected payers minus other payers", A, "2001-2021")
    monthly("ev11", "  A, 2011-2021 only (sub-period)", A["2011":], "2011-2021")
    yy = sum(yld.shift(k).fillna(0) for k in range(1, 13)).where(payer).rank(axis=1, pct=True) > .5
    C = (r.where(exp & yy).mean(axis=1) - r.where(oth & yy).mean(axis=1))["2001":]
    C.index = C.index.to_timestamp()
    monthly("ev11", "C the same, higher-yield half", C, "2001-2021")
    LO = (r.where(exp).mean(axis=1) - r.where(M).mean(axis=1))["2001":]
    LO.index = LO.index.to_timestamp()
    monthly("ev11", "  long side: expected payers minus all members", LO, "2001-2021")
    print("   turnover of the long side a month (one way)", round(float((exp & ~exp.shift(1, fill_value=False)).sum().sum() / exp.sum().sum()), 2))
    dr = c.pct_change(fill_method=None)
    ew = dr.where(mem).clip(-.9, 3).mean(axis=1).fillna(0).to_numpy()
    R = dr.fillna(0).to_numpy()
    t, j = np.nonzero((ex & mem).to_numpy())
    p = c.index.searchsorted(c.index[t] + pd.Timedelta(days=364))
    g = (p < len(c) - 1) & (p > 300)
    p, j = p[g], j[g]
    y = np.array([np.prod(1 + R[a - 10:a - 0, k]) - np.prod(1 + ew[a - 10:a]) for a, k in zip(p, j)])
    s = pd.Series(y, index=c.index[p]).groupby(pd.PeriodIndex(c.index[p], freq="M")).mean()
    s.index = s.index.to_timestamp()
    monthly("ev11", "B 10 sessions before the expected ex-day, per event", s["2001":], "2001-2021")


def earpersist():
    """Does a stock that rose on its last reports rise on the next? Score: mean of the last four reaction z (all known).
    Held from 4 sessions before the expected day to 2 after (as ev07). A: top fifth, large; B: bottom fifth, large;
    C: top fifth, small."""
    x = react(e.to_labels(earn().query("day >= '2016-03-01'").drop_duplicates(["cik", "day"])))
    x = x.dropna(subset=["z"]).sort_values(["label", "day"])
    x["score"] = x.groupby("label")["z"].transform(lambda s: s.clip(-6, 6).rolling(4).mean())
    third = x.groupby("label")["day"].shift(3)                # last year's date of the NEXT report
    x["exp"] = third + pd.Timedelta(days=364)
    c = e.panel().close
    pos = c.index.searchsorted(x["exp"].fillna(pd.Timestamp("2099-01-01")))
    x["sig"], x["end"] = pos - 5, pos + 2
    x = x[x["score"].notna() & x["exp"].notna() & (x["end"] < len(c)) & (x["sig"] > x["r0"] + 5)]
    x["q"] = x.groupby(pd.PeriodIndex(x["exp"], freq="Q"))["score"].rank(pct=True)
    big = e.base()["big"].to_numpy()[x["sig"], c.columns.get_indexer(x["label"])]
    e.show("ev12", "A top fifth of past reactions, large", *e.book(x[(x["q"] > .8) & big], 6))
    e.show("ev12", "B bottom fifth, large", *e.book(x[(x["q"] <= .2) & big], 6))
    e.show("ev12", "C top fifth, small", *e.book(x[(x["q"] > .8) & ~big], 6))


def peers():
    """Early reporters speak for their industry (90 SIC-based industries). When at least 2 large members of an industry
    have reported in the last 10 sessions, members not having reported for 60 days are held 10 sessions if the mean
    reaction z of the early ones is above +1.5 (A), below -1.5 (B). C: A with large stocks only."""
    k = pd.read_parquet(e.STORE / "ext/us_smid_universe/clean/membership.parquet", columns=["label", "industry", "date"])
    ind = k.dropna().sort_values("date").drop_duplicates("label", keep="last").set_index("label")["industry"]
    x = react(e.to_labels(earn().query("day >= '2016-01-01'").drop_duplicates(["cik", "day"]))).dropna(subset=["z"])
    x["ind"] = x["label"].map(ind)
    c = e.panel().close
    big, ok = e.base()["big"].to_numpy(), e.base()["ok"].to_numpy()
    x["big"] = big[x["r0"], c.columns.get_indexer(x["label"])]
    lastrep = {l: g["r0"].to_numpy() for l, g in x.groupby("label")}
    byind = {i: [l for l in g.index if l in c.columns] for i, g in ind.groupby(ind)}
    up, dn = [], []
    for i, g in x[x["big"]].groupby("ind"):
        g = g.sort_values("r0")
        r0, z = g["r0"].to_numpy(), g["z"].clip(-6, 6).to_numpy()
        for t in np.unique(r0):
            w = (r0 <= t) & (r0 > t - 10)
            if w.sum() < 2:
                continue
            m = z[w].mean()
            if abs(m) < 1.5:
                continue
            for l in byind[i]:
                q = lastrep.get(l)
                if q is None or not ok[t, c.columns.get_loc(l)]:
                    continue
                past = q[q <= t]
                if len(past) and 40 <= t - past[-1] <= 75:
                    (up if m > 0 else dn).append((l, t))
    up, dn = (pd.DataFrame(v, columns=["label", "sig"]) for v in (up, dn))
    e.show("ev13", "A peers of good early reporters, hold 10", *e.book(up, 10))
    e.show("ev13", "B peers of bad early reporters, hold 10 (long side)", *e.book(dn, 10))
    j = c.columns.get_indexer(up["label"])
    e.show("ev13", "C as A, large only", *e.book(up[big[up["sig"], j]], 10))


def filings():
    """Corporate news by 8-K item, hold 60. A: 2.05 (restructuring plan); B: 5.02 (officer or director leaves or joins)
    when the stock is down 30% or more in 252 sessions (new management after a fall); C: 4.01, 4.02 or 2.06 (auditor
    change, statements withdrawn, impairment), long side shown (what a holder should avoid)."""
    mk = lambda q: q.assign(sig=e.sig_index(q["day"]))  # noqa: E731
    e.show("ev14", "A restructuring 2.05, hold 60", *e.book(mk(items(["2.05"])), 60))
    q = mk(items(["5.02"]))
    c = e.panel().close
    fall = (c / c.shift(252) - 1).to_numpy()[q["sig"], c.columns.get_indexer(q["label"])]
    e.show("ev14", "B 5.02 after a fall of 30%, hold 60", *e.book(q[fall <= -.3], 60))
    e.show("ev14", "C 4.01/4.02/2.06, hold 60 (long side)", *e.book(mk(items(["4.01", "4.02", "2.06"])), 60))


def ndx():
    """Nasdaq-100 changes, desk membership file 2008-2021, daily store (survivors). A: additions of the December
    reconstitution, bought the session after the announcement (known list, about 5 sessions before), sold on the
    effective day; B: all deletions still trading, held 126 sessions from the close after; C: all additions, held 126
    from the close after. All against QQQ."""
    m = pd.read_csv(e.STORE / "meta/ndx100_membership.csv")
    c = pd.read_parquet(e.STORE / "daily_wide/close.parquet").loc["2007-01-01":"2021-12-31"]
    q = pd.read_parquet(e.STORE / "daily/QQQ.parquet")
    q = (q.set_index("date")["close"] if "date" in q else q["close"]).reindex(c.index)
    ev = pd.read_parquet(e.STORE / "ext/calendars/clean/events.parquet")
    nq = ev[ev["event"].astype(str).str.contains("NASDAQ|NDX", case=False)]
    print("   calendar rows", nq["event"].value_counts().to_dict())
    ann = pd.to_datetime(nq[nq["event"].str.contains("ANN", case=False)]["date"])
    add = m[(m["start"] >= "2008-01-01") & (m["start"] <= "2021-12-31")]
    rel = lambda t, a, b: c[t].iloc[b] / c[t].iloc[a] - q.iloc[b] / q.iloc[a]  # noqa: E731

    def out(name, rows):
        s = pd.Series([v for _, v in rows], index=pd.PeriodIndex([d for d, _ in rows], freq="M")).dropna() * 1e4
        g = (s - s.mean()).groupby(level=0).sum()
        t = s.mean() / (np.sqrt((g ** 2).sum()) / len(s))
        txt = f"n {len(s)} mean {s.mean():.0f} bp vs QQQ t {t:.2f} median {s.median():.0f}"
        print("  ", name, txt)
        e.log("ev15", name, "2008-2021", txt)
    A = []
    for r in add.itertuples():
        d = pd.Timestamp(r.start)
        if r.ticker in c and d.month == 12:
            a = ann[(ann < d) & (ann > d - pd.Timedelta(days=20))]
            if len(a):
                i0, i1 = c.index.searchsorted(a.iloc[-1], side="right"), c.index.searchsorted(d) - 1
                if i1 > i0:
                    A.append((d, rel(r.ticker, i0, i1)))
    out("A December additions, announcement+1 to effective", A)
    dele = m[m["end"].notna() & (m["end"] >= "2008-01-01") & (m["end"] <= "2021-06-15")]
    for nm, z, col in (("B deletions, 126 sessions", dele, "end"), ("C additions, 126 sessions",
                                                                    add[add["start"] <= "2021-06-15"], "start")):
        L = []
        for r in z.itertuples():
            i = c.index.searchsorted(pd.Timestamp(getattr(r, col))) + 1
            if r.ticker in c and i + 126 < len(c):
                L.append((c.index[i], rel(r.ticker, i, i + 126)))
        out(nm, L)


def taxloss():
    """Year-end rebound of the year's losers. Bought at the close 5 sessions before year end, sold at the close of the
    fifth session... A: small stocks (daily store 2001-2021, survivors), bottom tenth by return since January, price
    >= 3, held to the 10th session of January; B: the same in the checked panel 2016-2021 (dead names in); C: A held to
    the end of January. All against the equal weight of the same universe."""
    W = e.STORE / "daily_wide"
    c = pd.read_parquet(W / "close.parquet").loc["1999-12-01":"2021-12-31"]
    raw = pd.read_parquet(W / "close_raw.parquet").reindex_like(c)
    vol = pd.read_parquet(W / "volume.parquet").reindex_like(c)

    def run(c, raw, dv, years, stop, univ=None):
        out = {}
        for y in years:
            i = c.index.searchsorted(pd.Timestamp(f"{y}-12-31"), side="right") - 1
            s, b = i - 6, i - 5                                  # signal, fill one close later
            j0 = c.index.searchsorted(pd.Timestamp(f"{y-1}-12-31"), side="right") - 1
            nx = i + stop
            if nx >= len(c) or j0 < 0:
                continue
            ytd = c.iloc[s] / c.iloc[max(j0, 0)] - 1
            ok = (raw.iloc[s] >= 3) & (dv.iloc[s] >= 2e6) & (dv.iloc[s] <= 1e8) & ytd.notna() & c.iloc[b].notna()
            if univ is not None:
                ok &= univ.iloc[s]
            r = c.iloc[b:nx + 1].ffill().iloc[-1] / c.iloc[b] - 1
            u = r[ok]
            lo = u[ytd[ok].rank(pct=True) <= .1]
            out[y + 1] = lo.clip(-.9, 3).mean() - u.clip(-.9, 3).mean()
        return pd.Series(out)

    def out(name, s, per):
        t = s.mean() / s.std() * len(s) ** .5
        txt = f"years {len(s)} mean {s.mean()*1e4:.0f} bp t {t:.2f} positive {(s > 0).mean():.0%} without best {s.drop(s.idxmax()).mean()*1e4:.0f} last ten {s.iloc[-10:].mean()*1e4:.0f}"
        print("  ", name, txt, (s * 100).round(1).to_dict())
        e.log("ev16", name, per, txt)
    dv = (raw * vol).rolling(60, min_periods=40).median()
    out("A store, to 10th session", run(c, raw, dv, range(2000, 2021), 10), "2001-2021")
    out("C store, to end of January", run(c, raw, dv, range(2000, 2021), 20), "2001-2021")
    p, b = e.panel(), e.base()
    out("B panel with dead names, to 10th session", run(p.close, p.price, b["dv"], range(2016, 2021), 10, p.member),
        "2017-2021")


def auctions():
    """Treasury auction cycle (Lou, Yan, Zhang 2013): yields rise into and fall after auctions. Long IEF for 5 sessions
    from the close of the auction day of a 10-year note (A) against all days of IEF; B: TLT after 30-year bonds;
    C: hold IEF only OUTSIDE the 5 sessions before a 10-year auction against always IEF."""
    a = pd.read_parquet(e.STORE / "ext/calendars/clean/auctions.parquet")
    a = a[~a["tips"].astype(bool) & (pd.to_datetime(a["auction_date"]) <= e.CUT)]
    print("   terms", a["original_term"].value_counts().head(12).to_dict())
    for nm, tk, term in (("A IEF after 10-year auctions", "IEF", "10-Year"), ("B TLT after 30-year auctions", "TLT", "30-Year")):
        q = pd.read_parquet(e.STORE / f"daily/{tk}.parquet")
        q = (q.set_index("date")["close"] if "date" in q else q["close"]).loc[:"2021-12-31"]
        r = q.pct_change()
        d = pd.to_datetime(a[a["original_term"].astype(str).str.startswith(term)]["auction_date"]).drop_duplicates()
        s = q.index.searchsorted(d)
        s = s[(s > 5) & (s < len(q) - 6)]
        post, pre = np.zeros(len(q), bool), np.zeros(len(q), bool)
        for i in s:
            post[i + 1:i + 6] = True
            pre[i - 4:i + 1] = True
        m = lambda f: (round(r[f].mean() * 1e4, 2), int(f.sum()))  # noqa: E731
        z = r.fillna(0)
        dm = z - z.mean()
        for lab, f in (("post", post), ("pre", pre)):
            t = e.tstat(np.where(f, z[f].mean() * 0 + z, np.nan)) if False else (z[f].mean() - z[~f].mean()) / np.sqrt(
                z[f].var() / f.sum() + z[~f].var() / (~f).sum())
            txt = f"auctions {len(s)}; {lab} days {m(f)} other days {m(~f)} bp, t of difference {t:.2f}; 2012-21 {round(r[f & (q.index >= '2012')].mean()*1e4,2)} vs {round(r[~f & (q.index >= '2012')].mean()*1e4,2)}"
            print("  ", nm, txt)
            e.log("ev17", f"{nm} {lab}", f"{q.index[0].year}-2021", txt)
        del dm


def late():
    """No news is bad news: a company whose last three release dates kept within 3 days of the year before has not
    reported 5 sessions after its expected day. A: held 20 sessions (long side shown), all; B: large only;
    C: signal at 2 sessions after the expected day."""
    x = e.to_labels(earn().query("day >= '2014-01-01'").drop_duplicates(["cik", "day"])).sort_values(["label", "day"])
    c = e.panel().close
    rows = {5: [], 2: []}
    for lab, g in x.groupby("label"):
        d = g["day"].to_numpy()
        for i in range(len(d)):
            exp = d[i] + np.timedelta64(364, "D")
            back = d[i] - np.timedelta64(364, "D")
            if exp > np.datetime64("2021-11-30") or exp < np.datetime64("2016-03-01"):
                continue
            if np.abs(d - back).min() > np.timedelta64(3, "D"):
                continue
            p = c.index.searchsorted(exp)
            for k in rows:
                t = c.index[p + k]
                if not ((d >= exp - np.timedelta64(30, "D")) & (d <= t.to_datetime64())).any():
                    rows[k].append((lab, p + k))
    A, C = (pd.DataFrame(rows[k], columns=["label", "sig"]) for k in (5, 2))
    e.show("ev18", "A 5 sessions late, hold 20 (long side)", *e.book(A, 20))
    j = c.columns.get_indexer(A["label"])
    e.show("ev18", "B large only", *e.book(A[e.base()["big"].to_numpy()[A["sig"], j]], 20))
    e.show("ev18", "C 2 sessions late", *e.book(C, 20))


def shares():
    """Share count from the cover of 10-Q and 10-K (XBRL), split-adjusted by the action feed. Event: the filing that
    first shows a fall of at least 5% against a year ago (A, hold 252), a rise of 10% or more (B, long side shown), a fall
    of at least 5% with the stock down 20% or more in 252 sessions (C: buying back after a fall)."""
    s = pd.read_parquet(FUND / "DenyTranDFW__edgar_xbrl_companyfacts/EntityCommonStockSharesOutstanding.parquet")
    print("   columns", list(s.columns))
    cl = {k.lower(): k for k in s.columns}
    s = s.rename(columns={cl.get("cik", "cik"): "cik", cl.get("val", "val"): "val", cl.get("filed", "filed"): "filed",
                          cl.get("end", "end"): "end"})
    s["filed"], s["end"] = pd.to_datetime(s["filed"], errors="coerce"), pd.to_datetime(s["end"], errors="coerce")
    s["val"] = pd.to_numeric(s["val_text"], errors="coerce")
    s = s[(s["filed"] >= "2014-06-01") & (s["filed"] <= e.CUT) & (s["val"] > 1e6)]
    s["cik"] = s["source_folder"].str.extract(r"CIK(\d{10})")[0]
    n = s.groupby(["cik", "end"])["val"].nunique()             # several share classes on one cover: leave out
    s = s.groupby(["cik", "end"], as_index=False).agg(val=("val", "first"), filed=("filed", "min"))
    s = s.merge(n.rename("n").reset_index(), on=["cik", "end"]).query("n == 1").sort_values(["cik", "end"])
    a = s.rename(columns={"end": "e0", "val": "v0"})[["cik", "e0", "v0"]]
    s["key"] = s["end"] - pd.Timedelta(days=365)
    s = pd.merge_asof(s.sort_values("key"), a.sort_values("e0"), left_on="key", right_on="e0", by="cik",
                      direction="nearest", tolerance=pd.Timedelta(days=25)).dropna(subset=["v0"])
    s["day"] = s["filed"]
    s = e.to_labels(s)
    sp = actions()
    sp = sp[sp["type"].isin(["forward_splits", "reverse_splits"])]
    f = {k: list(zip(g["ex"], g["new_rate"] / g["old_rate"])) for k, g in sp.groupby("symbol")}
    s["adj"] = [np.prod([q for d, q in f.get(l, []) if a0 < d <= e1] or [1]) for l, a0, e1 in
                zip(s["label"], s["e0"], s["end"])]
    s["chg"] = s["val"] / (s["v0"] * s["adj"]) - 1
    s = s.drop(columns="end")[s["chg"].abs() < .6].sort_values(["label", "filed"])
    s["pc"] = s.groupby("label")["chg"].shift()
    s["sig"] = e.sig_index(s["day"])
    c = e.panel().close
    fall = (c / c.shift(252) - 1).to_numpy()[s["sig"], c.columns.get_indexer(s["label"])]
    dn = (s["chg"] <= -.05) & ~(s["pc"] <= -.05)
    e.show("ev19", "A share count down 5%+, hold 252", *e.book(s[dn], 252))
    e.show("ev19", "B share count up 10%+, hold 252 (long side)", *e.book(s[(s["chg"] >= .10) & ~(s["pc"] >= .10)], 252))
    e.show("ev19", "C as A after a fall of 20%", *e.book(s[dn & (fall <= -.2)], 252))


if __name__ == "__main__":
    for k in sys.argv[1:]:
        globals()[k]()
