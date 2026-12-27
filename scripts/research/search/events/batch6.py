# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""Third pass: ideas from published work (areas/literature.md). Variants fixed here before any figure was seen (26 Dec 2026).
Development only (cut 2021-12-31 in evlib). Dead names are in the panel (2016-2021).

ev54 (LT10) additions to the S&P 500, direct against migration from the S&P 400 (Vijh and Wang 2022; Greenwood and Sammon 2025). Actual announcement days from
     the public change list (ext/index_changes_zenodo). Announced after the close of day a, bought at the close of the next session, against SPY. Left out: stocks with
     fewer than 60 sessions of prices before (spin-offs, mergers: funds need not buy). A direct, to the effective close; B migrations, same window
     (control); C migrations bought at the effective close, held 6 sessions (the paper's ED to ED+5: +0.96%, t 2.5, 2016-20).
ev55 (LT01) early reporters (Gutierrez and Pfiffer 2024): companies with calendar quarters, report 15 to 60 days after quarter end, sorted by EXPECTED day (last year's
     day + 364); initial = weeks that end before half have reported, follow-on = weeks that begin after; mixed weeks dropped, weeks under 25 names dropped. Held from the last
     close before the week to its last close. A initial; B follow-on (control); C initial by the ACTUAL day (the paper's measurement, not tradable).
ev56 (LT12) insiders (Cohen, Malloy, Pomorski 2012; the definition as restated by Biggerstaff, Cicero, Wintoki 2015): officer or director with trades in each of the three calendar
     years before; routine = a calendar month with a trade in all three; else opportunistic. A stock with an opportunistic purchase public in month m, held month m+1;
     B the same purchases, held 126 sessions from the filing; C routine purchases as A (control).
ev57 (LT23) FOMC cycle (Cieslak, Morse, Vissing-Jorgensen 2019): day 0 = scheduled meeting (second day), weekdays counted, holidays are days; week 0 = days -1..3, week 2 = 9..13,
     week 4 = 19..23, week 6 = 29..33; days -6..-2 before the next meeting are week -1. US market above T-bills (French). A even weeks 2017-2021 (after the paper's data);
     B week 0 only 2017-2021; C even weeks 1994-2016 (the paper's years).
ev58 (LT24) beta paid on announcement days (Savor and Wilson 2014, data to 2011): scheduled CPI or PPI, jobs, Fed days. A SPHB minus SPLV on those days 2012-2021, other days
     beside; B SPY the same.
ev59 (LT27) month-end losers bought back (Nathan, Suominen, Tasa 2026): large stocks, 12-1 return known at T-4, held from the close of T-3 to T+3. A the 10 losers (bottom tenth) that
     fell most from T-9 to T-4; B all losers; C all winners (control).
ev60 (LT02) dividend payment days (Hartzmark and Solomon 2025): COUNTS ONLY of payment dates in the store.
usage: batch6.py [count] ev54 ..."""
import sys

import evlib as e
import numpy as np
import pandas as pd


def clus(x, dates):
    m = pd.Series(np.asarray(x, float), index=pd.PeriodIndex(dates, freq="M")); g = (m - m.mean()).groupby(level=0).sum()
    return m.mean() / (np.sqrt((g ** 2).sum()) / len(m))


def changes():
    d = e.STORE / "ext/index_changes_zenodo/raw"
    s = pd.read_excel(d / "S&P 500 Composition Changes 1970 - 2023.xlsx", header=None).iloc[2:, :8]; s.columns = ["an", "label", "ap", "rn", "rt", "rp", "chg", "ann"]
    m = pd.read_excel(d / "S&P MidCap 400 Component Changes 1995 - 2022.xlsx", header=None).iloc[2:, :7]; m.columns = ["at", "an", "ap", "rt", "rn", "rp", "chg"]
    for q in (s, m):
        q["chg"] = pd.to_datetime(q["chg"], errors="coerce")
    s["ann"] = pd.to_datetime(s["ann"], errors="coerce")
    s = s[s["label"].notna() & (s["label"] != "-") & s["chg"].between("2016-01-05", e.CUT)].copy()
    r = m[m["rt"].notna()]
    s["mig"] = [((r["rt"] == t) & ((r["chg"] - c).abs().dt.days <= 10)).any() for t, c in zip(s["label"], s["chg"])]
    return s


def ev54(count=False):
    s = changes(); c = e.panel().close; ix = c.index
    s["here"] = s["label"].isin(c.columns)
    s["i"] = ix.searchsorted(s["ann"].fillna(pd.Timestamp("2100-01-01")), side="right")      # first close after the announcement evening
    s["k"] = ix.searchsorted(s["chg"], side="right") - 1                                     # last close before index membership
    s["old"] = [bool(h) and c[t].iloc[max(i - 61, 0):i].notna().sum() >= 60 for t, h, i in zip(s["label"], s["here"], s["i"])]
    u = s[s["here"] & s["ann"].notna() & s["old"]]
    print("ev54 changes", len(s), "in panel", int(s["here"].sum()), "with day and 60 sessions", len(u), "| direct", int((~u["mig"]).sum()), "migration", int(u["mig"].sum()),
          "| sessions held", (u["k"] - u["i"]).describe()[["min", "50%", "max"]].tolist(), "| zero-length", int((u["k"] <= u["i"]).sum()), "| not in panel:", s.loc[~s["here"], "label"].tolist())
    if count:
        return
    r = e.base()["r"]; big = e.bench()["big"].to_numpy(); spy = r["SPY"].to_numpy()

    def go(nm, q, a, b):
        o = []
        for t, i, k in zip(q["label"], a, b):
            if k <= i or k >= len(ix):
                continue
            f = lambda z: np.prod(1 + np.nan_to_num(z[i + 1:k + 1])) - 1
            o.append((t, ix[i], f(r[t].to_numpy()) - f(spy), f(r[t].to_numpy()) - f(big), k - i))
        o = pd.DataFrame(o, columns=["t", "d", "x", "g", "n"]); x = o["x"] * 1e4; w = x[o["t"] != "TSLA"]
        yr = x.groupby(o["d"].dt.year).mean().round(0).to_dict()
        txt = (f"{len(o)} events, {o['n'].mean():.1f} sessions; vs SPY {x.mean():.0f} bp (t {clus(x, o['d']):.2f}), net of 10 bp {x.mean()-10:.0f}, median {x.median():.0f}, {np.mean(x > 0):.0%} up, "
               f"without TSLA {w.mean():.0f}, without best two {np.sort(x)[:-2].mean():.0f}; vs large EW {o['g'].mean()*1e4:.0f} (t {clus(o['g'], o['d']):.2f}); by year {yr}")
        print("ev54", nm, txt); e.log("ev54", nm, "2016-2021", txt)
    D, G = u[~u["mig"]], u[u["mig"]]
    go("A direct additions, announcement+1 to effective close", D, D["i"], D["k"]); go("B migrations, same window", G, G["i"], G["k"])
    go("C migrations, effective close + 6 sessions", G, G["k"], G["k"] + 6)


def ev55(count=False):
    from batch1 import earn
    x = earn().query("day >= '2014-06-01'"); pe = pd.to_datetime(x["period_end"])
    x = x.assign(pe=pe)[pe.dt.month.isin([3, 6, 9, 12]) & (pe.dt.day >= 25)]
    x = e.to_labels(x.sort_values("day").drop_duplicates(["cik", "pe"])[["cik", "day", "pe"]])
    ix = e.panel().close.index

    def label(z):
        z = z[(z["d"] - z["q"].dt.end_time.dt.normalize()).dt.days.between(15, 60)].copy()
        z["wk"] = z["d"].dt.normalize() - pd.to_timedelta(z["d"].dt.dayofweek, unit="D")
        n = z.groupby(["q", "wk"]).size().rename("n").reset_index(); g = n.groupby("q")["n"]
        n["hi"] = g.cumsum() / g.transform("sum"); n["lo"] = n["hi"] - n["n"] / g.transform("sum")
        n["part"] = np.where(n["hi"] <= .5, "initial", np.where(n["lo"] >= .5, "follow", "mixed")); n.loc[n["n"] < 25, "part"] = "thin"
        z = z.merge(n, on=["q", "wk"]); z = z[(z["wk"] >= "2016-02-01") & (z["wk"] <= "2021-12-20")]
        i0 = ix.searchsorted(z["wk"]) - 1; z["sig"] = i0 - 1; z["end"] = ix.searchsorted(z["wk"] + pd.Timedelta(days=4), side="right") - 1
        return z
    q = pd.PeriodIndex(x["pe"], freq="Q")
    X = label(x.assign(d=x["day"] + pd.Timedelta(days=364), q=q + 4)); Y = label(x.assign(d=x["day"], q=q))
    for nm, z in (("expected", X), ("actual", Y)):
        print("ev55", nm, z.groupby("part").agg(names=("label", "size"), weeks=("wk", "nunique")).to_dict("index"))
    m = X.merge(Y[["label", "q", "wk"]], on=["label", "q"], how="left", suffixes=("", "_a"))
    print("   expected week is the actual week", {k: round(float((v["wk"] == v["wk_a"]).mean()), 2) for k, v in m.groupby("part")})
    if count:
        return
    e.show("ev55", "A initial weeks, expected day", *e.book(X[X["part"] == "initial"], 5)); e.show("ev55", "B follow-on weeks, expected day", *e.book(X[X["part"] == "follow"], 5))
    e.show("ev55", "C initial weeks, actual day (not tradable)", *e.book(Y[Y["part"] == "initial"], 5))


def ev56(count=False):
    o = pd.read_parquet(e.STORE / "ext/sec_insider_trading/clean/open_market_trades.parquet",
                        columns=["issuer_cik", "insider_cik", "knowledge_date", "transaction_date", "transaction_code", "transaction_value", "revision", "is_officer", "is_director"])
    o["day"] = e.ny(o["knowledge_date"]).dt.normalize(); o["td"] = pd.to_datetime(o["transaction_date"], errors="coerce")
    o = o[(o["day"] <= e.CUT) & (o["td"] <= o["day"]) & (o["td"] >= "2005-01-01") & (o["revision"] == 1) & (o["is_officer"].astype(bool) | o["is_director"].astype(bool))]
    h = o[["insider_cik"]].assign(y=o["td"].dt.year, m=o["td"].dt.month).drop_duplicates()
    k = []
    for y in range(2016, 2022):
        w = h[h["y"].between(y - 3, y - 1)]; act = w.groupby("insider_cik")["y"].nunique(); act = act.index[act == 3]
        same = w.groupby(["insider_cik", "m"])["y"].nunique(); rt = same[same == 3].index.get_level_values(0).unique()
        k += [(i, y, i in rt) for i in act]
    k = pd.DataFrame(k, columns=["insider_cik", "y", "routine"]); print("ev56 classified insiders a year", k.groupby(["y", "routine"]).size().unstack().to_dict("index"))
    b = o[(o["transaction_code"] == "P") & o["transaction_value"].between(1e3, 1e9) & (o["day"] >= "2016-01-04")].copy(); b["y"] = b["td"].dt.year
    b = b.merge(k, on=["insider_cik", "y"]).rename(columns={"issuer_cik": "cik"}); b = e.to_labels(b[["cik", "day", "routine"]].drop_duplicates())
    ix = e.panel().close.index; b["mo"] = pd.PeriodIndex(b["day"], freq="M"); last = pd.Series(range(len(ix)), index=pd.PeriodIndex(ix, freq="M")).groupby(level=0).max()
    z = b.drop_duplicates(["label", "mo", "routine"]).copy(); z["sig"] = z["mo"].map(last); z["end"] = (z["mo"] + 1).map(last); z = z.dropna(subset=["end"]); z["end"] = z["end"].astype(int) + 1
    print("   stock-months", z.groupby("routine").size().to_dict(), "filings", b.groupby("routine").size().to_dict())
    if count:
        return
    f = b[~b["routine"]].copy(); f["sig"] = e.sig_index(f["day"])
    e.show("ev56", "A opportunistic purchases, next month", *e.book(z[~z["routine"]], 21)); e.show("ev56", "B opportunistic purchases, 126 sessions", *e.book(f, 126))
    e.show("ev56", "C routine purchases, next month (control)", *e.book(z[z["routine"]], 21))


def days(*k):
    v = pd.read_parquet(e.STORE / "ext/calendars/clean/events.parquet"); v["date"] = pd.to_datetime(v["date"])
    return v[v["event"].isin(k) & v["scheduled"].astype(bool) & (v["date"] <= e.CUT)]["date"].drop_duplicates().sort_values()


def ev57(count=False):
    f = pd.read_parquet(e.STORE / "ext/french/clean/f-f_research_data_factors_daily__factors_daily.parquet"); f = f[f.index <= e.CUT]
    k = [c for c in f["series"].unique() if "mkt" in c.lower()][0]; m = f[f["series"] == k]["value"].astype(float).sort_index()
    m = m / (100 if m["1994":].std() > .2 else 1)
    print("ev57 market column check: daily sd", round(m["1994":].std() * 100, 2), "%"); assert .8 < m["1994":].std() * 100 < 1.5
    d = days("FOMC_SCHEDULED"); d = d[d >= "1993-10-01"]; bd = pd.bdate_range("1993-10-01", e.CUT); p = bd.searchsorted(d)
    wk = pd.Series(np.nan, index=bd); i = np.arange(len(bd))
    prev = np.searchsorted(p, i, side="right") - 1
    since = np.where(prev >= 0, i - p[np.clip(prev, 0, None)], np.nan); nx = np.searchsorted(p, i, side="left"); to = np.where(nx < len(p), i - p[np.clip(nx, None, len(p) - 1)], -99)
    wk[:] = np.floor((since + 1) / 5); wk[(to >= -6) & (to <= -2)] = -1; wk[to == -1] = 0; wk[wk == 7] = np.nan
    w = wk.reindex(m.index); print("   sessions by week 1994-2021", w["1994":].value_counts().sort_index().to_dict())
    if count:
        return
    for nm, a, z, ev in (("A even weeks 2017-2021", "2017", "2021", (0, 2, 4, 6)), ("B week 0 only 2017-2021", "2017", "2021", (0,)), ("C even weeks 1994-2016", "1994", "2016", (0, 2, 4, 6))):
        r, q = m[a:z], w[a:z]; I = q.isin(ev); O = q.notna() & ~I
        t = (r[I].mean() - r[O].mean()) / np.sqrt(r[I].var() / I.sum() + r[O].var() / O.sum())
        sw = I.astype(int).diff().abs().fillna(0); net = r * I - 5e-4 * sw; sh = lambda v: v.mean() / v.std() * 252 ** .5
        al, ta, be = e.ols_alpha(net.to_numpy(), r.to_numpy()[:, None])
        txt = (f"in {r[I].mean()*1e4:.1f} bp a day ({I.sum()}), out {r[O].mean()*1e4:.1f} (t of difference {t:.2f}); above T-bills net 5 bp a side {net.mean()*25200:.1f}% a year, Sharpe {sh(net):.2f}, market {r.mean()*25200:.1f}%, {sh(r):.2f}; "
               f"alpha {al*100:.1f}% (t {ta:.2f}), beta {be[0]:.2f}; {sw.sum()/(len(r)/252):.0f} trades a year; in minus out by year { {int(y): round((r[I & (r.index.year == y)].mean()-r[O & (r.index.year == y)].mean())*1e4) for y in sorted(set(r.index.year))} if a == '2017' else ''}")
        print("ev57", nm, txt); e.log("ev57", nm, f"{a}-{z}", txt)


def ev58(count=False):
    from batch5 import fund, rate
    d = days("CPI", "PPI", "EMPLOYMENT", "FOMC_SCHEDULED"); h, l = fund("SPHB").align(fund("SPLV"), "inner"); s = fund("SPY"); s = (s - rate(s.index))
    print("ev58 days", int(s["2012":].index.isin(d).sum()), "of", len(s["2012":]))
    if count:
        return
    for nm, r, c in (("A SPHB minus SPLV", (h - l)["2012":], 20), ("B SPY above T-bills", s["2012":], 10)):
        I = r.index.isin(d); g = lambda q: (q[q.index.isin(d)].mean() - q[~q.index.isin(d)].mean()) * 1e4
        t = (r[I].mean() - r[~I].mean()) / np.sqrt(r[I].var() / I.sum() + r[~I].var() / (~I).sum())
        txt = f"on the days {r[I].mean()*1e4:.1f} bp (t {r[I].mean()/r[I].std()*I.sum()**.5:.2f}, {I.sum()} days), others {r[~I].mean()*1e4:.1f}, difference t {t:.2f}; 2012-16 {g(r[:'2016']):.1f}, 2017-21 {g(r['2017':]):.1f}; cost a round trip {c} bp"
        print("ev58", nm, txt); e.log("ev58", nm, "2012-2021", txt)


def ev59(count=False):
    b = e.base(); r, big = b["r"], b["big"]; L = np.log1p(r.clip(lower=-.99)).fillna(0); C = L.cumsum(); ix = r.index
    k = np.flatnonzero(np.diff(ix.month) != 0); A, B, W = [], [], []
    for T in k:
        s = T - 4
        if s < 253 or T + 4 >= len(ix):
            continue
        ok = big.iloc[s] & r.iloc[s - 252:s + 1].notna().all(); ok &= ~ok.index.isin(["SPY", "IWM", "IJR", "IJH"])
        mom = (C.iloc[s - 21] - C.iloc[s - 252])[ok]; lo = mom.index[mom.rank(pct=True) <= .1]; hi = mom.index[mom.rank(pct=True) > .9]
        fall = (C.iloc[s] - C.iloc[T - 10])[lo].nsmallest(10).index
        A += [(t, s) for t in fall]; B += [(t, s) for t in lo]; W += [(t, s) for t in hi]
    print("ev59 months", len(set(s for _, s in A)), "stock-months", len(A), len(B), len(W))
    if count:
        return
    for nm, z, n in (("A ten losers sold hardest, T-3 to T+3", A, 10), ("B all losers", B, 20), ("C all winners (control)", W, 20)):
        e.show("ev59", nm, *e.book(pd.DataFrame(z, columns=["label", "sig"]), 6, min_names=n), period="2017-2021")


def ev60(count=False):
    a = pd.read_parquet(e.STORE / "ext/alpaca_daily/corporate_actions.parquet", columns=["type", "symbol", "ex_date", "payable_date", "rate"]); a["ex"] = pd.to_datetime(a["ex_date"], errors="coerce")
    a = a[(a["type"] == "cash_dividends") & (a["ex"] <= e.CUT)]; c = e.panel().close.columns; a = a[a["symbol"].isin(c)]
    q = a.assign(has=a["payable_date"].notna()).groupby(pd.PeriodIndex(a["ex"], freq="Q"))["has"].agg(["mean", "size"]); print(q.round(3).T.to_string())
    s = e.base()["r"]["SPY"]; txt = []
    for y in ("2020", "2021"):
        v = s[y].std() * 1e4; txt.append(f"{y}: SPY daily sd {v:.0f} bp, standard error of 90 against 160 days {v*np.sqrt(1/90+1/160):.0f} bp")
    full = q.index[q["mean"] > .95].min(); print("first quarter with payment dates", full, "|", "; ".join(txt), "| published effect 5 bp (top 50 days)")


if __name__ == "__main__":
    arg = sys.argv[1:]; c = "count" in arg
    for k in [z for z in arg if z != "count"] or [f"ev{i}" for i in range(54, 61)]:
        globals()[k](c)
