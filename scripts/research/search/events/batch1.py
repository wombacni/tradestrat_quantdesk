# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""First screens of the events area. Variants were written here before any figure was seen.
usage: batch1.py merger|insider|news|index|pead|season|premium|bigrev|split|dividend"""
import sys

import evlib as e
import numpy as np
import pandas as pd

FUND = e.STORE / "ext/sec_fundamentals/raw"


def items(codes):
    """8-K items filed 2016-2021 with the New York day on which they were public (from EDGAR acceptance)."""
    f = e.SCRATCH / "items8k.parquet"
    if not f.exists():
        keep = ["cik", "item_code", "is_amendment", "knowledge_date", "filing_date"]
        raw = pd.concat([pd.read_parquet(p, columns=keep) for p in
                         sorted((FUND / "ZipLime__sec-8k-events/data/items").glob("*.parquet"))])
        e.SCRATCH.mkdir(parents=True, exist_ok=True)
        raw[raw["filing_date"].astype(str).str[:4] <= "2021"].to_parquet(f)
    i = pd.read_parquet(f, filters=[("item_code", "in", codes)])
    i = i[~i["is_amendment"].astype(bool) & (i["filing_date"].astype(str) >= "2015-12-01")]
    i["day"] = e.ny(i["knowledge_date"]).dt.normalize()
    return e.to_labels(i[["cik", "item_code", "day"]])


def abnormal():
    b, bm = e.base(), e.bench()
    r = b["r"]
    B = np.where(b["big"].to_numpy(), bm[["big"]].to_numpy(), bm[["small"]].to_numpy())
    return r - B


def grid(ev, before, after):
    """True on sessions sig-before .. sig+after around each event (sessions, per label)."""
    c = e.panel().close
    m = np.zeros(c.shape, bool)
    j = c.columns.get_indexer(ev["label"])
    s = e.sig_index(ev["day"])
    for k in range(-before, after + 1):
        t = s + k
        g = (t >= 0) & (t < len(c)) & (j >= 0)
        m[t[g], j[g]] = True
    return m


def merger():
    """Deal stocks: jump of at least 10% over the size group on day d, then d..d+3 closes within 2.5%.
    A: with an 8-K item 1.01 public in d-1..d+3; B: without that condition; C: A, sold the day after a close 8%
    below the post-jump level (break exit). Bought at the close of d+4, held to the end or 252 sessions."""
    ab, p = abnormal().to_numpy(), e.panel()
    px = p.close.to_numpy()
    T = len(px)
    k8 = grid(items(["1.01"]), 0, 0)
    rows = []
    for d, j in np.argwhere(ab > .10):
        if d + 5 >= T or d < 25:
            continue
        w = px[d:d + 4, j]
        if np.isnan(w).any() or w.max() / w.min() - 1 > .025:
            continue
        rows.append((p.close.columns[j], d + 3, k8[max(d - 1, 0):d + 4, j].any(), w[-1], j))
    x = pd.DataFrame(rows, columns=["label", "sig", "filed", "lvl", "j"])
    fin = []
    for r in x.itertuples():
        path = px[r.sig + 1:, r.j]
        hit = np.flatnonzero(path < .92 * r.lvl)
        fin.append(min(r.sig + 253, r.sig + 1 + hit[0] + 1 if len(hit) else 10**9))
    A = x[x["filed"]]
    e.show("ev01", "A 8-K 1.01, hold to end/252d", *e.book(A, 252))
    tr, d = e.book(A, 252)
    ended = tr["exit"].to_numpy() >= [e.panel().close.columns.size and e.sig_index(pd.Series([e.panel().close[
        k].last_valid_index()]))[0] for k in tr["label"]]
    print("   share whose series ended inside the holding period", ended.mean().round(2),
          "; mean raw return", (tr["ret"].mean() * 100).round(2), "median", (tr["ret"].median() * 100).round(2),
          "; worst", tr["ret"].nsmallest(5).round(2).tolist())
    e.show("ev01", "B no filing condition", *e.book(x, 252))
    e.show("ev01", "C as A with break exit", *e.book(A.assign(end=np.array(fin)[x["filed"].to_numpy()]), 252))


def insider():
    """Open-market purchases (code P, value 1e3..1e9, not flagged 10b5-1), known by EDGAR acceptance.
    A: third distinct insider within 30 days, joint value >= 200k, hold 60; B: A after a fall of 20% or more in 126
    sessions; C: purchase by CEO/CFO of at least 250k, hold 60. Not tested again within 60 sessions."""
    o = pd.read_parquet(e.STORE / "ext/sec_insider_trading/clean/open_market_trades.parquet",
                        columns=["issuer_cik", "insider_cik", "knowledge_date", "transaction_code", "transaction_value",
                                 "is_10b5_1", "officer_title", "revision", "is_officer", "is_director"],
                        filters=[("transaction_code", "==", "P")])
    o["day"] = e.ny(o["knowledge_date"]).dt.normalize()
    o = o[(o["day"] >= "2015-12-01") & (o["day"] <= e.CUT) & o["transaction_value"].between(1e3, 1e9)
          & (o["revision"] == 1) & (o["is_10b5_1"] != True)]  # noqa: E712
    o = o[o["is_officer"].astype(bool) | o["is_director"].astype(bool)]
    d = o.groupby(["issuer_cik", "day", "insider_cik"], as_index=False)["transaction_value"].sum()
    rows = []
    for cik, g in d.groupby("issuer_cik"):
        g = g.sort_values("day")
        days, who, val = g["day"].to_numpy(), g["insider_cik"].to_numpy(), g["transaction_value"].to_numpy()
        for t in np.unique(days):
            w = (days <= t) & (days > t - np.timedelta64(30, "D"))
            if len(set(who[w])) >= 3 and val[w].sum() >= 2e5:
                rows.append((cik, t))
    A = e.to_labels(pd.DataFrame(rows, columns=["cik", "day"]))
    A["sig"] = e.sig_index(A["day"])
    e.show("ev02", "A 3 insiders in 30d, hold 60", *e.book(A, 60))
    c = e.panel().close
    fall = (c / c.shift(126) - 1).to_numpy()
    j = c.columns.get_indexer(A["label"])
    e.show("ev02", "B as A after -20% in 126d", *e.book(A[fall[A["sig"], j] <= -.20], 60))
    t = o["officer_title"].fillna("").str.upper()
    top = o[t.str.contains(r"CHIEF EXEC|CEO|CHIEF FIN|CFO|PRESIDENT AND CEO")]
    g = top.groupby(["issuer_cik", "day"], as_index=False)["transaction_value"].sum()
    g = e.to_labels(g[g["transaction_value"] >= 2.5e5].rename(columns={"issuer_cik": "cik"}))
    g["sig"] = e.sig_index(g["day"])
    e.show("ev02", "C CEO/CFO >= 250k, hold 60", *e.book(g, 60))


def news():
    """One-day fall of at least 4 daily standard deviations (60 days before) and 5%, against the size group.
    A: no 8-K and no earnings release public in d-1..d+1: buy (close d+2), hold 10; B: the same with an 8-K;
    C: as A for a RISE without news, sold short in theory (reported as the long side: reversal shows as a minus)."""
    ab = abnormal()
    sd = ab.shift(1).rolling(60, min_periods=40).std()
    z = (ab / sd).to_numpy()
    a = ab.to_numpy()
    allcodes = ["1.01", "1.02", "1.03", "2.01", "2.02", "2.03", "2.04", "2.05", "2.06", "3.01", "3.02", "4.01", "4.02",
                "5.01", "5.02", "5.07", "7.01", "8.01"]
    it = items(allcodes)
    k = grid(it, 0, 0)
    # a filing dated Friday evening or weekend maps to Friday: window d-1..d+1 in sessions
    near = k.copy()
    near[1:] |= k[:-1]
    near[:-1] |= k[1:]
    dn, up = (z <= -4) & (a <= -.05), (z >= 4) & (a >= .05)
    cols = np.array(e.panel().close.columns)

    def ev(m):
        d, j = np.nonzero(m)
        return pd.DataFrame({"label": cols[j], "sig": d + 1})
    e.show("ev03", "A fall without 8-K, hold 10", *e.book(ev(dn & ~near), 10))
    e.show("ev03", "B fall with 8-K, hold 10", *e.book(ev(dn & near), 10))
    e.show("ev03", "C rise without 8-K, hold 10 (long)", *e.book(ev(up & ~near), 10))


def index():
    """Removed from an index but still trading. A: S&P 500 deletions (desk list), bought at the close one session
    after the effective day, held 252; B: Russell 1000 to 2000 at the June reconstitution, bought first close of
    July, held 252; C: S&P 400 or 600 deletions that did not move to another S&P index, held 252."""
    c = e.panel().close
    m = pd.read_csv(e.STORE / "meta/sp500_membership.csv")
    m = m[(m["end"] >= "2016-02-01") & (m["end"] <= "2021-12-31")]
    A = pd.DataFrame({"label": m["ticker"], "sig": e.sig_index(pd.to_datetime(m["end"]))})
    A = A[A["label"].isin(c.columns)]
    e.show("ev04", "A S&P 500 deletions, hold 252", *e.book(A, 252, min_names=20))
    rows = []
    b1, b2 = e.band("r1000"), e.band("r2000")
    for y in range(2016, 2022):
        # lists are quarterly and public late: the move is announced in June, so quarter-end lists are used by
        # their DATE (June 30 list against March 31), known from the exchange's own June notices
        pass
    mem = pd.read_parquet(e.STORE / "ext/us_smid_universe/clean/membership.parquet", columns=["index", "date", "label"])
    names = {k: g for k, g in mem.groupby("index")}
    print("   index names", list(names))
    big, small = [next(k for k in names if t in k) for t in ("1000", "2000")]
    for y in range(2016, 2022):
        f = lambda k, d: set(names[k].loc[pd.to_datetime(names[k]["date"]) == d, "label"])  # noqa: E731
        mv = f(big, f"{y}-03-31") & f(small, f"{y}-06-30")
        up = f(small, f"{y}-03-31") & f(big, f"{y}-06-30")
        print("  ", y, "down", len(mv), "up", len(up))
        s = e.sig_index(pd.Series([pd.Timestamp(f"{y}-06-30")]))[0]
        rows += [(k, s) for k in mv]
    e.show("ev04", "B Russell 1000 to 2000, hold 252", *e.book(pd.DataFrame(rows, columns=["label", "sig"]), 252))
    z = pd.read_parquet(e.STORE / "ext/index_changes_zenodo/clean/changes.parquet")
    z = z[(z["date"] >= "2016-02-01") & (z["date"] <= e.CUT) & z["file"].str.contains("S&P 500|MidCap 400|SmallCap 600")]
    z["date"] = pd.to_datetime(z["date"])
    adds = z.dropna(subset=["added"])[["added", "date"]]
    out = []
    for r in z[z["file"].str.contains("400|600")].dropna(subset=["removed"]).itertuples():
        g = adds[(adds["added"] == r.removed) & ((adds["date"] - r.date).abs().dt.days <= 10)]
        if g.empty:
            out.append((r.removed, r.date))
    C = pd.DataFrame(out, columns=["label", "date"])
    C["sig"] = e.sig_index(C["date"])
    b = e.base()
    e.show("ev04", "C S&P 400/600 deletions, out of the S&P 1500, hold 252", *e.book(C, 252))
    del b, b1, b2


def earn():
    x = pd.read_parquet(next((FUND / "ZipLime__earnings-calendar/data/earnings").glob("*.parquet")))
    x["day"] = pd.to_datetime(x["announced_date_et"])
    x = x[(x["day"] <= e.CUT)]
    x["stmt"] = e.ny(x["statement_accepted_at"]).dt.normalize()
    return x


def react(x):
    """First session with the news in its close (r0) and its abnormal return in units of the stock's own noise."""
    ab = abnormal()
    sd = ab.shift(1).rolling(60, min_periods=40).std().to_numpy()
    a = ab.to_numpy()
    c = e.panel().close
    x = x.copy()
    x["r0"] = c.index.searchsorted(pd.to_datetime(x["first_tradeable_session"]), side="left")
    x = x[(x["r0"] < len(c)) & (x["r0"] > 60)]
    j = c.columns.get_indexer(x["label"])
    x["ab"] = a[x["r0"], j]
    x["z"] = x["ab"] / sd[x["r0"], j]
    return x.replace([np.inf, -np.inf], np.nan)


