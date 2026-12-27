# ruff: noqa: E501
"""Second part of the portfolio draft: the German version, orders, whole shares, detectable sizes, break-even of the
momentum half, and three checks fixed before their run (A on the days of C with coins; B only where all its sleeves
exist; A with equal money in half 2). Writes draft_extra.csv and draft_years.csv; no series."""

import draft_book as d
import lib
import numpy as np
import pandas as pd
from draft_series import OUT

P = d.C["portfolios"]
rows, trials = [], []


def say(what, r, rf=None):
    rf = d.RF.reindex(r.index) if rf is None else rf
    s, y = lib.summary(r, rf), (1 + r).groupby(r.index.year).prod() - 1
    rows.append({"what": what, "from": r.index[0].date(), "to": r.index[-1].date(), **s, "worst year": y.min(), "which": int(y.idxmin())})
    trials.append({"idea": "pf_draft_extra", "variant": what, "book": "portfolio", "period": f"{r.index[0].date()} {r.index[-1].date()}",
                   "figure": f"cagr {s['cagr']:.3f}, sharpe {s['sharpe']:.2f}, mdd {s['mdd']:.2f}"})


def trough(r):
    v = (1 + r).cumprod()
    dd = v / v.cummax() - 1
    low = dd.idxmin()
    return f"{v.loc[:low].idxmax().date()} to {low.date()}, {dd.min():.1%}"


def euro():
    """A with the funds a German can buy, from the first usable day of IS04; the same days with US funds beside."""
    w, a, z = d.weights(P["A"]), "2015-04-01", "2021-12-30"
    X = d.frame(w, a, z)
    E = X.copy()
    for n in ("ev20", "ev25", "in42"):
        E[n] = d.get(f"{n}_eu").reindex(E.index)
    assert E.notna().all().all()
    fx = d.get("usd_per_eur").reindex(E.index)
    for lab, F in (("A, US funds", X), ("A, European funds", E)):
        r = d.run(F, w)
        say(f"{lab}, USD", r)
        e = ((1 + r) * fx.shift(1) / fx - 1).dropna()
        say(f"{lab}, seen in euro", e, 0 * e)
    for b in ("SPY", "6040"):
        r = d.get(b).reindex(E.index)
        say(f"{b}, same days, USD", r)
        e = ((1 + r) * fx.shift(1) / fx - 1).dropna()
        say(f"{b}, same days, seen in euro", e, 0 * e)


def orders():
    """Sessions with an order and orders a year of A (upper figures; T-bill fund orders not counted)."""
    t = pd.read_csv(lib.HERE / "practice_trading.csv").set_index("record")["orders a month at most"]
    days = d.DAYS[d.DAYS >= "2009-01-02"]
    yrs = len(days) / 252
    ch = {n: d.get(n, "pos").reindex(days).ffill().diff().abs() > 1e-6 for n in ("ev20", "ev25", "in42", "mom")}
    me = d.sr.month_ends(days)
    n = {"momentum, month end": me.sum() / yrs * (t["ndx5"] + t["sp5"]), "filter, a quarter of ten stocks": ch["mom"].sum() / yrs * 10,
         **{k: ch[k].sum() / yrs for k in ("ev20", "ev25", "in42")}}
    any_ = me | ch["ev20"] | ch["ev25"] | ch["in42"] | ch["mom"]
    wk = any_.groupby(days.to_period("W")).any()
    print("orders a year", {k: round(float(v), 1) for k, v in n.items()}, "sum", round(float(sum(n.values()))), "a week", round(float(sum(n.values())) / 52, 1))
    print("sessions with an order a year", round(any_.sum() / yrs, 1), "weeks with an order", round(wk.mean(), 2),
          "sessions without the month end", round((any_ & ~me).sum() / yrs, 1))
    print("in42 signal: share of days invested", round((d.get("in42", "pos").reindex(days) > 0).mean(), 2), "average exposure", round(d.get("in42", "pos").reindex(days).mean(), 3),
          "| ev25 exposure since 2009", round(d.get("ev25", "pos").reindex(days).mean(), 2), "| filter average", round(d.get("mom", "pos").mean(), 3), "from 2009", round(d.get("mom", "pos").loc["2009":].mean(), 3))
    q = d.get("mom", "pos")
    c = q.diff().abs() > 1e-6
    print("filter changes by year", c.groupby(c.index.year).sum().to_dict())
    cash = 1 - sum(w * (d.get(k, "pos").reindex(days).fillna(1.0)) for k, w in d.weights(P["A"]).items())
    print("share of A in T-bills, mean", round(cash.mean(), 2))


