# ruff: noqa: E501
"""EA19, EA20, EA21: second round. Long samples first, funds second."""
import sys

import numpy as np
import pandas as pd
from lib import (
    DEV_END,
    bill,
    french_market,
    lx,
    prices,
    rebalance_days,
    report,
    run,
    simulate,
)

sel = set(sys.argv[1:]) or {"19", "20", "21"}
fr = french_market()
mk = fr["mkt_rf"] + fr["rf"]
NS = (50, 100, 150, 200)


def trend_share(ret):
    ix = (1 + ret.fillna(0)).cumprod()
    s = sum((ix > ix.rolling(n).mean()).astype(float) for n in NS) / len(NS)
    return s.where(ix.rolling(200).mean().notna())


def dial(ret, tv=.20):
    return trend_share(ret) * (tv / (ret.rolling(63).std() * 252**.5)).clip(upper=2.0)


def two_funds(e, one, two):
    return pd.DataFrame({one: np.where(e > 1, 2 - e, e), two: (e - 1).clip(lower=0)}, index=e.index).where(e.notna())


if "19" in sel:
    w = dial(mk).dropna()
    q = pd.DataFrame({"M": mk})
    x, e, _ = run("V1 market dial 1926", w.to_frame("M").where(rebalance_days(w.index, "W")), q.loc[w.index], fr["rf"], mk, "EA19", spread=.014)
    print("   mean exposure", round(float(e.M.mean()), 2))
    for a, z in [("1927", "1945"), ("1946", "1969"), ("1970", "1989"), ("1990", "2005"), ("2006", "2021")]:
        report(f"   {a} to {z}", x.loc[a:z], fr["rf"], mk)
    p = prices(["SPY", "SSO", "QQQ", "QLD"])
    r = p.pct_change(fill_method=None)
    rf = bill(p.index)
    for nm, a, b, tv in [("V2 SPY and SSO", "SPY", "SSO", .20), ("V2b QQQ and QLD", "QQQ", "QLD", .25)]:
        d = dial(r[a], tv).loc["2006-06-22":]
        run(nm, two_funds(d, a, b).where(rebalance_days(d.index, "W")), r.loc["2006-06-22":], rf.loc["2006-06-22":], r[a], "EA19")
    names = ["^GDAXI", "^FTSE", "^FCHI", "^N225", "^HSI", "^AXJO", "^GSPTSE", "^SSMI", "^AEX", "^BVSP", "^KS11", "^TWII"]
    ix = lx.load_index_daily(names, end=DEV_END)
    key = "symbol" if "symbol" in ix else "ticker"
    out = []
    for n in names:
        s = ix[ix[key] == n]["close"].dropna()
        ret = s.pct_change()
        rfi = fr["rf"].reindex(s.index).fillna(0)  # US bill as the money rate for every country: a simplification
        d = dial(ret).dropna()
        x, _, _ = simulate(d.to_frame("M").where(rebalance_days(d.index, "W")), pd.DataFrame({"M": ret}).loc[d.index], rfi, spread=.014)
        o = report(n, x, rfi, ret, quiet=True)
        out.append({k: o[k] for k in ("name", "start", "ret", "b_ret", "sr", "b_sr", "mdd", "b_mdd", "t")})
    t = pd.DataFrame(out)
    print(t.round(2).to_string())
    print("better Sharpe in", int((t.sr > t.b_sr).sum()), "of", len(t), "; smaller loss in", int((t.mdd > t.b_mdd).sum()), "; more return in", int((t.ret > t.b_ret).sum()))

