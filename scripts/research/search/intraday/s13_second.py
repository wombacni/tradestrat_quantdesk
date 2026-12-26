# ruff: noqa  (exploratory search code)
"""Second round, fixed after reading the first: IN30 losers of the day in fear (stocks, funds), IN31 before and after
market holidays, IN32 how long to hold the fear entry, IN33 where in the session the fear gain is made, IN34 noon
continuation after a two-sided morning (the mirror of IN16 C: seen sign, so only a consistency check)."""
import sys

from lib import *
from s09_replicate import vix
import s06_after_down as d


def in30():
    from quantdesk import us_panel
    p = us_panel.load("r1000", "2016-04-01", "2021-12-31", lookback=60, extra=["SPY"], fields=("open",), verify=False)
    assert p.close.index.max() <= CUT
    s = (p.close / p.more["open"] - 1)
    dv = p.dollar_volume.rolling(60, min_periods=40).median()
    big = dv.rank(axis=1, ascending=False) <= 300
    ok = p.member & ~p.suspect & (p.price > 5) & big
    ok["SPY"] = False
    sd = s.rolling(60, min_periods=40).std()
    x = (s / sd).where(ok)
    V = vix.reindex(vix.index.union(s.index)).ffill().reindex(s.index)
    fear = (V > 20) & (s["SPY"] < -.5 * sd["SPY"])
    nx = s.shift(-1)
    grp = nx.where(ok).mean(axis=1)
    lo = nx.where(x.rank(axis=1) <= 30).mean(axis=1)
    hb = nx.where((s.rolling(60).corr(s["SPY"]) * sd.div(sd["SPY"], axis=0)).where(ok).rank(axis=1, ascending=False) <= 30).mean(axis=1)
    k = fear[(fear) & (fear.index >= "2016-04-01")].index[:-1]
    for v, y in (("A 30 weakest of the 300 most traded", lo), ("B 30 highest betas", hb), ("ref all 300", grp), ("ref SPY", nx["SPY"])):
        z = y[k]
        e = (y - grp)[k]
        log("IN30", v + ", next session after a down session in fear", "2016-04..2021-12", dict(days=len(k), bp=round(z.mean() * 1e4, 1), t=round(z.mean() / z.std() * len(k)**.5, 2),
            against_all_300=round(e.mean() * 1e4, 1), t_against=round(e.mean() / e.std() * len(k)**.5, 2) if e.std() > 0 else 0), "cost: 12 to 28 bp a round trip at the open")
    ss, sdf = d.ss, d.sd
    V2 = vix.reindex(vix.index.union(ss.index)).ffill().reindex(ss.index)
    z = ss / sdf
    f2 = (V2 > 20)
    for a, b in (("2001", "2009"), ("2010", "2021")):
        g = ss.shift(-1)
        e = (g.where(z.rank(axis=1) <= 3).mean(axis=1) - g.mean(axis=1))[f2][a:b].dropna()
        log("IN30", "C three weakest funds against the 18, VIX over 20", f"{a}..{b}", dict(days=len(e), bp=round(e.mean() * 1e4, 1), t=round(e.mean() / e.std() * len(e)**.5, 2)))


def in31():
    E = etf(("adj_close", "adj_open"), tick=["SPY", "QQQ", "IWM"])
    ses = E["adj_close"]["SPY"].dropna().index
    gap = pd.Series(ses, ses).diff().dt.days
    wd = ses.dayofweek
    # a closed weekday between two sessions: more business days than one between them
    bd = pd.Series(np.busday_count(ses[:-1].values.astype("datetime64[D]"), ses[1:].values.astype("datetime64[D]")), ses[1:])
    after = bd.index[bd.values > 1]
    before = pd.DatetimeIndex([ses[ses.get_loc(x) - 1] for x in after])
    for f in ("SPY", "QQQ", "IWM"):
        r = E["adj_close"][f].pct_change(fill_method=None)
        for a, b in (("1994", "2004"), ("2005", "2021")):
            out = {}
            for nm, D in (("day before", before), ("day after", after)):
                x, y = r[a:b][r[a:b].index.isin(D)], r[a:b][~r[a:b].index.isin(D)]
                if x.count() > 20:
                    out[nm] = (int(x.count()), round(x.mean() * 1e4, 1), round(y.mean() * 1e4, 1), round(tdiff(x, y), 2))
            log("IN31", f"{f}: days, bp, other days, t", f"{a}..{b}", out)


def in32():
    from s12_more import sig, E
    for f in ("SPY", "QQQ"):
        ss, nt, dn, up = sig(f)
        c, o = E["adj_close"][f].dropna(), E["adj_open"][f].dropna()
        for a, b in (("2001", "2009"), ("2010", "2021")):
            out = {}
            for h in (1, 2, 3, 5, 10):
                x = (c.shift(-(h - 1)) / o - 1)[a:b]
                k = dn[a:b]
                out[f"{h} sessions"] = (round(x[k].mean() * 1e4, 1), round(x[~k].mean() * 1e4, 1), round(tdiff(x[k], x[~k]) / h**.5, 2))
            log("IN32", f"{f}: from the open, bp after signal / other days / t (overlap allowed for)", f"{a}..{b}", out)


def in33():
    from s12_more import sig
    F = Funds()
    T = ["09:35", "10:00", "10:30", "11:00", "12:00", "13:00", "14:00", "15:00", "15:30", "15:55"]
    for f in ("SPY", "QQQ"):
        dn = sig(f)[2].reindex(F.days).fillna(False).astype(bool)
        out = {}
        for x, y in zip(T[:-1], T[1:]):
            r = (F.fill(y)[f] / F.fill(x)[f] - 1)
            out[f"{x}-{y}"] = (round(r[dn].mean() * 1e4, 1), round(r[dn].mean() / r[dn].std() * dn.sum()**.5, 1), round(r[~dn].mean() * 1e4, 1))
        log("IN33", f"{f}: bp on fear sessions / t / other days", "2016-02..2021-12", out)


def in34():
    import s02_session as s2
    F = s2.F
    for T in ("11:30", "12:00", "12:30"):
        i = B[T]
        dd = F.at(T) / F.vwap(T) - 1
        z = (dd / dd.rolling(60, min_periods=20).std().shift(1))[EQ]
        s = np.sign(z).where(z.abs() > 1, 0)
        path = F.t["close"].groupby(level="date").apply(lambda x: x.iloc[:i].diff().abs().sum()).reindex(F.days)[EQ]
        eff = (F.at(T)[EQ] - F.x("open", 0)[EQ]).abs() / path
        two = eff.lt(eff.rolling(60, min_periods=20).median())
        for nm, c in (("big four", BIG4), ("others", [x for x in EQ if x not in BIG4])):
            s2.go("IN34", f"{T} follow after a two-sided morning, {nm}", s2.eqw(s[c].where(two[c], 0), 4), T, "15:55")


if __name__ == "__main__":
    for f in sys.argv[1:] or ("in30", "in31", "in32", "in33", "in34"):
        globals()[f]()
