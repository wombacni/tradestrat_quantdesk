# ruff: noqa  (exploratory search code)
"""Cross-sections: IN06 end-of-day reversal, IN07 night losers, IN12 lead and lag, IN13 signed volume, IN20 same half hour."""
import sys

from lib import *

F = Funds()
S = Intra("stocks")
PER, PS = "2016-02..2021-12", "2016-04..2021-12"
sel = S.days >= "2016-04-01"
bill1 = F.bill.shift(-1).fillna(0)
E9 = SECT + ["SMH", "XBI", "KRE"]


def stock_day(p0):
    """Return since the last regular minute of the session before (splits in, dividends not)."""
    return p0 / S.last().shift(1) - 1


def low(x, k):
    return (x.rank(axis=1) <= k).astype(float) / k


def rel(w, ret, bps, idea, var, per, bench):
    """Long leg, and the same against the equal-weight group (gross)."""
    o = book(w, ret, bps, F.spy.reindex(ret.index))
    g = (w * ret.fillna(0)).sum(axis=1) - bench
    g = g[w.sum(axis=1) > 0]
    o["gross_bp_vs_group"] = round(g.mean() * 1e4, 2)
    o["t_vs_group"] = round(g.mean() / g.std() * len(g)**.5, 2)
    o["by_year_vs_group"] = (g.groupby(g.index.year).mean() * 1e4).round(1).to_dict()
    log(idea, var, per, o)


def in06():
    r = stock_day(S.at("15:30"))[sel]
    w = low(r, 10)
    f = S.fill("15:30")[sel]
    outs = {"A to 15:55": S.fill("15:55")[sel], "B to next 10:00": S.fill("10:00").shift(-1)[sel], "C to next close": S.last().shift(-1)[sel]}
    for v, q in outs.items():
        ret = q / f - 1
        rel(w, ret, 5.0 if v[0] != "B" else 6.5, "IN06", v, PS, ret.mean(axis=1))
    hi = (r.rank(axis=1, ascending=False) <= 10) / 10.0
    ret = outs["A to 15:55"] / f - 1
    rel(hi, ret, 5.0, "IN06", "A mirror: ten strongest", PS, ret.mean(axis=1))


def in07():
    r = stock_day(S.at("10:00"))[sel]
    ret = (S.fill("15:55") / S.fill("10:00") - 1)[sel]
    rel(low(r, 10), ret, 6.25, "IN07", "A stocks, since the close", PS, ret.mean(axis=1))
    n = stock_day(S.x("open", 0))[sel]
    rel(low(n, 10), ret, 6.25, "IN07", "C stocks, night only", PS, ret.mean(axis=1))
    rf = F.since("10:00")[E9]
    rt = (F.fill("15:55") / F.fill("10:00") - 1)[E9]
    rel(low(rf, 3), rt, 2.5, "IN07", "B sector funds", PER, rt.mean(axis=1))


def in12():
    cc = F.cc[E9 + ["SPY", "HYG"]]
    be = {c: (cc[c].rolling(120).cov(cc["SPY"]) / cc["SPY"].rolling(120).var()).shift(1).reindex(F.days) for c in E9 + ["HYG"]}
    be = pd.DataFrame(be)
    # A: every half hour 10:30 .. 15:00; laggard over the last 30 minutes, held 30 minutes
    tot, grp = [], []
    for T in range(B["10:30"], B["15:00"] + 1, 6):
        m = F.at(T) / F.at(T - 6) - 1
        gap = m[E9].sub(be[E9].mul(m["SPY"], axis=0))
        ret = F.fill(T + 6)[E9] / F.fill(T)[E9] - 1
        w = low(gap, 1)
        tot.append((w * ret).sum(axis=1)); grp.append(ret.mean(axis=1))
    g = pd.concat(tot) - pd.concat(grp)
    a = pd.concat(tot)
    log("IN12", "A laggard next 30 min", PER, dict(trades=len(a), gross_bp=round(a.mean() * 1e4, 2), gross_bp_vs_group=round(g.mean() * 1e4, 2),
        t_vs_group=round(g.mean() / g.std() * len(g)**.5, 2), cost_round_trip_bp=4))
    s = F.since("11:00")
    gap = s[E9].sub(be[E9].mul(s["SPY"], axis=0))
    ret = (F.fill("15:55") / F.fill("11:00") - 1)[E9]
    rel(low(gap, 3), ret, 2.0, "IN12", "B laggards 11:00 to the close", PER, ret.mean(axis=1))
    s = F.since("15:40")
    gap = s["HYG"] - be["HYG"] * s["SPY"]
    z = gap / gap.rolling(60).std().shift(1)
    out = z < -1
    x = F.next_cc["SPY"] - bill1
    log("IN12", "C HYG behind SPY at 15:40, SPY the next day", PER, dict(days=int(out.sum()), next_bp=round(x[out].mean() * 1e4, 1),
        other_bp=round(x[~out].mean() * 1e4, 1), t_diff=round(tdiff(x[out], x[~out]), 2)))


def in13():
    up = F.upto("up", "15:40", "sum") / F.upto("volume", "15:40", "sum")
    r = F.since("15:40")
    c = EQ
    zu = (up - up.rolling(60).mean().shift(1)) / up.rolling(60).std().shift(1)
    zr = r / r.rolling(60).std().shift(1)
    q = (zu - zr)[c]                                                      # buying not yet visible in the price
    fw = F.next_cc[c].sub(bill1, axis=0)
    for v, w in (("A buyers ahead of price, 4 funds", (q.rank(axis=1, ascending=False) <= 4) / 4), ("B sellers ahead of price, 4 funds", low(q, 4))):
        rel(w, fw, 5.0, "IN13", v, PER, fw.mean(axis=1))
    x = (F.next_cc["SPY"] + F.next_cc["SPY"].shift(-1)) - 2 * bill1
    z = zu["SPY"]
    log("IN13", "C SPY, two days after", PER, dict(buyers=int((z > 1).sum()), sellers=int((z < -1).sum()), buy_bp=round(x[z > 1].mean() * 1e4, 1),
        sell_bp=round(x[z < -1].mean() * 1e4, 1), all_bp=round(x.mean() * 1e4, 1), t=round(tdiff(x[z > 1], x[z < -1]), 2)))


def in20():
    for v, O, cols, k, per in (("A funds", F, EQ, 4, PER), ("B stocks", S, list(S.t["close"].columns), 10, PS)):
        out = []
        for T in range(6, 72, 6):
            r = (O.at(T + 6) / O.at(T) - 1)[cols]
            sig = r.sub(r.mean(axis=1), axis=0).rolling(20, min_periods=15).mean().shift(1)
            ret = (O.fill(T + 6) / O.fill(T) - 1)[cols]
            g = ((sig.rank(axis=1, ascending=False) <= k) / k * ret).sum(axis=1) - ret.mean(axis=1)
            out.append(g[sig.notna().any(axis=1)])
        a = pd.concat(out)
        log("IN20", v, per, dict(gross_bp_vs_group=round(a.mean() * 1e4, 2), t=round(a.mean() / a.std() * len(a)**.5, 2), n=len(a), cost_round_trip_bp=4 if v[0] == "A" else 10))


if __name__ == "__main__":
    for f in sys.argv[1:] or ("in06", "in07", "in12", "in13", "in20"):
        globals()[f]()
