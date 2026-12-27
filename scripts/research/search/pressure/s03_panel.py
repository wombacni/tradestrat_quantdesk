# ruff: noqa
"""P04 high-volume premium and P09 large firms lead small ones, daily, checked panel with the Russell 1000 and 2000. Cut at 2021-12-31 by the loader's `end`."""
from lib import *
import sys, gc
from types import SimpleNamespace as NS
np.seterr(all="ignore")

def panel():
    kw = dict(start="2017-02-01", end="2021-12-31", lookback=260)
    p = us_panel.load(["r1000", "r2000", "sp400", "sp600"], **kw)
    assert p.close.index.max() <= CUT
    m = {k: us_panel.load(k, verify=False, **kw).member.reindex(columns=p.close.columns, fill_value=False).to_numpy() for k in ("r1000", "sp400")}
    gc.collect()
    days, names = p.close.index, p.close.columns
    tr = p.close.to_numpy(float).copy(); pr = p.price.to_numpy("float32"); vol = p.volume.to_numpy("float32")
    d = p.delisting("by_reason_v1"); last = p.ends.set_index("label")["last"]
    for j, n in enumerate(names):
        if n in d:
            i = days.get_indexer([last[n]])[0]
            if 0 <= i < len(tr) - 1 and np.isfinite(tr[i, j]): tr[i + 1:, j] = tr[i, j] * (1 + d[n])
    alive = np.isfinite(pr)
    ret = np.where(alive, tr / sh(tr, 1) - 1, np.nan).astype("float32")
    mem = p.member.to_numpy(); grp = np.where(~mem, 0, np.where(m["sp400"], 2, np.where(m["r1000"], 1, 3))).astype("int8")
    B = NS(w=NS(days=days, names=names), grp=grp, i0=days.searchsorted(START), tr=tr, price=pr, vol=vol, ret=ret, version=p.version)
    B.sig = roll(ret, 60, "std"); B.dv = roll(pr * vol, 20, "median")
    B.cum = (pr / tr).astype("float32")
    susp = p.suspect.to_numpy()
    B.ok = (grp > 0) & (pr >= 5) & (B.dv >= 5e6) & (B.sig > 0) & np.isfinite(ret) & ~susp & ~(sh(susp.astype("float32"), -1) == 1)
    B.ok[:B.i0] = False
    vr = rank_in(B.sig, B.ok, grp); B.third = np.nan_to_num(np.ceil(vr * 3), nan=0).astype("int8")
    c = json.load(open(IS / "cost.json")); b = c["b"]
    f = b[3] + b[4] * (np.log(B.dv) - np.log(1e8)) + b[5] * (np.log(pr) - np.log(50)) + b[6] * (np.log(B.sig * 1.2) - np.log(.025))
    B.c = np.maximum(np.exp(f) * c["smear"], .005 / pr * 1e4).astype("float32")
    B.fwd = lambda h, first=1: ((sh(tr, -(first + h)) / sh(tr, -first) - 1) * 1e4).astype("float32")
    return B


if __name__ == "__main__":
    B = panel(); ok, grp, w = B.ok, B.grp, B.w; which = sys.argv[1:] or ["P04", "P09"]
    print("panel", B.version, "stocks a day", {g: int((ok & (grp == g)).sum() / (len(ok) - B.i0)) for g in (1, 2, 3)}, "median cost a side", {g: round(float(np.median(B.c[ok & (grp == g)])), 1) for g in (1, 2, 3)})
    cost = 2 * B.c
    if "P04" in which:
        v = B.vol * B.cum
        k = pd.DataFrame(v).rolling(50, min_periods=45).rank().to_numpy("float32")
        hi, lo = k >= 46, k <= 5
        r, l0 = B.fwd(20), {"lag0": B.fwd(20, 0), "first5": B.fwd(5)}
        study(B, "P04", "A volume in top 5 of 50, 20 days", ok & hi, r, cost, 20, plain=ok & lo, others=l0, note="plain = the 5 lowest-volume days")
        v5 = roll(v, 5, "sum", 0, 5); top = np.all([v5 > sh(v5, 5 * i) for i in range(1, 10)], axis=0); low = np.all([v5 < sh(v5, 5 * i) for i in range(1, 10)], axis=0)
        wk = np.r_[w.days[1:].isocalendar().week.to_numpy() != w.days[:-1].isocalendar().week.to_numpy(), False][:, None]
        study(B, "P04", "B week's volume highest of 10, 20 days", ok & top & wk, r, cost, 4, plain=ok & low & wk, others=l0, note="plain = lowest of 10 weeks; errors: cohorts are weekly")
        q = rank_in(B.ret, ok, grp)
        study(B, "P04", "C as A, middle returns", ok & hi & (q > .3) & (q < .7), r, cost, 20, plain=ok & lo & (q > .3) & (q < .7), others=l0, note="plain = low volume, middle returns")
    if "P09" in which:
        f = pd.read_parquet(STORE / "ext/us_smid_universe/clean/membership.parquet", columns=["label", "industry", "date"]); f = f[f.date <= CUT].dropna().sort_values("date").drop_duplicates("label", keep="last")
        ind = f.set_index("label").industry.reindex(w.names); code, lab = pd.factorize(ind)
        print("industries", len(lab), "without", int((code < 0).sum()))
        r5 = (B.tr / sh(B.tr, 5) - 1).astype("float32")
        G = np.eye(len(lab) + 1, dtype="float32")[code][:, :len(lab)]                      # stock x industry
        def mean(x, m):
            z = m & np.isfinite(x) & (np.abs(x) < 1); n = z.astype("float32") @ G
            return np.where(n >= 3, (np.where(z, x, 0) @ G) / np.maximum(n, 1), np.nan), n
        def best(x):
            q = pd.DataFrame(x).rank(axis=1, pct=True).to_numpy(); t = q > .8
            return (t.astype("float32") @ G.T) > 0
        big, small = ok & (grp == 1), ok & (grp == 3)
        L5, nL = mean(r5, big); S5, nS = mean(r5, small); L1, _ = mean(B.ret, big); S1, _ = mean(B.ret, small)
        both = np.isfinite(L5) & np.isfinite(S5); print("industries used a day", both[B.i0:].sum(1).mean().round(1))
        f = lambda x: np.where(both, x, np.nan)
        study(B, "P09", "A week, hold 5", small & best(f(L5)), B.fwd(5), cost, 5, pool=small, plain=small & best(f(S5)), others={"lag0": B.fwd(5, 0)}, note="plain = the small firms' own industry return")
        study(B, "P09", "B day, hold 1", small & best(f(L1)), B.fwd(1), cost, 1, pool=small, plain=small & best(f(S1)), others={"lag0": B.fwd(1, 0)})
        study(B, "P09", "C large less small, hold 5", small & best(f(L5 - S5)), B.fwd(5), cost, 5, pool=small, plain=small & best(f(S5)), others={"lag0": B.fwd(5, 0)})
