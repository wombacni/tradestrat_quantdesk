# ruff: noqa: E501
"""The executable form: top tenth of a score, equal weight, weekly tranches, real turnover and cost, against the same lists.

Signal on the close of t, filled at the close of t+1. Mean of the five possible weekdays. The comparison holds all eligible
stocks of the same lists in the book's own list proportions, through the same machine, and pays nothing.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from dlib import LEVELS, LISTS, Panel


def cost_side(dv):
    v = np.nan_to_num(dv)
    return 1e-4 * np.where(v >= 1e8, 5.0, np.where(v >= 1.5e7, 15.0, 20.0))


class Books:
    def __init__(self, p: Panel, period):
        self.p = p
        self.a = int(p.days.searchsorted(pd.Timestamp(period[0])))
        self.b = int(p.days.searchsorted(pd.Timestamp(period[1]), "right")) - 1
        self.cost = cost_side(p.dv)
        self.start = np.searchsorted(p.di, np.arange(len(p.days) + 1))
        self.cache: dict = {}
        r = pd.read_csv(__import__("dlib").STORE / "meta/rates.csv", parse_dates=[0], index_col=0).loc[: p.cut]["dtb3"]
        self.rf = (r.reindex(p.days, method="ffill") / 100 / 252).to_numpy()

    def weights(self, code, t, top, only=None):
        i = np.arange(self.start[t], self.start[t + 1])
        c = code[i]
        m = (c >= top) & (c < LEVELS)
        if only is not None:
            m &= self.p.li[i] == only
        w, u = np.zeros(self.p.close.shape[1]), np.zeros(self.p.close.shape[1])
        k = m.sum()
        if k < 5:
            return w, u
        w[self.p.sj[i[m]]] = 1.0 / k
        n = np.bincount(self.p.li[i[m]], minlength=4)
        every = np.bincount(self.p.li[i], minlength=4)
        u[self.p.sj[i]] = (n / k / np.maximum(every, 1))[self.p.li[i]]
        return w, u

    def fills(self, weekday):
        d = self.p.days
        monday = (d - pd.to_timedelta(d.weekday, unit="D")).values
        x = pd.DataFrame({"m": monday, "w": d.weekday, "i": range(len(d))})
        f = x[x["w"] <= weekday].groupby("m")["i"].max()
        g = x.groupby("m")["i"].min()
        f = f.reindex(g.index).fillna(g).astype(int).to_numpy()
        return f[(f > self.a) & (f < self.b)]

    def path(self, pick, fills, charge=True):
        p, n = self.p, self.b + 1
        gross, cost, turn, names, w = np.zeros(n), np.zeros(n), 0.0, [], np.zeros(p.close.shape[1])
        for i, f in enumerate(fills):
            e = fills[i + 1] if i + 1 < len(fills) else self.b
            new = np.where((p.last >= f) & ~p.bad[f] & np.isfinite(p.close[f]), pick(f - 1), 0.0)
            s = new.sum()
            new = new / s if s > 0 else new
            move = np.abs(new - w)
            if charge:
                cost[f] = (move * self.cost[f - 1]).sum()
            turn += move.sum() / 2
            c = np.flatnonzero(new)
            names.append(len(c))
            w = np.zeros_like(w)
            if len(c) and e > f:
                g = np.cumprod(1 + p.ret[f + 1: e + 1, c], axis=0) * new[c]
                v = g.sum(1)
                gross[f + 1: e + 1] = v / np.r_[1.0, v[:-1]] - 1
                w[c] = g[-1] / v[-1]
        return gross, cost, turn, float(np.mean(names))

    def run(self, code, weeks=4, top=225, only=None, weekdays=range(5)) -> dict:
        mem: dict = {}

        def get(t, k):
            if t not in mem:
                mem[t] = self.weights(code, t, top, only)
            return mem[t][k]
        g_, c_, u_, turn, names, first = [], [], [], [], [], 0
        for d in weekdays:
            f = self.fills(d)
            a, b, c = [], [], []
            for k in range(weeks):
                g, cc, t, m = self.path(lambda t: get(t, 0), f[k::weeks])
                h, _, _, _ = self.path(lambda t: get(t, 1), f[k::weeks], charge=False)
                a.append(g)
                b.append(cc)
                c.append(h)
                turn.append(t)
                names.append(m)
            first = max(first, f[weeks - 1] + 1)
            g_.append(np.mean(a, 0))
            c_.append(np.mean(b, 0))
            u_.append(np.mean(c, 0))
        ix = self.p.days[first: self.b + 1]
        s = slice(first, self.b + 1)
        years = len(ix) / 252
        return dict(gross=pd.Series(np.mean(g_, 0)[s], ix), cost=pd.Series(np.mean(c_, 0)[s], ix), same=pd.Series(np.mean(u_, 0)[s], ix),
                    turn=float(np.mean(turn)) / years, names=float(np.mean(names)), rf=self.rf[s],
                    weekdays=[(g_[i] - c_[i] - u_[i])[s].mean() * 252 for i in range(len(g_))])


def blocks(x: pd.Series, runs=2000, seed=1):
    """Error of the yearly mean: months in blocks of 1 and 3, the larger."""
    g = x.groupby([x.index.year, x.index.month])
    a, n = g.sum().to_numpy(), g.size().to_numpy()
    rng = np.random.default_rng(seed)
    out = []
    for b in (1, 3):
        st = rng.integers(0, len(a), (runs, int(np.ceil(len(a) / b))))
        i = ((st[..., None] + np.arange(b)) % len(a)).reshape(runs, -1)[:, : len(a)]
        out.append((a[i].sum(1) / n[i].sum(1)).std(ddof=1) * 252)
    return max(out) * np.sqrt(len(a) / (len(a) - 1))


def growth(r):
    return float(np.prod(1 + np.asarray(r)) ** (252 / len(r)) - 1)


def fall(r):
    v = np.r_[1.0, np.cumprod(1 + np.asarray(r))]
    return float((v / np.maximum.accumulate(v) - 1).min())


def summary(b: dict) -> dict:
    act, net = b["gross"] - b["same"], b["gross"] - b["cost"] - b["same"]
    se = blocks(net)
    m = net.groupby([net.index.year, net.index.month]).sum()
    own, same = b["gross"] - b["cost"], b["same"]
    x = same - b["rf"]
    beta = float(np.cov(own, x)[0, 1] / x.var())
    alpha = (own - b["rf"]) - beta * x
    c = b["cost"].mean() * 252
    return dict(gross=act.mean() * 252, cost=c, net=net.mean() * 252, t=net.mean() * 252 / se, double=(net.mean() * 252 - c), se=se, turn=b["turn"], names=b["names"],
                without_best=(m.sum() - m.max()) / (len(net) - 21) * 252, ret=growth(own), ret_same=growth(same), loss=fall(own), loss_same=fall(same), beta=beta,
                alpha=alpha.mean() * 252, alpha_t=alpha.mean() * 252 / blocks(alpha), months=m, weekdays=b["weekdays"],
                years={int(y): round(v * 252, 3) for y, v in net.groupby(net.index.year).mean().items()})


def by_list(books: Books, code, weeks=4) -> dict:
    out = {}
    for k, n in enumerate(LISTS):
        b = books.run(code, weeks, only=k)
        if b["names"] >= 5:
            s = summary(b)
            out[n] = (round(s["gross"], 4), round(s["net"], 4), round(s["t"], 2), round(s["names"]))
    return out
