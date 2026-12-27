# ruff: noqa  (exploratory search code)
"""Checks on IN26 (index held, but while the VIX is over 20 only after a down session). One position path per rule:
night of t-1 to t and session of t are both decided in the evening of t-1; trades at the opening auction."""
import sys

from lib import *
from s09_replicate import E as E0, vix

E = etf(("adj_close", "adj_open"), tick=EQ + ["VTI", "RSP", "IWF", "IWD", "EWJ", "EWG", "BIL"])
P2 = (("2001", "2009"), ("2010", "2021"))


def path(f, kind="C", thr=20.0, down="session", med=False, bp=2.0):
    """Returns (rule excess return, held excess return). kind C: day by day from open to open; A: only the session is left out."""
    c, o = E["adj_close"][f].dropna(), E["adj_open"][f].dropna()
    nt, ss = o / c.shift(1) - 1, c / o - 1
    V = vix.reindex(vix.index.union(c.index)).ffill().reindex(c.index)
    hi = V > (V.rolling(252).median() if med else thr)
    dn = (ss < 0) if down == "session" else (c.pct_change() < 0)
    ok = (~hi | dn).shift(1, fill_value=True).astype(float)               # known the evening before, acts from the open of t
    bill = E["adj_close"]["BIL"].pct_change(fill_method=None).reindex(c.index).fillna(0)
    if kind == "C":                                                       # in from the open of t to the open of t+1
        n, s = ok.shift(1, fill_value=1.0), ok                            # night into t still belongs to yesterday's decision
    else:
        n, s = pd.Series(1.0, c.index), ok
    tr = (s - n).abs() + (n.shift(-1).fillna(1) - s).abs()
    r = (1 + n * nt) * (1 + s * ss) - 1 - n * bill - tr * bp / 1e4
    return r, (1 + nt) * (1 + ss) - 1 - bill, tr


def summ(r, h, a, b):
    q, k = stats(r[a:b], h[a:b]), stats(h[a:b])
    return dict(ann=(q["ann"], k["ann"]), sharpe=(q["sharpe"], k["sharpe"]), dd=(q["dd"], k["dd"]), dd_const=round(k["dd"] * r[a:b].std() / h[a:b].std(), 1), alpha=q["alpha"], alpha_t=q["alpha_t"])


def grid():
    for f in ("SPY", "QQQ"):
        for kind in "AC":
            for a, b in P2:
                out = {}
                for nm, kw in {"15": dict(thr=15), "17.5": dict(thr=17.5), "20": {}, "22.5": dict(thr=22.5), "25": dict(thr=25), "30": dict(thr=30), "1-year median": dict(med=True),
                               "always": dict(thr=0), "20, down close to close": dict(down="cc"), "20 at 5 bp": dict(bp=5.0)}.items():
                    r, h, tr = path(f, kind, **kw)
                    q = stats(r[a:b], h[a:b])
                    out[nm] = (q["ann"], q["sharpe"], q["dd"], q["alpha_t"])
                k = stats(h[a:b])
                log("IN26", f"check {kind} {f}: ann/sharpe/dd/alpha t by VIX line (held {k['ann']}/{k['sharpe']}/{k['dd']})", f"{a}..{b}", out)


def others():
    for kind in "AC":
        for a, b in P2:
            rows = {}
            for f in [x for x in EQ + ["VTI", "RSP", "IWF", "IWD", "EWJ", "EWG"] if x not in ("SPY", "QQQ")]:
                r, h, _ = path(f, kind, bp=2.0 if f in BIG4 else 3.0)
                if h.index[0] > pd.Timestamp(a + "-12-31"):
                    continue
                q = summ(r, h, a, b)
                rows[f] = (q["ann"][0], q["ann"][1], q["sharpe"][0], q["sharpe"][1], q["dd"][0], q["dd"][1], q["alpha_t"])
            t = pd.DataFrame(rows).T
            log("IN26", f"check {kind}: other funds, rule/held ann, sharpe, dd, alpha t", f"{a}..{b}", rows, f"mean {t.mean().round(2).tolist()}; sharpe higher in {(t[2] > t[3]).sum()} of {len(t)}")


def years():
    for f in ("SPY", "QQQ"):
        r, h, tr = path(f, "C")
        r, h = r["2001":], h["2001":]
        y = pd.DataFrame({"rule": r.groupby(r.index.year).apply(lambda x: (1 + x).prod() - 1), "held": h.groupby(h.index.year).apply(lambda x: (1 + x).prod() - 1)}) * 100
        log("IN26", f"check C {f}: by year rule/held", "2001..2021", {k: (round(v.rule, 1), round(v.held, 1)) for k, v in y.iterrows()}, f"trades a year {tr['2001':].mean() * 252:.0f}")
        rng = np.random.default_rng(1)
        n, L = len(r), 20
        R, H = r.values, h.values
        d = []
        w = np.dot(R - R.mean(), H - H.mean()) / np.dot(H - H.mean(), H - H.mean())
        for _ in range(2000):
            i = (rng.integers(0, n, n // L + 1)[:, None] + np.arange(L)).ravel()[:n] % n
            d.append((R[i].mean() / R[i].std() - H[i].mean() / H[i].std()) * 252**.5)
        q = np.percentile(d, [2.5, 50, 97.5]).round(2)
        log("IN26", f"check C {f}: Sharpe difference to held, block bootstrap", "2001..2021", dict(low=q[0], mid=q[1], high=q[2], beta=round(w, 2)))
        rr, hh, _ = path(f, "C")
        if f == "SPY":
            log("IN26", "check C SPY, years before", "1994..2000", summ(rr, hh, "1994", "2000"))


if __name__ == "__main__":
    for f in sys.argv[1:] or ("grid", "others", "years"):
        globals()[f]()