def pead():
    """Drift where profit surprise, revenue surprise and price reaction agree (all three in the top fifth of the
    past 365 days' releases). Figures known only with the statement: signal = later of the reaction day and the
    statement's acceptance day. A: three agree, hold 60; B: profit and revenue surprise only; C: the mirror of A
    (all three in the bottom fifth), long side shown: a minus is the drift a holder avoids."""
    x = react(e.to_labels(earn().query("day >= '2015-01-01'")))
    x = x.dropna(subset=["sue", "revenue_sue", "z"])
    x["sig"] = np.maximum(x["r0"], e.sig_index(x["stmt"]))
    x = x[(x["sig"] - x["r0"]) <= 10].sort_values("sig")
    for k in ("sue", "revenue_sue", "z"):
        v, s = x[k].to_numpy(), x["sig"].to_numpy()
        q = np.full(len(x), np.nan)
        lo = np.searchsorted(s, s - 252)
        hi = np.searchsorted(s, s)
        for i in range(len(x)):
            if hi[i] - lo[i] > 500:
                q[i] = (v[lo[i]:hi[i]] < v[i]).mean()
        x["q_" + k] = q
    a, b, c = x["q_sue"], x["q_revenue_sue"], x["q_z"]
    e.show("ev05", "A SUE+revenue+reaction top fifth, hold 60", *e.book(x[(a > .8) & (b > .8) & (c > .8)], 60))
    e.show("ev05", "B SUE+revenue top fifth, hold 60", *e.book(x[(a > .8) & (b > .8)], 60))
    e.show("ev05", "C all three bottom fifth, hold 60 (long side)", *e.book(x[(a < .2) & (b < .2) & (c < .2)], 60))


