# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""Third batch; variants fixed here before any figure was seen.
usage: batch3.py bondcal|credit|night|shortflow|spadds|newsy|ndxcheck"""
import sys

import evlib as e
import numpy as np
import pandas as pd


def etf(tk, start=None):
    d = pd.read_parquet(e.STORE / "ext/etf_daily/clean/daily.parquet", filters=[("ticker", "==", tk)])
    return d.loc[start:"2021-12-31"].astype({"adj_close": float, "adj_open": float})


def tb(ix):
    x = pd.read_csv(e.STORE / "meta/rates.csv", parse_dates=["date"]).set_index("date").iloc[:, 0]
    return (x / 100 / 252).reindex(ix, method="ffill").fillna(0)


def timing(idea, name, r, pos, cost=5, period=None, log=True):
    """Fund held on the marked days (position known the evening before), T-bills otherwise."""
    t = tb(r.index)
    pos = pos.astype(float)
    tr = pos.diff().abs().fillna(pos.iloc[0])
    f = lambda c: pos * r + (1 - pos) * t - tr * c / 1e4  # noqa: E731
    n, n2 = f(cost), f(2 * cost)
    sh = lambda x: (x - t).mean() / (x - t).std() * 252 ** .5  # noqa: E731
    ann = lambda x: ((1 + x).prod() ** (252 / len(x)) - 1) * 100  # noqa: E731
    dd = lambda x: ((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min() * 100  # noqa: E731
    al, ta, be = e.ols_alpha((n - t).to_numpy(), (r - t).to_numpy()[:, None])
    h = len(n) // 2
    y = ((n - t).groupby(n.index.year).sum() * 100).round(1)
    txt = (f"exposure {pos.mean():.2f}; net {ann(n):.1f}% vol {n.std()*252**.5*100:.1f} Sharpe {sh(n):.2f} (halves "
           f"{sh(n.iloc[:h]):.2f}/{sh(n.iloc[h:]):.2f}) dd {dd(n):.0f}; 2x cost {ann(n2):.1f}% {sh(n2):.2f}; hold {ann(r):.1f}% "
           f"{sh(r):.2f} dd {dd(r):.0f}; alpha {al*100:.2f} t {ta:.2f}; turnover {tr.sum()/len(r)*252:.0f}/y; years up {(y > 0).mean():.0%}")
    print(f"\n {name}: {txt}\n   excess by year {y.to_dict()}")
    if log:
        e.log(idea, name, period or f"{r.index[0].year}-{r.index[-1].year}", txt)
    return n


def bondcal():
    """Bond calendar: long Treasuries only from the close of the 30-year auction day to the last close of the month
    (concession over, index buyers to come), T-bills otherwise. A: TLT; B: computed 30-year bond 1985 to July 2002
    (not read by the month-end test in this form); C: IEF with 10-year auctions."""
    from bondauction import T, c30, g

    def pos(ix, days):
        p = np.zeros(len(ix), bool)
        me = pd.Series(range(len(ix)), index=ix).groupby(pd.PeriodIndex(ix, freq="M")).max()
        for d in days:
            i = ix.searchsorted(d)
            if i < len(ix) and (ix[i] - d).days < 5 and i > 0:
                p[i + 1:me[pd.Period(ix[i], "M")] + 1] = True
        return pd.Series(p, index=ix)
    r = etf("TLT")["adj_close"].pct_change().dropna()
    timing("ev20", "A TLT from 30y auction to month end, 2009-2021 (monthly auctions)", r["2009":], pos(r.index, T("30-Year"))["2009":])
    q = g[c30].dropna()[:"2002-07-29"]
    timing("ev20", "B computed 30y bond, quarterly auctions", q, pos(q.index, T("30-Year")))
    f = etf("IEF")["adj_close"].pct_change().dropna()
    timing("ev20", "C IEF from 10y auction to month end", f, pos(f.index, T("10-Year")))


def credit():
    """Month-end buying by index funds in credit: last 5 sessions of the month, else T-bills. A: LQD (investment
    grade); B: EMB (emerging, dollars); C: HYG. Different funds from the frozen month-end test (IEF, TLT)."""
    for v, tk in zip("ABC", ("LQD", "EMB", "HYG")):
        r = etf(tk)["adj_close"].pct_change().dropna()
        r = r[r.index >= r.index[0] + pd.Timedelta(days=180)]
        ix = r.index
        p = pd.Series(ix, index=ix).groupby(pd.PeriodIndex(ix, freq="M")).rank(ascending=False) <= 5
        timing("ev21", f"{v} {tk} last 5 sessions", r, p)


def night():
    """Held from the close to the next open only (auction orders both times). A: GLD; B: SLV; C: EEM. 1 bp a side
    beside 2 bp; the day part shown for comparison."""
    for v, tk in zip("ABC", ("GLD", "SLV", "EEM")):
        d = etf(tk)
        n = (d["adj_open"] / d["adj_close"].shift() - 1).iloc[60:]
        s = (d["adj_close"] / d["adj_open"] - 1).iloc[60:]
        r = d["adj_close"].pct_change().iloc[60:]
        t = tb(n.index)
        a = lambda x: ((1 + x).prod() ** (252 / len(x)) - 1) * 100  # noqa: E731
        sh = lambda x: (x - t).mean() / x.std() * 252 ** .5  # noqa: E731
        net, net2 = n - 2e-4, n - 4e-4
        h = "2013-01-01"
        al, ta, be = e.ols_alpha((net - t).to_numpy(), (r - t).to_numpy()[:, None])
        txt = (f"night {a(n):.1f}% gross, day {a(s):.1f}%, hold {a(r):.1f}% Sharpe {sh(r):.2f}; net 1bp {a(net):.1f}% {sh(net):.2f}, "
               f"net 2bp {a(net2):.1f}% {sh(net2):.2f}; before/after 2013 net 1bp {a(net[:h]):.1f}/{a(net[h:]):.1f}; alpha {al*100:.1f} t {ta:.2f}")
        print(" ", v, tk, txt)
        e.log("ev22", f"{v} {tk} close to open", f"{n.index[0].year}-2021", txt)


def shortflow():
    """Price pressure of forced index selling, reversal over 20 sessions from the close after the effective day.
    A: S&P 500 deletions still trading (panel 2016-2021); B: stocks leaving the Russell 1000 or 2000 downwards on the
    June reconstitution (1000 to 2000); C: new in the Russell 2000 in June (long side shown: expected to give back)."""
    m = pd.read_csv(e.STORE / "meta/sp500_membership.csv")
    m = m[(m["end"] >= "2016-02-01") & (m["end"] <= "2021-12-31")]
    e.show("ev23", "A S&P 500 deletions, hold 20", *e.book(pd.DataFrame({"label": m["ticker"], "sig": e.sig_index(pd.to_datetime(m["end"]))}), 20, min_names=5))
    mem = pd.read_parquet(e.STORE / "ext/us_smid_universe/clean/membership.parquet", columns=["index", "date", "label"])
    ev = pd.read_parquet(e.STORE / "ext/calendars/clean/events.parquet")
    ru = pd.to_datetime(ev[ev["event"].eq("RUSSELL_RECONSTITUTION_CLOSE")]["date"])
    f = lambda k, d: set(mem.loc[(mem["index"] == k) & (pd.to_datetime(mem["date"]) == d), "label"])  # noqa: E731
    B, C = [], []
    for y in range(2016, 2022):
        s = e.sig_index(pd.Series([ru[ru.dt.year == y].iloc[0]]))[0]
        a, b = f"{y}-03-31", f"{y}-06-30"
        B += [(k, s) for k in f("Russell 1000", a) & f("Russell 2000", b)]
        C += [(k, s) for k in f("Russell 2000", b) - f("Russell 2000", a) - f("Russell 1000", a)]
    for nm, L in (("B Russell 1000 to 2000, hold 20", B), ("C new in the Russell 2000, hold 20 (long)", C)):
        tr, d = e.book(pd.DataFrame(L, columns=["label", "sig"]), 20)
        x = (tr["ret"] - tr["bm"]) * 1e4
        print("  ", nm, "by year", x.groupby(e.panel().close.index[tr["sig"]].year).mean().round(0).to_dict())
        e.show("ev23", nm, tr, d)


def spadds():
    """Quarterly S&P 500 additions (announced on the first Friday of the quarter's last month, effective on the third,
    daily store 2005-2021, survivors). A: bought at the first close after the announcement (Monday), sold at the
    effective close (third Friday), against SPY; B: held 20 sessions from the close after the effective day; C: A for
    2013-2021 only."""
    c = pd.read_parquet(e.STORE / "daily_wide/close.parquet").loc["2004-06-01":"2021-12-31"]
    spy = c["SPY"] if "SPY" in c else etf("SPY")["adj_close"].reindex(c.index)
    ev = pd.read_parquet(e.STORE / "ext/calendars/clean/events.parquet")
    an = pd.to_datetime(ev[ev["event"].eq("SP_REBALANCE_ANNOUNCEMENT")]["date"]).sort_values()
    cl = pd.to_datetime(ev[ev["event"].eq("SP_REBALANCE_CLOSE")]["date"]).sort_values()
    m = pd.read_csv(e.STORE / "meta/sp500_membership.csv", parse_dates=["start"])
    A, B, miss = [], [], 0
    for a, z in zip(an, cl):
        if z > pd.Timestamp("2021-11-15"):
            continue
        q = m[(m["start"] > z - pd.Timedelta(days=2)) & (m["start"] <= z + pd.Timedelta(days=4))]
        for t in q["ticker"]:
            if t not in c:
                miss += 1
                continue
            i, k = c.index.searchsorted(a, side="right"), c.index.searchsorted(z, side="right") - 1
            f = lambda x, y: c[t].iloc[y] / c[t].iloc[x] - spy.iloc[y] / spy.iloc[x]  # noqa: E731
            A.append((c.index[k], f(i, k)))
            B.append((c.index[k], f(k + 1, k + 21)))
    print("   no price:", miss)

    def out(nm, L, per="2005-2021"):
        s = pd.Series([v for _, v in L], index=pd.PeriodIndex([d for d, _ in L], freq="M")).dropna() * 1e4
        g = (s - s.mean()).groupby(level=0).sum()
        txt = f"n {len(s)} mean {s.mean():.0f} bp vs SPY t {s.mean()/(np.sqrt((g**2).sum())/len(s)):.2f} median {s.median():.0f}"
        print("  ", nm, txt)
        e.log("ev24", nm, per, txt)
    out("A announcement+1 to effective close", A)
    out("B 20 sessions after", B)
    out("C as A, 2013-2021", [x for x in A if x[0].year >= 2013], "2013-2021")


def newsy():
    """Guo, 'Earnings extrapolation and predictable stock market returns' (from memory): the sum of the market's returns in
    the last four 'newsy' months (January, April, July, October) predicts the market with a minus in newsy months and a
    plus in the others. US market 1926-2021 (French). A: position = market x sign-corrected z-score (expanding mean and
    deviation), alpha; B: long only, market unless the corrected signal is in the lowest third of its own past, then
    T-bills; C: regression coefficient by era (1930-69, 1970-99, 2000-21)."""
    import glob
    p = [f for f in glob.glob(str(e.STORE / "ext/french/clean/f-f_research_data_factors__factors_monthly.parquet"))][0]
    d = pd.read_parquet(p)
    d = d.pivot_table(index=d.index, columns="series", values="value")
    d.index = pd.PeriodIndex(d.index, freq="M")
    d = d[d.index <= pd.Period("2021-12")]
    k = next(c for c in d.columns if "mkt" in c.lower())
    rf = d[next(c for c in d.columns if c.lower() == "rf")]
    x, rf = (d[k] / 100, rf / 100) if d[k].abs().max() > 1.5 else (d[k], rf)
    m = x + rf
    nw = x.index.month.isin([1, 4, 7, 10])
    s4 = m[nw].rolling(4).sum()
    sig = s4.reindex(x.index).shift(1).ffill()               # known at the end of the month before
    z = (sig - sig.expanding(60).mean()) / sig.expanding(60).std()
    zz = z.where(~nw, -z).dropna()
    r = x.reindex(zz.index)
    sh = lambda v: v.mean() / v.std() * 12 ** .5  # noqa: E731
    a = zz * r
    for nm, lo, hi in (("all", "1930", "2021"), ("1930-1969", "1930", "1969"), ("1970-1999", "1970", "1999"), ("2000-2021", "2000", "2021")):
        q, y, f = a[lo:hi], r[lo:hi], zz[lo:hi]
        X = np.column_stack([np.ones(len(f)), f])
        c, *_ = np.linalg.lstsq(X, y.to_numpy(), rcond=None)
        u = y.to_numpy() - X @ c
        XI = np.linalg.inv(X.T @ X)
        se = np.sqrt(np.diag(XI @ ((X * u[:, None]).T @ (X * u[:, None])) @ XI))
        third = zz.expanding(60).apply(lambda v: (v[:-1] < v[-1]).mean(), raw=True)[lo:hi] > 1 / 3
        lo_ = y.where(third, 0.0)
        sw = third.astype(float).diff().abs().fillna(0) * 5e-4
        n = lo_ - sw
        wn = nw[x.index.get_indexer(f.index)]
        txt = (f"slope {c[1]*100:.2f}%/sd t {c[1]/se[1]:.2f}; timing Sharpe {sh(q):.2f}; long-only {n.mean()*12*100:.1f}% excess Sharpe "
               f"{sh(n):.2f} exposure {third.mean():.2f} vs market {y.mean()*12*100:.1f}% {sh(y):.2f}; corr newsy {np.corrcoef(-f[wn], y[wn])[0,1]:.2f} "
               f"others {np.corrcoef(f[~wn], y[~wn])[0,1]:.2f}")
        print("  ", nm, txt)
        e.log("ev25", "A/B/C newsy months " + nm, f"{lo}-{hi}", txt)


def ndxcheck():
    """Survivorship check of ev15 B on the panel with dead names, 2016-2021 (not a new rule)."""
    m = pd.read_csv(e.STORE / "meta/ndx100_membership.csv")
    m = m[(m["end"] >= "2016-02-01") & (m["end"] <= "2021-12-31")]
    e.show("ev15", "check: Nasdaq-100 deletions 126 sessions, dead names in", *e.book(
        pd.DataFrame({"label": m["ticker"], "sig": e.sig_index(pd.to_datetime(m["end"]))}), 126, min_names=5))


if __name__ == "__main__":
    for k in sys.argv[1:]:
        print("####", k)
        globals()[k]()
