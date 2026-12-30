# ruff: noqa: E501
"""momentum-r04: error rates of the pass rule of the gate, after the skeptic. Every day gets one random sign: no direction shown.

Slope: member returns on the known order (cut at its 99th percentile, divided by its mean) with day and share effects taken
out, errors by day. Strict slope: also without (the share's fixed thinness x the index's move of the day), so that only the
funds' size over time and the share's own trade are left. Size slope: the same with the thinness of the day, so that only
the funds' size over time is left. "size": the same with the thinness of the day, so that only the funds' size over time is left. Reads gate_cases.pkl in the folder given as first argument.
"""
import os
import sys

import numpy as np
import pandas as pd

N = 20000
X = pd.read_pickle(sys.argv[1] + "/gate_cases.pkl").reset_index(drop=True)
rng = np.random.default_rng(11)
d, days = pd.factorize(X.date, sort=True)
s, names = pd.factorize(X.share)
n = len(days)
o = X.order.clip(upper=X.order.quantile(0.99))
o = (o / o.mean()).values
thin = (X.w / X.h20).groupby(X.share).transform("mean")
thin = (thin / thin.mean()).values
now = (X.w / X.h20).values
now = now / now.mean()  # thinness of the day: weight against the usual half hour, no fund size in it
move = X.mv.abs().groupby(X.date).transform("mean")
move = (move / move.mean()).values
calm = ~((days >= "2020-02-20") & (days <= "2020-04-30"))


# weight of a day: 1 / variance of SOXX's daily moves in the 20 days before, known the evening before
_f = pd.read_parquet(
    os.environ["QUANTDESK_STORE"] + "/ext/sharadar/clean/funds.parquet",
    columns=["ticker", "date", "closeadj"],
    filters=[("ticker", "==", "SOXX"), ("date", ">=", pd.Timestamp("2019-10-01").date()), ("date", "<=", pd.Timestamp("2021-12-31").date())],
)
_c = _f.assign(date=pd.to_datetime(_f.date)).set_index("date").closeadj.sort_index()
_v = (_c.pct_change() ** 2).rolling(20).mean().shift()
wt = (1 / _v).reindex(days).values
assert np.isfinite(wt).all()
wt = wt / wt.mean()


def out(cols, keep, weighted=False):
    """regressor o with day and share dummies (and cols) projected out on the rows kept; times the day's weight"""
    D = np.zeros((keep.sum(), n + len(names)))
    r = np.arange(keep.sum())
    D[r, d[keep]] = 1
    D[r, n + s[keep]] = 1
    Z = np.c_[D, *[c[keep] for c in cols]] if cols else D
    w = wt[d[keep]] if weighted else np.ones(keep.sum())
    q = np.sqrt(w)
    z = np.zeros(len(o))
    z[keep] = w * (o[keep] - Z @ np.linalg.lstsq(Z * q[:, None], o[keep] * q, rcond=None)[0])
    return z


def by_day(v):
    return np.bincount(d, v, n)


cnt = by_day(np.ones(len(X)))
r, y, c = X.r.values, (X.r - 1.2 * X.q).values, (X.r - X.ctl).values
allr, cr = np.ones(len(X), bool), calm[d]
Z = {"slope": (out([], allr), out([], cr)), "strict": (out([thin * move], allr), out([thin * move], cr)), "size": (out([now * move], allr), out([now * move], cr)), "sizew": (out([now * move], allr, True), out([now * move], cr, True))}
for k, (z, zc) in Z.items():
    S = by_day(z * r)
    e = np.sqrt((S**2).sum()) / (z * o).sum()
    Sc = by_day(zc * r)
    ec = np.sqrt((Sc**2).sum()) / (zc * o).sum()
    print(f"{k:7s} error {e:4.1f} bp for an average order; without the spring {ec:4.1f}; share of the squared scatter in the spring {(S[~calm]**2).sum() / (S**2).sum():.2f}")