def bigrev():
    """Reaction to earnings in the 100 stocks with the largest dollar volume. A: reaction <= -5% abnormal, buy close
    of r0+1, hold 20; B: reaction >= +5%, hold 20; C: A in all large stocks (Russell 1000)."""
    x = react(e.to_labels(earn().query("day >= '2015-12-01'")))
    x["sig"] = x["r0"]
    dv = e.base()["dv"].rank(axis=1, ascending=False).to_numpy()
    j = e.panel().close.columns.get_indexer(x["label"])
    x["rk"] = dv[x["sig"], j]
    big = e.base()["big"].to_numpy()[x["sig"], j]
    e.show("ev06", "A top-100, reaction <= -5%, hold 20", *e.book(x[(x["rk"] <= 100) & (x["ab"] <= -.05)], 20))
    e.show("ev06", "B top-100, reaction >= +5%, hold 20", *e.book(x[(x["rk"] <= 100) & (x["ab"] >= .05)], 20))
    e.show("ev06", "C Russell 1000, reaction <= -5%, hold 20", *e.book(x[big & (x["ab"] <= -.05)], 20))


def premium():
    """Announcement premium around the EXPECTED day (last year's release day + 364). Bought at the close 3 sessions
    before the expected day (known a year ahead), sold 2 sessions after. A: large stocks; B: small; C: large stocks
    whose past releases kept the date within 3 days (last year's against the year before)."""
    x = e.to_labels(earn().query("day >= '2014-01-01'").drop_duplicates(["cik", "day"]))
    x["exp"] = x["day"] + pd.Timedelta(days=364)
    x = x.sort_values(["label", "day"])
    prev = x[["label", "day"]].rename(columns={"day": "pday"})
    k = x.assign(key=x["day"] - pd.Timedelta(days=364)).sort_values("key")
    k["key"], prev["pday"] = k["key"].astype("datetime64[ns]"), prev["pday"].astype("datetime64[ns]")
    k = pd.merge_asof(k, prev.sort_values("pday"), left_on="key", right_on="pday", by="label",
                      direction="nearest", tolerance=pd.Timedelta(days=3))
    x = k[k["exp"].between("2016-03-01", e.CUT)].copy()
    c = e.panel().close
    pos = c.index.searchsorted(x["exp"], side="left")
    x["sig"] = pos - 5                        # filled at the close of pos-4+... sig+1 = pos-4: 3 full sessions before
    x["end"] = pos + 2
    j = c.columns.get_indexer(x["label"])
    g = (x["sig"] >= 0) & (x["end"] < len(c))
    big = np.zeros(len(x), bool)
    big[g] = e.base()["big"].to_numpy()[x["sig"][g], j[g]]
    e.show("ev07", "A large, exp day -4..+2", *e.book(x[big], 6))
    e.show("ev07", "B small, exp day -4..+2", *e.book(x[g & ~big], 6))
    e.show("ev07", "C large, regular date", *e.book(x[big & x["pday"].notna()], 6))


