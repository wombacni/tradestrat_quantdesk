# ruff: noqa: E501
"""Checks of EA21 against simple books, a joint alpha for EA11, and the third round EA22 to EA25."""
import sys

import numpy as np
import pandas as pd
from lib import (
    DEV_END,
    alpha_t,
    bill,
    boot_diff,
    french_market,
    lx,
    prices,
    rebalance_days,
    report,
    run,
    sharpe,
    simulate,
    trial,
)

sel = set(sys.argv[1:]) if sys.argv[0].endswith("s06_checks.py") else set()
fr = french_market()
mk = fr["mkt_rf"] + fr["rf"]
NS = (50, 100, 150, 200)


def trend_share(ret):
    ix = (1 + ret.fillna(0)).cumprod()
    return (sum((ix > ix.rolling(n).mean()).astype(float) for n in NS) / len(NS)).where(ix.rolling(200).mean().notna())


def long_proxies():
    F = lambda m: lx.load_futures_returns(m).loc[:DEV_END]  # noqa: E731
    com = pd.concat({m: F(m) for m in ["CORN", "WHEAT", "SOYMEAL", "COTTON2", "SUGAR11", "LIVECOW", "HEATOIL", "SILVER", "COPPER", "CRUDE_W"]}, axis=1, sort=True)
    fx = pd.concat({m: F(m) for m in ["CAD", "CHF", "GBP", "JPY"]}, axis=1, sort=True)
    q = pd.DataFrame({"S": mk}).loc["1978-06-05":]
    rf = fr["rf"].reindex(q.index)
    for k, z in [("BOND", F("US20")), ("GOLD", F("GOLD")), ("COMM", com.mean(axis=1)), ("USD", -fx.mean(axis=1))]:
        q[k] = z.reindex(q.index).fillna(0) + rf
    q["BIL"] = rf
    return q, rf


def funds():
    p = prices(["SPY", "TLT", "GLD", "DBC", "UUP"])
    r = p.pct_change(fill_method=None)
    rb = bill(p.index)
    r = r.rename(columns={"SPY": "S", "TLT": "BOND", "GLD": "GOLD", "DBC": "COMM", "UUP": "USD"})
    r["BIL"] = rb
    return r, rb


H = ["BOND", "GOLD", "COMM", "USD", "BIL"]


def hedge(q, n=63):
    P = (1 + q[H].fillna(0)).cumprod().where(q[H].notna())
    m = P / P.shift(n) - 1
    return (m.rank(axis=1, ascending=False, method="first") <= 2).astype(float).where(m.notna()) * .2


if "21" in sel:
    for lab, (q, rf), st in [("long 1979", long_proxies(), "1979-04-01"), ("funds 2008", funds(), "2008-03-31")]:
        W = rebalance_days(q.index, "W")
        hd, ts = hedge(q), trend_share(q.S)
        fixed_h = pd.DataFrame(.08, index=q.index, columns=H)
        v = q[["S", "BOND", "GOLD", "COMM"]].rolling(63).std()
        iv = (1 / v).div((1 / v).sum(axis=1), axis=0)
        B = {"EA21": hd.assign(S=.6 * ts), "no timing at all": fixed_h.assign(S=.6), "hedge rotates only": hd.assign(S=.6),
             "stock trend only": fixed_h.assign(S=.6 * ts), "60/40 bonds": pd.DataFrame({"S": .6, "BOND": .4}, index=q.index),
             "60/40 trend stocks, bonds": pd.DataFrame({"S": .6 * ts, "BOND": .4}), "inverse volatility x1.2": iv * .8 * 1.0}
        X = {}
        for k, t in B.items():
            lev = 1.5 if "inverse" not in k else 1.9
            X[k], _, _ = simulate((t * lev).where(W & t.notna().all(axis=1)).loc[st:], q, rf, spread=.014)
        i0 = max(x.index[0] for x in X.values())
        print("==", lab)
        for k, x in X.items():
            x = x.loc[i0:]
            o = report(k, x, rf, mk if lab.startswith("long") else q.S, quiet=True)
            lo, hi = boot_diff(X["EA21"].loc[i0:], x, rf) if k != "EA21" else (0, 0)
            a, tt, _ = alpha_t(X["EA21"].loc[i0:], x, rf) if k != "EA21" else (0, 0, 0)
            dec = " ".join(f"{sharpe(x.loc[a:z], rf):.2f}" for a, z in [("1979", "1990"), ("1991", "2005"), ("2006", "2021")] if len(x.loc[a:z]) > 50)
            print(f"{k:28s} ret {o['ret']:.1%} vol {o['vol']:.1%} SR {o['sr']:.2f} dd {o['mdd']:.0%} eras {dec} | EA21 minus it: SR {sharpe(X['EA21'].loc[i0:], rf) - o['sr']:+.2f} [{lo:.2f},{hi:.2f}] alpha {a:.1%} t {tt:.1f}")
            if k != "EA21":
                trial("EA21", f"check {lab}: {k}", o, "simple comparison")

