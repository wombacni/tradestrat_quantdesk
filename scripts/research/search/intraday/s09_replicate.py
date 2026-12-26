# ruff: noqa  (exploratory search code)
"""IN24 on data not looked at before: SPY before 2001, other funds of the same day, foreign indices (their own session).
IN26: the index held, with the fear rule deciding only while the VIX is over 20."""
import sys

from lib import *

vix = cbind("VIX")
TK = ["SPY", "QQQ", "IWM", "DIA", "MDY", "VTI", "RSP", "IWD", "IWF", "SPYG", "SPYV", "VB", "VO", "EWJ", "EWG", "EWU", "EWC", "EWA", "EWZ", "EFA", "EEM", "TLT", "GLD", "LQD", "HYG", "BIL"]
E = etf(("adj_close", "adj_open"), tick=TK)


def one(c, o, a, b, thr=20, bp=2.0, k=.5):
    c, o = c.dropna(), o.dropna()
    ss = c / o - 1
    sd = ss.rolling(60, min_periods=40).std()
    V = vix.reindex(vix.index.union(ss.index)).ffill().reindex(ss.index)
    hi = (V > thr).shift(1, fill_value=False)
    dn, up = (ss < -k * sd).shift(1, fill_value=False), (ss > k * sd).shift(1, fill_value=False)
    ss, hi, dn, up = (x[a:b] for x in (ss, hi, dn, up))
    x = ss[hi & dn]
    if len(x) < 30:
        return None
    net = (ss * (hi & dn) - (hi & dn) * 2 * bp / 1e4)
    return dict(n=len(x), bp=round(x.mean() * 1e4, 1), t=round(x.mean() / x.std() * len(x)**.5, 2), after_up=round(ss[hi & up].mean() * 1e4, 1),
                calm_after_down=round(ss[~hi & dn].mean() * 1e4, 1), sharpe=stats(net)["sharpe"])


def funds():
    log("IN24", "unseen years: SPY 1993 to 2000", "1994..2000", one(E["adj_close"]["SPY"], E["adj_open"]["SPY"], "1994", "2000"))
    for a, b in (("2001", "2009"), ("2010", "2021")):
        for f in TK[2:-1]:
            r = one(E["adj_close"][f], E["adj_open"][f], a, b)
            if r:
                log("IN24", f"other funds: {f}", f"{a}..{b}", r)


def foreign():
    p = EXT / "index_daily/clean/daily.parquet"
    d = pd.read_parquet(p)
    d = d if "date" in d.columns else d.reset_index()
    d = d[d.date <= CUT]
    meta = pd.read_parquet(EXT / "index_daily/clean/meta.parquet").set_index("symbol")["open_real_from"]
    meta = pd.to_datetime(meta.dropna().astype(int).astype(str) + "-01-01")
    s = "ticker" if "ticker" in d.columns else "symbol"
    for t, g in d.groupby(s):
        g = g.set_index("date").sort_index()
        if "open" not in g or not (g.open.notna().mean() > .9):
            continue
        g = g[g.index >= meta.get(t, pd.Timestamp("2100"))]
        if len(g) < 750:
            continue
        fake = ((g.open / g.close.shift(1) - 1).abs() < 1e-5).mean()
        if fake > .05:
            continue
        r = one(g.close.where(g.close > 0), g.open.where(g.open > 0), "2001", "2021")
        if r:
            log("IN24", f"foreign index {t}", "2001..2021", r)


def in26():
    """Forms B, C and the simple rule here choose the night with the same close and are VOID; s10 has the right ones."""
    for f in ("SPY", "QQQ", "IWM"):
        c, o = E["adj_close"][f].dropna(), E["adj_open"][f].dropna()
        nt, ss = o / c.shift(1) - 1, c / o - 1
        V = vix.reindex(vix.index.union(c.index)).ffill().reindex(c.index)
        hi = V > 20
        dn = ss < 0
        h1, d1 = hi.shift(1, fill_value=False), dn.shift(1, fill_value=False)
        # night t-1 -> t belongs to the evening of t-1; the session of t is decided in the same evening
        S = {"A fear: no session after an up session": (pd.Series(True, c.index), ~(h1 & ~d1)),
             "B fear: only sessions after a down session, no nights": (~h1, ~h1 | d1),
             "C fear: day and night only after a down session": (~h1 | d1, ~h1 | d1),
             "simple rule: out while the VIX is over 20": (~h1, ~h1)}
        for a, b in (("2001", "2009"), ("2010", "2021")):
            bill = (E["adj_close"]["BIL"].pct_change(fill_method=None).reindex(c.index).fillna(0))
            full = ((1 + nt) * (1 + ss) - 1 - bill)[a:b]
            hs = stats(full)
            log("IN26", f"held {f}", f"{a}..{b}", hs)
            for v, (n, s) in S.items():
                n, s = n.astype(float), s.astype(float)
                # position path: night of t, session of t, next night
                tr = (s - n).abs() + (n.shift(-1) - s).abs().fillna(0)
                r = ((1 + n * nt) * (1 + s * ss) - 1 - n * bill - tr * 2e-4)[a:b]
                q = stats(r, full)
                q["dd_constant_same_vol"] = round(hs["dd"] * r.std() / full.std(), 1)
                q["trades_y"] = round(tr[a:b].mean() * 252)
                log("IN26", f"{v}, {f}", f"{a}..{b}", q)


if __name__ == "__main__":
    for f in sys.argv[1:] or ("funds", "foreign", "in26"):
        globals()[f]()