def season():
    """Earnings seasonality (Chang et al. 2017): the quarter to be reported ranked, over the past five years, against
    the company's other quarters (mean rank of its EPS among all EPS of those years). Stock is held in the calendar
    month in which it is expected to report (release a year ago). A: top fifth of the expected reporters of the
    month; B: bottom fifth; C: all expected reporters."""
    x = earn()
    x = x[x["eps_diluted"].notna() & (x["eps_quality"] == "ok") & (x["quarters"] == 1)]
    x = e.to_labels(x.sort_values("day").drop_duplicates(["cik", "period_end"]))
    x["known"] = np.maximum(x["day"], x["stmt"])
    rows = []
    for lab, g in x.groupby("label"):
        g = g.sort_values("period_end")
        eps, day, known = g["eps_diluted"].to_numpy(), g["day"].to_numpy(), g["known"].to_numpy()
        pe = pd.to_datetime(g["period_end"]).to_numpy()
        for i in range(len(g)):                       # release i is last year's: the next one is expected a year on
            t0 = (pd.Timestamp(day[i]) + pd.Timedelta(days=364)).to_period("M").start_time
            if not (pd.Timestamp("2016-03-01") <= t0 <= e.CUT):
                continue
            w = (known < np.datetime64(t0)) & (pe > np.datetime64(t0 - pd.Timedelta(days=6 * 365)))
            if w.sum() < 15:
                continue
            rk = pd.Series(eps[w]).rank(pct=True).to_numpy()
            same = np.abs(((pe[w] - pe[i]) / np.timedelta64(1, "D")) % 365.25)
            same = np.minimum(same, 365.25 - same) < 20
            if same.sum() >= 4:
                rows.append((lab, t0, rk[same].mean()))
    z = pd.DataFrame(rows, columns=["label", "month", "score"]).drop_duplicates(["label", "month"])
    z["q"] = z.groupby("month")["score"].rank(pct=True)
    idx = e.panel().close.index
    z["sig"] = idx.searchsorted(z["month"]) - 2          # bought at the last close before the month
    z["end"] = idx.searchsorted(z["month"] + pd.offsets.MonthBegin(1)) - 1
    print("   rows", len(z), "per month", round(len(z) / z["month"].nunique()))
    e.show("ev08", "A top fifth seasonal quarter, expected month", *e.book(z[z["q"] > .8], 21))
    e.show("ev08", "B bottom fifth", *e.book(z[z["q"] <= .2], 21))
    e.show("ev08", "C all expected reporters", *e.book(z, 21))