def shares():
    """Money left idle by whole shares in the fund sleeves of A at the last prices of 2021 (European lines, euro)."""
    S = OUT.parents[1] / "executable_eu"
    px = {k: float(pd.read_parquet(S / f"{k}.DE.parquet")["close"].loc[:"2021-12-30"].iloc[-1]) for k in ("SXR8", "IS04")}
    print("prices end of 2021, euro (order of size only)", {k: round(v) for k, v in px.items()})
    w = d.weights(P["A"])
    for cap in (10e3, 20e3, 40e3, 100e3):
        o = {}
        for n, k, part in (("ev20", "IS04", 1), ("ev25", "SXR8", 1), ("in42", "SXR8", 1 / 3)):
            m = w[n] * cap * part
            o[n] = round(1 - np.floor(m / px[k]) * px[k] / m, 3)
        print(f"  {cap:,.0f}: idle share of each position", o)


def power():
    """What five years can show: one-sided 5%, chance 80%: 2.49 standard errors of the yearly mean difference."""
    X = d.frame(d.weights(P["A"]), d.C["start"], "2021-12-31")
    rf = d.RF.reindex(X.index)
    A, e = d.run(X, d.weights(P["A"])), d.get("mom", "pos")
    plain, spy, b64 = d.get("mom_plain"), d.get("SPY").reindex(X.index), d.get("6040").reindex(X.index)
    core = d.run(X[["mom"]], [0.5])
    tlt = lib.fund("TLT").reindex(X.index)
    p = d.get("ev20", "pos").reindex(X.index).fillna(0)
    pairs = {
        "filtered momentum less the plain book at its average share": X["mom"] - lib.blend(plain, rf, e.mean()),
        "plain momentum less SPY": plain - spy,
        "ev20 less TLT at the same share (2009 on)": (X["ev20"] - lib.blend(tlt, rf, p.loc["2009":].mean())).loc["2009":],
        "ev25 less SPY at 68%": X["ev25"] - lib.blend(spy, rf, 0.68),
        "in42 less T-bills": X["in42"] - rf,
        "A less core half with T-bills": A - core,
        "A less SPY": A - spy,
        "A less 60/40": A - b64,
        "A less SPY and bills at its beta": A - lib.blend(spy, rf, d.facts(A)["beta"]),
    }
    for k, x in pairs.items():
        te = x.std() * 252**0.5 * 100
        print(f"  {k}: development {x.mean() * 25200:+.1f}, tracking {te:.1f}, five years detect {2.49 * te / 5**0.5:.1f} points a year")
    # the loss claims over five years, at the central expectation
    for which in ("central",):
        Y, _ = d.moved(X, which)
        K = d.market_moved(X.index, which)
        g = d.get("mom", "pos").mean()
        pl = plain - (plain - rf).mean() + d.premium(which)[0] / 25200
        L = pd.DataFrame({"A": d.run(Y, d.weights(P["A"])), "SPY": K["SPY"], "6040": K["6040"], "mom": Y["mom"], "same share": lib.blend(pl, rf, g),
                          "SPY half": lib.blend(K["SPY"], rf, 0.44)})
        H = d.boot(L, length=60, n=3000)[:, 2, :]
        print("  five years, central case: A loses less than SPY", round((H[:, 0] > H[:, 1]).mean(), 2), "| at most two thirds of SPY's", round((H[:, 0] >= H[:, 1] * 2 / 3).mean(), 2),
              "| SPY held at 44% does so", round((H[:, 5] >= H[:, 1] * 2 / 3).mean(), 2), "| A loses less than 60/40", round((H[:, 0] > H[:, 2]).mean(), 2),
              "| filter loses less than the same average share", round((H[:, 3] > H[:, 4]).mean(), 2))


def breakeven():
    """How much more than the market the momentum half must earn for A to grow like SPY or like 60/40 (central case)."""
    w = d.weights(P["A"])
    X = d.frame(w, d.C["start"], "2021-12-31")
    Y, _ = d.moved(X, "central")
    K = d.market_moved(X.index, "central")
    rf = d.RF.reindex(X.index)
    for add in (0, 1, 2, 3, 4, 4.2, 5):
        Z = Y.copy()
        Z["mom"] += add / 25200
        r = d.run(Z, w)
        print(f"  momentum {add:+.1f} points over the market: A {(lib.cagr(r) - lib.cagr(rf)) * 100:.1f} above bills, loss {lib.max_dd(r):.0%}", end=";")
    print("\n  SPY", round((lib.cagr(K['SPY']) - lib.cagr(rf)) * 100, 1), "60/40", round((lib.cagr(K['6040']) - lib.cagr(rf)) * 100, 1))


