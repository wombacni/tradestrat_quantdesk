# ruff: noqa  (exploratory search code)
"""IN27 when a VIX fund loses (night or session), IN28 the fear sessions as an addition to a held index fund,
IN29 forms of IN24 the owner could run (next-morning fill on minute bars, the triple fund for the session), power."""
import sys

from lib import *
from s09_replicate import vix

TK = ["SPY", "QQQ", "TQQQ", "UPRO", "BIL"]
E = etf(("adj_close", "adj_open"), tick=TK)
P2 = (("2001", "2009"), ("2010", "2021"))


def sig(f, k=.5):
    c, o = E["adj_close"][f].dropna(), E["adj_open"][f].dropna()
    ss, nt = c / o - 1, o / c.shift(1) - 1
    sd = ss.rolling(60, min_periods=40).std()
    V = vix.reindex(vix.index.union(ss.index)).ffill().reindex(ss.index)
    dn = ((ss < -k * sd) & (V > 20)).shift(1, fill_value=False)
    up = ((ss > 0) & (V > 20)).shift(1, fill_value=False)
    return ss, nt, dn, up


def in27():
    F = Funds()
    u = F.t["close"].xs(77, level="b")["UVXY"]
    ses = F.fill("15:55")["UVXY"] / F.fill("09:35")["UVXY"] - 1
    ngt = F.fill("09:35")["UVXY"].shift(-1) / F.fill("15:55")["UVXY"] - 1
    ngt = ngt[ngt.abs() < 1]                                              # reverse splits are already in the prices
    v = vix.reindex(F.days).shift(1)
    fear = v > 20
    for nm, x in (("A session", ses), ("B night", ngt)):
        log("IN27", f"{nm}, short view of UVXY", "2016-02..2021-12", {k: (round(-y.mean() * 1e4, 1), round(-y.mean() / y.std() * y.count()**.5, 2), int(y.count()))
            for k, y in {"all": x, "VIX over 20": x[fear.reindex(x.index)], "VIX under 20": x[~fear.reindex(x.index)]}.items()}, "bp a day, t, days; borrow and cost not charged")


def in28():
    for f in ("SPY", "QQQ"):
        ss, nt, dn, up = sig(f)
        bill = E["adj_close"]["BIL"].pct_change(fill_method=None).reindex(ss.index).fillna(0)
        full = (1 + nt) * (1 + ss) - 1 - bill
        A = full + dn * (ss - 4e-4)                                       # twice the fund in the fear sessions
        B_ = A - up * (ss + 4e-4)                                         # and none after an up session in fear (IN26 A)
        for a, b in P2:
            for v, r in (("A held plus one more in fear sessions", A), ("B the same, and out after an up session", B_)):
                q = stats(r[a:b], full[a:b])
                lev = 1 + (dn[a:b].mean() - (up[a:b].mean() if v[0] == "B" else 0)) * ss.std() / full.std()
                q["held_sharpe"] = stats(full[a:b])["sharpe"]; q["held_ann"] = stats(full[a:b])["ann"]; q["held_dd"] = stats(full[a:b])["dd"]
                q["constant_same_vol_ann"] = round(q["held_ann"] * r[a:b].std() / full[a:b].std(), 1)
                log("IN28", f"{v}, {f}", f"{a}..{b}", q)


def in29():
    F = Funds()
    for f, lev in (("SPY", "UPRO"), ("QQQ", "TQQQ")):
        ss, nt, dn, up = sig(f)
        d = dn.reindex(F.days).fillna(False).astype(bool)
        rows = {"official open": ss.reindex(F.days), "first trade": F.C[f] / F.x("open", 0)[f] - 1, "09:36": F.C[f] / F.fill("09:35")[f] - 1, "09:46": F.C[f] / F.fill("09:45")[f] - 1,
                "10:01": F.C[f] / F.fill("10:00")[f] - 1, "09:36 to 15:56": F.fill("15:55")[f] / F.fill("09:35")[f] - 1}
        log("IN24", f"fills {f}: bp, t", "2016-02..2021-12", {k: (round(x[d].mean() * 1e4, 1), round(x[d].mean() / x[d].std() * d.sum()**.5, 2)) for k, x in rows.items()}, f"{d.sum()} sessions")
        c, o = E["adj_close"][lev].dropna(), E["adj_open"][lev].dropna()
        x = (c / o - 1)["2010":"2021"]
        k = dn.reindex(x.index)
        r = k * (x - 4e-4)
        log("IN24", f"through the triple fund {lev}", "2010..2021", stats(r, E["adj_close"]["SPY"].pct_change()) | dict(days=int(k.sum()), bp=round(x[k].mean() * 1e4, 1)))
    ss, nt, dn, up = sig("SPY"); s2, n2, d2, u2 = sig("QQQ")
    m = pd.concat([ss.where(dn), s2.where(d2)], axis=1).mean(axis=1).dropna()["2001":"2021"]
    sdv = m.std() * 1e4
    log("IN24", "power", "2001..2021", dict(sd_bp=round(sdv), days=len(m), per_year=round(len(m) / 21, 1), t_after_150_days_if_true_25bp=round(25 / (sdv / 150**.5), 2),
        median_bp=round(m.median() * 1e4, 1), hit=round((m > 0).mean(), 2), worst=round(m.min() * 100, 1)))


if __name__ == "__main__":
    for f in sys.argv[1:] or ("in27", "in28", "in29"):
        globals()[f]()