if "11" in sel:
    c6 = ["HYG", "JNK", "EMB", "PFF", "CWB", "BKLN"]
    p = prices(c6 + ["SPY", "IEF"])
    r = p.pct_change(fill_method=None)
    rf = bill(p.index)
    st = "2008-04-30"
    for c in c6:
        s = (p[c] > p[c].rolling(50).mean()).astype(float)
        t = pd.DataFrame({c: s, "IEF": 1 - s}).where((s != s.shift(1)) & p[c].rolling(50).mean().notna()).loc[st:]
        x, _, _ = simulate(t, r, rf)
        ref = .5 * r[c] + .5 * r.IEF
        a, tt, _ = alpha_t(x, pd.concat([r[c], r.SPY, r.IEF], axis=1), rf)
        o = report(f"{c} 50-day or IEF", x, rf, r[c], quiet=True)
        print(f"{c:5s} {o['start']} ret {o['ret']:.1%} SR {o['sr']:.2f} dd {o['mdd']:.0%} | held {o['b_ret']:.1%} SR {o['b_sr']:.2f} dd {o['b_mdd']:.0%} | half and half SR {sharpe(ref.loc[x.index], rf):.2f} | joint alpha {a:.1%} t {tt:.1f} | from 2010 SR {sharpe(x['2010':], rf):.2f} held {sharpe(r[c].loc[x.index]['2010':], rf):.2f} h&h {sharpe(ref.loc[x.index]['2010':], rf):.2f}")
        trial("EA11", f"check {c} alone", o, "per fund, 50-day")