def checks():
    w = d.weights(P["A"])
    X = d.frame(w, d.C["start"], "2021-12-31")
    A = d.run(X, w)
    say("A on the days of C with coins", d.run(X.loc["2016-04-04":], w))
    wb = d.weights(P["B"])
    b = d.run(d.frame(wb, d.C["starts"]["us39b"], "2018-12-31"), wb)
    say("B where all sleeves exist", b)
    for k in ("SPY", "6040"):
        say(f"{k} beside B where all sleeves exist", d.get(k).reindex(b.index))
    say("A, equal money in half 2", d.run(X, pd.Series({"mom": 0.5, "ev20": 1 / 6, "ev25": 1 / 6, "in42": 1 / 6})))
    say("A in 2013 to 2021", d.run(X.loc["2013":], w))
    say("SPY in 2013 to 2021", d.get("SPY").loc["2013":])
    say("6040 in 2013 to 2021", d.get("6040").loc["2013":])
    print("largest falls: A", trough(A), "| momentum half", trough(X["mom"]), "| SPY", trough(d.get("SPY").reindex(X.index)))
    y = pd.DataFrame({"A": A, "core half, T-bills": d.run(X[["mom"]], [0.5]), "SPY": d.get("SPY"), "QQQ": d.get("QQQ"), "6040": d.get("6040")}).reindex(X.index)
    B = d.run(d.frame(wb, d.C["start"], "2018-12-31"), wb)
    y["B"] = B.reindex(y.index)
    t = ((1 + y).groupby(y.index.year).prod(min_count=1) - 1)
    t.loc[2019:, "B"] = np.nan
    t.to_csv(lib.HERE / "draft_years.csv", float_format="%.4f")
    print(t.round(3).to_string())
    m = (1 + X["mom"]).groupby(X.index.year).prod() - 1
    print("filtered momentum by year", m.round(2).to_dict())


def same_days():
    """A and the German form of B on the same days (2008-03 to 2018), as measured and at the expectation; added after the
    first run because the two had been shown over different years. No choice is made from it."""
    a, z = d.C["start"], "2018-12-31"
    wa, wb = d.weights(P["A"]), d.weights(P["B_de"])
    XA, XB = d.frame(wa, a, z), d.frame(wb, a, z)
    A, B = d.run(XA, wa), d.run(XB, wb)
    say("A to 2018, the days of B", A)
    H = d.boot(pd.DataFrame({"A": A, "B": B}))
    print("B_de less A, 2008-18: return", np.round(np.percentile(H[:, 0, 1] - H[:, 0, 0], [2.5, 50, 97.5]) * 100, 1), "Sharpe", np.round(np.percentile(H[:, 1, 1] - H[:, 1, 0], [2.5, 50, 97.5]), 2))
    rf = d.RF.reindex(XA.index)
    for which in ("central", "low"):
        for n, X, w in (("A", XA, wa), ("B_de", XB, wb)):
            r = d.run(d.moved(X, which)[0], w)
            print("  same days", which, n, "growth above bills", round((lib.cagr(r) - lib.cagr(rf)) * 100, 1), "loss", f"{lib.max_dd(r):.0%}", "Sharpe", round(lib.sharpe(r, rf), 2))


def expected_without():
    """Growth above bills at the central expectation when one part of A is left in T-bills (no measured return is read)."""
    w = d.weights(P["A"])
    X = d.frame(w, d.C["start"], "2021-12-31")
    Y, rf = d.moved(X, "central")[0], d.RF.reindex(X.index)
    g = {f"without {n}": d.run(Y.drop(columns=n), w.drop(n)) for n in w.index}
    Z = Y.copy()
    Z["mom"] = d.market_moved(X.index, "central")["SPY"]
    g["SPY instead of momentum"] = d.run(Z, w)
    for k, r in g.items():
        print("  expected growth above bills", k, round((lib.cagr(r) - lib.cagr(rf)) * 100, 1), f"loss {lib.max_dd(r):.0%}")


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    euro()
    checks()
    orders()
    shares()
    power()
    breakeven()
    same_days()
    expected_without()
    t = pd.DataFrame(rows)
    t.to_csv(lib.HERE / "draft_extra.csv", index=False, float_format="%.4f")
    print(t.round(3).to_string(index=False))
    lib.log_trial(trials)