def actions():
    a = pd.read_parquet(e.STORE / "ext/alpaca_daily/corporate_actions.parquet")
    a["ex"] = pd.to_datetime(a["ex_date"], errors="coerce")
    return a[a["ex"] <= e.CUT]


def split():
    """After the ex-day of a forward split of at least 3:2. A: hold 60; B: hold 252; C: reverse splits, hold 60 (long
    side shown)."""
    a = actions()
    f = a[a["type"].eq("forward_splits") & (a["new_rate"] / a["old_rate"] >= 1.5)]
    f = pd.DataFrame({"label": f["symbol"], "sig": e.sig_index(f["ex"])})
    e.show("ev09", "A forward split, hold 60", *e.book(f, 60))
    e.show("ev09", "B forward split, hold 252", *e.book(f, 252))
    r = a[a["type"].eq("reverse_splits")]
    e.show("ev09", "C reverse split, hold 60 (long side)", *e.book(pd.DataFrame(
        {"label": r["symbol"], "sig": e.sig_index(r["ex"])}), 60))


def dividend():
    """From ex-days (public at the latest then). A: first regular dividend after at least 400 days on file without
    one, hold 252; B: raise of 10% or more against the last regular payment, hold 60; C: a payer of four in the past
    year whose next payment is 45 days late (omission) or cut by 20% or more, hold 60 (long side shown)."""
    a = actions()
    d = a[a["type"].eq("cash_dividends") & a["symbol"].isin(e.panel().close.columns)].copy()
    d["special"] = d["special"].astype(str).str.lower().eq("true")
    d = d[~d["special"]].groupby(["symbol", "ex"], as_index=False)["rate"].sum().sort_values(["symbol", "ex"])
    g = d.groupby("symbol")
    d["prev"], d["pex"] = g["rate"].shift(), g["ex"].shift()
    d["n"] = g.cumcount()
    gap = (d["ex"] - d["pex"]).dt.days
    first_px = e.panel().close.apply(lambda s: s.first_valid_index()).reindex(d["symbol"]).to_numpy()
    A = d[((d["n"] == 0) & (d["ex"] - first_px > pd.Timedelta(days=400))) | (gap > 400)]
    mk = lambda q, day: pd.DataFrame({"label": q["symbol"].to_numpy(), "sig": e.sig_index(day)})  # noqa: E731
    e.show("ev10", "A dividend initiation, hold 252", *e.book(mk(A, A["ex"]), 252))
    up = d[(d["rate"] / d["prev"]).between(1.10, 3) & gap.between(60, 120)]
    e.show("ev10", "B raise of 10%+, hold 60", *e.book(mk(up, up["ex"]), 60))
    cut = d[(d["rate"] / d["prev"]).between(.01, .80) & gap.between(60, 120)]
    q = g["ex"].agg(list)
    om = []
    for s, v in q.items():
        for i in range(3, len(v)):
            nxt = v[i + 1] if i + 1 < len(v) else pd.Timestamp("2100-01-01")
            late = v[i] + pd.Timedelta(days=136)
            if (v[i] - v[i - 3]).days < 300 and nxt > late and late < e.CUT:
                om.append((s, late))
    om = pd.DataFrame(om, columns=["symbol", "day"])
    C = pd.concat([mk(cut, cut["ex"]), mk(om, om["day"])])
    e.show("ev10", "C cut or omission, hold 60 (long side)", *e.book(C, 60))


if __name__ == "__main__":
    for k in sys.argv[1:]:
        globals()[k]()