if "22" in sel:
    def keys(ret):
        ix = (1 + ret.fillna(0)).cumprod()
        v = ret.rolling(21).std()
        bad = (ix < ix.rolling(200).mean()).astype(float) + (v > v.rolling(252).median()).astype(float)
        return (2 - bad).where(v.rolling(252).median().notna())

    w = keys(mk).dropna()
    x, e, _ = run("V1 two keys 1926", w.to_frame("M").where(rebalance_days(w.index, "W")), pd.DataFrame({"M": mk}).loc[w.index], fr["rf"], mk, "EA22", spread=.014)
    m = float(e.M.mean())
    con, _, _ = simulate(pd.DataFrame({"M": m}, index=w.index).where(rebalance_days(w.index, "W")), pd.DataFrame({"M": mk}).loc[w.index], fr["rf"], spread=.014)
    report(f"   against constant {m:.2f}", x, fr["rf"], con)
    for a, z in [("1927", "1945"), ("1946", "1969"), ("1970", "1989"), ("1990", "2005"), ("2006", "2021")]:
        report(f"   {a} to {z}", x.loc[a:z], fr["rf"], mk)
    p = prices(["SPY", "SSO"])
    r = p.pct_change(fill_method=None)
    d = keys(r.SPY).loc["2006-06-22":]
    t = pd.DataFrame({"SPY": np.where(d > 1, 2 - d, d), "SSO": (d - 1).clip(lower=0)}, index=d.index)
    run("V2 SPY and SSO", t.where(rebalance_days(d.index, "W")), r.loc["2006-06-22":], bill(p.index).loc["2006-06-22":], r.SPY, "EA22")
    names = ["^GDAXI", "^FTSE", "^FCHI", "^N225", "^HSI", "^AXJO", "^GSPTSE", "^SSMI", "^AEX", "^BVSP", "^KS11", "^TWII"]
    ix = lx.load_index_daily(names, end=DEV_END)
    key = "symbol" if "symbol" in ix else "ticker"
    out = []
    for n in names:
        ret = ix[ix[key] == n]["close"].dropna().pct_change()
        rfi = fr["rf"].reindex(ret.index).fillna(0)
        d = keys(ret).dropna()
        x, _, _ = simulate(d.to_frame("M").where(rebalance_days(d.index, "W")), pd.DataFrame({"M": ret}).loc[d.index], rfi, spread=.014)
        out.append({k: v for k, v in report(n, x, rfi, ret, quiet=True).items() if k in ("name", "ret", "b_ret", "sr", "b_sr", "mdd", "b_mdd", "t")})
    t = pd.DataFrame(out)
    print(t.round(2).to_string())

if "23" in sel:
    u = ["SPY", "QQQ", "IWM", "EFA", "EEM", "VNQ", "TLT", "IEF", "LQD", "HYG", "GLD", "DBC", "UUP", "TIP"]
    p = prices(u)
    r = p.pct_change(fill_method=None)
    rf = bill(p.index)
    up = p > p.rolling(200).mean()
    dip = up & (p / p.shift(5) < 1)
    hold10 = (dip.astype(float).rolling(10).max() > 0) & up
    ew = r[u].mean(axis=1)
    st = "2008-04-30"
    base, _, _ = simulate((up.astype(float) / 14).loc[st:], r, rf)
    for nm, s in [("plain trend only", up), ("V1 dip in an uptrend", dip), ("V2 dip, ten sessions", hold10)]:
        run(nm, (s.astype(float) / 14).loc[st:], r, rf, ew if nm.startswith("plain") else base, "EA23")

if "24" in sel:
    p = prices(["SPY", "HYG", "IEF"])
    r = p.pct_change(fill_method=None)
    rf = bill(p.index)
    q = p.HYG / p.IEF
    s = (q > q.rolling(50).mean()).astype(float).loc["2007-07-01":]
    ch = s != s.shift(1)
    run("V1 SPY on credit, else bills", pd.DataFrame({"SPY": s}).where(ch), r, rf, r.SPY, "EA24")
    run("V2 SPY on credit, else IEF", pd.DataFrame({"SPY": s, "IEF": 1 - s}).where(ch), r, rf, r.SPY, "EA24")
    s = (p.SPY > p.SPY.rolling(50).mean()).astype(float).loc["2007-07-01":]
    run("plain: SPY on its own 50 days", pd.DataFrame({"SPY": s}).where(s != s.shift(1)), r, rf, r.SPY, "EA24")

if "25" in sel:
    u = "EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWU EWW SPY".split()
    p = prices(u, start="1996-01-01")
    r = p.pct_change(fill_method=None)
    rf = bill(p.index)
    m = p[u] / p[u].shift(126) - 1
    w = ((m.rank(axis=1, ascending=False) <= 4) & (p[u] > p[u].rolling(200).mean())).astype(float) / 4
    for nm, f in [("V1 best 4 of 18 countries, monthly", "M"), ("V2 weekly", "W")]:
        x, _, _ = run(nm, w.where(rebalance_days(p.index, f)).loc["1997-02-01":], r, rf, r.SPY, "EA25")
        report("   against the equal mix", x, rf, r[u].mean(axis=1))