if "20" in sel:
    ms = ["CRUDE_W", "GAS_US", "GASOILINE", "CORN", "SOYBEAN", "WHEAT", "SUGAR11", "COPPER", "GOLD", "SILVER", "PLAT", "PALLAD"]
    R, C = {}, {}
    for m in ms:
        try:
            d = lx.load_futures_contracts(m).loc[:DEV_END]
        except Exception as e:  # noqa: BLE001
            print("missing", m, repr(e)[:80])
            continue
        R[m] = lx.roll_safe_returns(d)
        yr = lambda c: c.astype(float) // 10000 + ((c.astype(float) % 10000) // 100) / 12  # noqa: E731
        dt = yr(d["carry_contract"]) - yr(d["price_contract"])
        C[m] = ((d["price"] - d["carry"]) / d["price"].abs() / dt).replace([np.inf, -np.inf], np.nan)
    R, C = pd.DataFrame(R).loc["1984":], pd.DataFrame(C).loc["1984":]
    print(R.apply(lambda s: s.first_valid_index()).dt.year.to_dict(), "carry above zero, share of days", (C > 0).where(C.notna()).mean().round(2).to_dict())
    rf = fr["rf"].reindex(R.index).fillna(0)
    c63 = C.rolling(63, min_periods=30).mean()
    tr = (1 + R.fillna(0)).cumprod()
    up = tr > tr.shift(252)
    v = R.rolling(63, min_periods=40).std()
    iv = (1 / v).div((1 / v).sum(axis=1), axis=0).where(v.notna(), 0)
    tot = R.add(rf, axis=0)  # fund return = futures return plus bills
    W = rebalance_days(R.index, "W")
    base, _, _ = simulate(iv.where(W).iloc[260:], tot, rf)
    for nm, on in [("plain always held", None), ("plain trend only", up), ("V1 carry positive", c63 > 0), ("V2 carry and trend", (c63 > 0) & up)]:
        t = iv if on is None else iv * on
        run(nm, t.where(W).iloc[260:], tot, rf, base, "EA20")
    p = prices(["SPY"])["SPY"].pct_change(fill_method=None)

if "21" in sel:
    F = lambda m: lx.load_futures_returns(m).loc[:DEV_END]  # noqa: E731
    com = pd.concat({m: F(m) for m in ["CORN", "WHEAT", "SOYMEAL", "COTTON2", "SUGAR11", "LIVECOW", "HEATOIL", "SILVER", "COPPER", "CRUDE_W"]}, axis=1, sort=True)
    fx = pd.concat({m: F(m) for m in ["CAD", "CHF", "GBP", "JPY"]}, axis=1, sort=True)
    q = pd.DataFrame({"S": mk}).loc["1978-06-05":]
    rf = fr["rf"].reindex(q.index)
    for k, z in [("BOND", F("US20")), ("GOLD", F("GOLD")), ("COMM", com.mean(axis=1)), ("USD", -fx.mean(axis=1))]:
        q[k] = z.reindex(q.index).fillna(0) + rf
    q["BIL"] = rf
    h = ["BOND", "GOLD", "COMM", "USD", "BIL"]

    def book(q, h, stock, lev, st):
        P = (1 + q[h].fillna(0)).cumprod().where(q[h].notna())
        m = P / P.shift(63) - 1
        t = (m.rank(axis=1, ascending=False, method="first") <= 2).astype(float).where(m.notna()) * .2
        t[stock] = .6 * trend_share(q[stock])
        return (t * lev).where(rebalance_days(q.index, "W") & t.notna().all(axis=1)).loc[st:]

    p = prices(["SPY", "TLT", "GLD", "DBC", "UUP"])
    r = p.pct_change(fill_method=None)
    rb = bill(p.index)
    r["BIL"] = rb
    hf = ["TLT", "GLD", "DBC", "UUP", "BIL"]
    for nm, lev in [("V1 trend share stocks, rotating hedge", 1.0), ("V2 the same at 1.5 times", 1.5)]:
        x, _, _ = run(nm + ", 1979", book(q, h, "S", lev, "1979-04-01"), q, rf, mk, "EA21", spread=.014)
        for a, z in [("1979", "1990"), ("1991", "2005"), ("2006", "2021")]:
            report(f"   {a} to {z}", x.loc[a:z], rf, mk)
        run(nm + ", funds 2008", book(r, hf, "SPY", lev, "2008-03-31"), r, rb, r.SPY, "EA21", spread=.014)
