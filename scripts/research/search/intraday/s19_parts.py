# ruff: noqa  (exploratory search code)
"""Job 2 (where in the session IN24 is paid) and job 3 (noise band by VIX level; IN24 through leveraged funds)."""
import sys

from lib import *
from s12_more import sig

BAND = Path("/Users/wombacni/Documents/tradestrat_quantdesk/data/store/nl_results/intraday_band/dev_daily.parquet")


def parts():
    F = Funds()
    S = {f: sig(f) for f in ("SPY", "QQQ")}
    rows = []
    for f, (ss, nt, dn, up) in S.items():
        o, c = F.daily["open"][f].reindex(F.days), F.C[f]
        p10, p15 = F.at("10:00")[f], F.at("15:00")[f]
        d = pd.DataFrame({"first": p10 / o - 1, "middle": p15 / p10 - 1, "last": c / p15 - 1, "session": c / o - 1})
        d["on"] = dn.reindex(F.days).fillna(False).astype(bool)
        rows.append(d.assign(f=f))
    d = pd.concat(rows)
    out = {}
    for k, g in [(y, g) for y, g in d[d.on].groupby(d[d.on].index.year)] + [("all", d[d.on])]:
        out[str(k)] = (len(g) // 2, *[round(g[x].mean() * 1e4, 1) for x in ("first", "middle", "last", "session")])
    out["all t"] = tuple(round(d[d.on][x].groupby(level=0).mean().pipe(lambda s: s.mean() / s.std() * len(s)**.5), 1) for x in ("first", "middle", "last", "session"))
    out["all other sessions"] = (int((~d.on).sum() // 2), *[round(d[~d.on][x].mean() * 1e4, 1) for x in ("first", "middle", "last", "session")])
    log("IN24", "job 2: fund-days/2, first half hour / 10-15 / last hour / session, bp, SPY and QQQ", "2016-02..2021-12", out, "measurement")
    # sessions by year, long history
    x = sum((S[f][0].where(S[f][2])) for f in S) / 1
    y = pd.concat([S[f][0].where(S[f][2]) for f in S], axis=1).mean(axis=1)["2001":"2021"].dropna()
    log("IN24", "job 2: session by year, days / bp, SPY and QQQ", "2001..2021", {int(k): (len(g), round(g.mean() * 1e4, 1)) for k, g in y.groupby(y.index.year)}, "measurement")


def band():
    d = pd.read_parquet(BAND)
    assert d.index.max() <= CUT
    v = cbind("VIX")
    k = {"A VIX over 20": v > 20, "B VIX 20 or lower": v <= 20, "C VIX over its 252-day median": v > v.rolling(252).median()}
    cc = etf(("adj_close",), tick=["SPY"])["adj_close"]["SPY"].pct_change(fill_method=None)
    for nm, x in k.items():
        on = x.shift(1).reindex(d.index).fillna(False).astype(bool)
        r = d.headline.where(on, 0)
        o = stats(r, cc.reindex(d.index) - d.rf)
        o.update(days=int(on.sum()), bp_on_day=round(d.headline[on].mean() * 1e4, 2), t_on_day=round(d.headline[on].mean() / d.headline[on].std() * on.sum()**.5, 2),
                 gross_bp_on_day=round(d.gross[on].mean() * 1e4, 2), sharpe_within=round(d.headline[on].mean() / d.headline[on].std() * 252**.5, 2),
                 twin_sharpe_within=round(d.twin[on].mean() / d.twin[on].std() * 252**.5, 2),
                 sharpe_2x=stats(d["headline__2x"].where(on, 0))["sharpe"], years={int(a): round(100 * b.sum(), 1) for a, b in r.groupby(r.index.year)})
        log("IN38", nm, "2016-01..2021-12", o)


def lever():
    tk = ["SPY", "QQQ", "UPRO", "TQQQ", "SSO", "QLD", "BIL"]
    E = etf(("adj_close", "adj_open"), tick=tk)
    S = {f: sig(f) for f in ("SPY", "QQQ")}
    dn = {f: S[f][2] for f in S}
    ex = lambda f: (E["adj_close"][f] / E["adj_open"][f] - 1)
    bench = E["adj_close"]["SPY"].pct_change(fill_method=None)
    for nm, funds, share, bp in (("plain SPY+QQQ (reference)", ("SPY", "QQQ"), 1, 2), ("A UPRO+TQQQ, whole account", ("UPRO", "TQQQ"), 1, 4),
                                 ("B SSO+QLD, whole account", ("SSO", "QLD"), 1, 4), ("C UPRO+TQQQ, a third", ("UPRO", "TQQQ"), 1 / 3, 4)):
        r = sum((dn[u] * (ex(f).reindex(dn[u].index) - 2 * bp / 1e4)).fillna(0) for u, f in zip(("SPY", "QQQ"), funds)) * share / 2
        r2 = sum((dn[u] * (ex(f).reindex(dn[u].index) - 4 * bp / 1e4)).fillna(0) for u, f in zip(("SPY", "QQQ"), funds)) * share / 2
        r, r2 = r["2010-07":"2021"], r2["2010-07":"2021"]
        o = stats(r, bench.reindex(r.index))
        o.update(sharpe_2x=stats(r2)["sharpe"], worst_day=round(100 * r.min(), 1), years={int(a): round(100 * ((1 + b).prod() - 1), 1) for a, b in r.groupby(r.index.year)},
                 cagr=round(100 * ((1 + r).prod()**(252 / len(r)) - 1), 1))
        if funds[0] != "SPY":
            o["bp_session_vs_multiple"] = {f: (round(ex(f).reindex(dn[u].index)[dn[u]]["2010-07":"2021"].mean() * 1e4, 1),
                                              round((3 if f in ("UPRO", "TQQQ") else 2) * ex(u).reindex(dn[u].index)[dn[u]]["2010-07":"2021"].mean() * 1e4, 1)) for u, f in zip(("SPY", "QQQ"), funds)}
        log("IN39", nm, "2010-07..2021-12", o, f"cost {bp} bp a side")


if __name__ == "__main__":
    for f in sys.argv[1:] or ("parts", "band", "lever"):
        globals()[f]()