class Full:
    """weighted size slope with the errors from the residuals of the full regression, by day"""

    def __init__(self, keep):
        self.keep = keep
        D = np.zeros((keep.sum(), n + len(names) + 1))
        i = np.arange(keep.sum())
        D[i, d[keep]] = 1
        D[i, n + s[keep]] = 1
        D[i, -1] = (now * move)[keep]
        self.q = np.sqrt(wt[d[keep]])
        self.Z, self.P = D, np.linalg.pinv(D * self.q[:, None])
        self.ot = self.resid(o)
        self.w = wt[d[keep]] * self.ot
        self.Q = np.bincount(d[keep], self.w * self.ot, n)
        G = np.zeros((keep.sum(), n))
        G[i, d[keep]] = r[keep]
        self.A = np.stack([np.bincount(d[keep], self.w * c, n) for c in (G - self.Z @ (self.P @ (G * self.q[:, None]))).T], axis=1)

    def resid(self, v):
        v = v[self.keep]
        return v - self.Z @ (self.P @ (v * self.q))

    def effect(self, eff):
        return np.bincount(d[self.keep], self.w * self.resid(eff), n)

    def t(self, g, F):
        u = self.A @ g + F
        sl = u.sum() / self.Q.sum()
        return sl / (np.sqrt(((u - sl * self.Q) ** 2).sum()) / self.Q.sum())


FULL, FULLC = Full(allr), Full(cr)


def t_mean(v):
    return v.mean(0), v.mean(0) / (v.std(0, ddof=1) / np.sqrt(len(v)))


def rates(eff):
    """eff: true push of each case in the direction of the move, bp; the matched shares get none"""
    E = by_day(eff) / cnt
    a, b = by_day(y) / cnt, by_day(c) / cnt
    sc = {k: [(by_day(z * r), by_day(z * eff), by_day(z * o)) for z in zz] for k, zz in Z.items()}
    hit = np.zeros(8)
    Fa, Fc2 = FULL.effect(eff), FULLC.effect(eff)
    for _ in range(N):
        g = rng.choice([-1, 1], n)
        m, tm = t_mean(g * a + E)
        x = g * b + E
        base = m >= 5 and tm > 1.65 and x.mean() > 0 and (g * a + E)[calm].mean() > 0 and x[calm].mean() > 0
        hit[0] += base
        if not base:
            continue
        res = {}
        for k in sc:
            (S, F, Q), (Sc, Fc, Qc) = sc[k]
            u = g * S + F
            sl = u.sum() / Q.sum()
            res[k] = (sl / (np.sqrt(((u - sl * Q) ** 2).sum()) / Q.sum()), (g * Sc + Fc).sum() > 0)
        A, B, C, G = res["slope"], res["strict"], res["size"], res["sizew"]
        hit += [0, A[0] > 1.65 and A[1], B[0] > 1.65 and B[1], C[0] > 1.65 and C[1], C[0] > 1.28 and C[1], G[0] > 1.65 and G[1], G[0] > 1.28 and G[1], FULL.t(g, Fa) > 1.65 and FULLC.t(g, Fc2) > 0]
    return 100 * hit / N


one = np.ones(len(X))
half = (thin > np.median(thin)).astype(float)
W = {
    "nothing": 0 * one,
    "order pushes 3.5 bp": 3.5 * o,
    "order pushes 5 bp": 5 * o,
    "order pushes 7 bp": 7 * o,
    "order pushes 10 bp": 10 * o,
    "sector drifts 7 bp": 7 * one,
    "sector drifts 7 bp, thin half 3 more": 7 * one + 3 * half,
    "drift grows with the move, mean 7": 7 * move,
    "drift and lag of the thin grow with the move, mean 7": 7 * move * thin,
    "drift, and lag grows with move and thinness of the day": 7 * move * now,
    "the same, half as large, and order 4": 3.5 * move * now + 4 * o,
    "sector 4 and order 4": 4 * one + 4 * o,
}
print("\ngate opens, of 100. base: main >= 5 bp and > 1.65 errors, less_matched > 0, both > 0 without the spring")
print(f"{'truth':54s}{'base':>7s}{'+slope':>8s}{'+strict':>9s}{'+size':>8s}{'size1.28':>10s}{'+weighted':>10s}{'weigh1.28':>10s}{'RULE':>7s}")
for k, e in W.items():
    h = rates(e)
    print(f"{k:54s}{h[0]:7.0f}{h[1]:8.0f}{h[2]:9.0f}{h[3]:8.0f}{h[4]:10.0f}{h[5]:10.0f}{h[6]:10.0f}{h[7]:7.0f}")
