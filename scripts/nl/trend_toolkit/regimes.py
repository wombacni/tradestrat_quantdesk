# ruff: noqa: E501
"""Family 5: regime models, fitted on the past only and read with FILTERED states.

The classic error is to fit once on all years or to use smoothed states: both know the future. Here the
model of a year is fitted on the days before it, and the state of day t uses days up to t.
All refits of a series run side by side in numpy, which makes the honest version as fast as the wrong one.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .common import excess, latch, result


def _forward(b0, b1, par):
    """Filtered probability of state 1 for every day (rows) and every parameter set (columns)."""
    mu, var, p01, p10, q = par
    n = b0.shape[0]
    a = np.empty_like(b0)
    scale = np.empty_like(b0)
    x1 = q
    for t in range(n):
        if t:
            x1 = a[t - 1] * (1 - p10) + (1 - a[t - 1]) * p01
        u1, u0 = x1 * b1[t], (1 - x1) * b0[t]
        s = u0 + u1
        a[t], scale[t] = u1 / s, s
    return a, scale


def _density(x, mu, var):
    e = -0.5 * ((x[:, None, None] - mu) ** 2 / var + np.log(var))
    e -= e.max(axis=2, keepdims=True)
    b = np.exp(np.maximum(e, -600))
    return b[:, :, 0], b[:, :, 1]


def fit_hmm(x, ends, steps):
    """EM for a calm (0) and a wild (1) Gaussian state on x[:end], one column per end."""
    ends = np.asarray(ends)
    n, k = ends.max(), len(ends)
    x = x[:n]
    live = np.arange(n)[:, None] < ends  # (day, fit)
    c1, c2 = np.cumsum(x), np.cumsum(x**2)
    m = c1[ends - 1] / ends
    v = c2[ends - 1] / ends - m**2
    mu = np.stack([m + 0.02, m - 0.05], 1)
    var = np.stack([0.5 * v, 3.0 * v], 1)
    p01, p10, q = np.full(k, 0.02), np.full(k, 0.05), np.full(k, 0.3)
    for _ in range(steps):
        b0, b1 = _density(x, mu, var)
        a, s = _forward(b0, b1, (mu, var, p01, p10, q))
        g = np.empty_like(a)  # smoothed state INSIDE the training days: allowed there, used nowhere else
        w01, w10 = np.empty_like(a), np.empty_like(a)
        r0, r1 = np.ones(k), np.ones(k)
        g[n - 1] = a[n - 1]
        w01[n - 1] = w10[n - 1] = 0.0
        last = ends - 1
        for t in range(n - 2, -1, -1):
            f0, f1 = b0[t + 1] * r0 / s[t + 1], b1[t + 1] * r1 / s[t + 1]
            in_ = t < last
            w01[t] = np.where(in_, (1 - a[t]) * p01 * f1, 0.0)
            w10[t] = np.where(in_, a[t] * p10 * f0, 0.0)
            n0 = (1 - p01) * f0 + p01 * f1
            n1 = p10 * f0 + (1 - p10) * f1
            r0, r1 = np.where(in_, n0, 1.0), np.where(in_, n1, 1.0)
            g[t] = a[t] * r1 / (a[t] * r1 + (1 - a[t]) * r0)
        g1 = np.where(live, g, 0.0)
        g0 = np.where(live, 1 - g, 0.0)
        s0, s1 = g0.sum(0) + 1e-9, g1.sum(0) + 1e-9
        mu = np.stack([x @ g0 / s0, x @ g1 / s1], 1)
        var = np.stack([(x**2) @ g0 / s0, (x**2) @ g1 / s1], 1) - mu**2
        var = np.maximum(var, 1e-4)
        p01 = np.clip(w01.sum(0) / s0, 1e-4, 0.5)
        p10 = np.clip(w10.sum(0) / s1, 1e-4, 0.5)
        q = np.clip(g[0], 0.01, 0.99)
    flip = var[:, 0] > var[:, 1]
    mu[flip], var[flip] = mu[flip][:, ::-1], var[flip][:, ::-1]
    p01, p10 = np.where(flip, p10, p01), np.where(flip, p01, p10)
    q = np.where(flip, 1 - q, q)
    return mu, var, p01, p10, q


def refit_days(n, start, every):
    return np.arange(start, n, every)


def hmm_probability(d, start=504, refit=252, steps=20) -> pd.Series:
    """Filtered probability of the wild state; the parameters of a stretch come from the days before it."""
    x = excess(d).to_numpy() * 100
    n = len(x)
    out = np.full(n, np.nan)
    ends = refit_days(n, start, refit)
    if len(ends):
        par = fit_hmm(x, ends, steps)
        b0, b1 = _density(x, par[0], par[1])
        a, _ = _forward(b0, b1, par)
        for j, e in enumerate(ends):
            stop = ends[j + 1] if j + 1 < len(ends) else n
            out[e:stop] = a[e:stop, j]
    return pd.Series(out, d.index)


def hmm2(d, start=504, refit=252, steps=20, out=0.7, back=0.3):
    p = hmm_probability(d, start, refit, steps)
    return result(latch(p <= back, p > min(out, 0.99)), p)


def jump_features(d) -> np.ndarray:
    """Downside deviation (half-life 10 days) and Sortino ratios (20 and 60 days) of the excess return."""
    r = excess(d)
    fall = r.clip(upper=0) ** 2

    def dd(h):
        return np.sqrt(fall.ewm(halflife=h).mean()).clip(lower=1e-4)

    f = [dd(10)] + [r.ewm(halflife=h).mean() / dd(h) for h in (20, 60)]
    return np.column_stack(f)


def _decode(loss0, loss1, pen):
    """Cheapest path of states for every column; returns the path."""
    n, k = loss0.shape
    from0, from1 = np.empty((n, k), bool), np.empty((n, k), bool)
    v0, v1 = loss0[0].copy(), loss1[0].copy()
    for t in range(1, n):
        j0, j1 = v1 + pen < v0, v0 + pen < v1
        from0[t], from1[t] = j0, j1  # True: came from the other state
        v0, v1 = np.where(j0, v1 + pen, v0) + loss0[t], np.where(j1, v0 + pen, v1) + loss1[t]
    path = np.empty((n, k), bool)
    cur = v1 < v0
    path[n - 1] = cur
    for t in range(n - 1, 0, -1):
        cur = np.where(cur, ~from1[t], from0[t])
        path[t - 1] = cur
    return path, np.minimum(v0, v1)


def jump_states(d, start=504, window=3000, refit=126, penalty=50.0) -> pd.Series:
    """1 in the bear state of the statistical jump model, read online."""
    f, r = jump_features(d), excess(d).to_numpy()
    n = len(r)
    out = np.full(n, np.nan)
    ends = refit_days(n, start, refit)
    if not len(ends):
        return pd.Series(out, d.index)
    k, q = len(ends), f.shape[1]
    size = min(window, ends[-1])
    # every window is right-aligned; days before the start of the data cost nothing in either state
    idx = ends[None, :] - size + np.arange(size)[:, None]
    ok = idx >= 0
    data = f[np.maximum(idx, 0)]
    ret = np.where(ok, r[np.maximum(idx, 0)], 0.0)
    w = ok[:, :, None]
    cnt = ok.sum(0)[:, None]
    mean = (data * w).sum(0) / cnt
    sd = np.sqrt((((data - mean) ** 2) * w).sum(0) / cnt) + 1e-12
    z = (data - mean) / sd
    best, theta = np.full(k, np.inf), np.zeros((k, 2, q))
    dd, s60 = np.where(ok, z[:, :, 0], np.nan), np.where(ok, z[:, :, 2], np.nan)
    starts = (
        dd > np.nanquantile(dd, 0.8, axis=0),
        s60 < np.nanquantile(s60, 0.3, axis=0),
        dd > np.nanquantile(dd, 0.5, axis=0),
    )
    for lab in starts:
        lab = lab & ok
        cost = np.full(k, np.inf)
        for _ in range(12):
            c1 = np.maximum(lab.sum(0), 1)[:, None]
            c0 = np.maximum((ok & ~lab).sum(0), 1)[:, None]
            t1 = (z * (lab & ok)[:, :, None]).sum(0) / c1
            t0 = (z * (ok & ~lab)[:, :, None]).sum(0) / c0
            l0 = np.where(ok, 0.5 * ((z - t0) ** 2).sum(2), 0.0)
            l1 = np.where(ok, 0.5 * ((z - t1) ** 2).sum(2), 0.0)
            new, c = _decode(l0, l1, penalty)
            same = (new == lab)[ok].all()
            lab, cost = new & ok, c
            if same:
                break
        better = cost < best
        gain1 = (ret * lab).sum(0)
        gain0 = (ret * (ok & ~lab)).sum(0)
        bear1 = (gain1 <= gain0)[:, None]
        th = np.stack([np.where(bear1, t0, t1), np.where(bear1, t1, t0)], 1)  # state 1 = bear
        theta[better], best[better] = th[better], cost[better]
    # online: values run forward from the start of the window through the days until the next refit
    more = np.arange(refit)[:, None] + ends[None, :]
    live = more < n
    zz = (f[np.minimum(more, n - 1)] - mean) / sd
    v = []
    for s in (0, 1):
        a = np.where(ok, 0.5 * ((z - theta[:, s]) ** 2).sum(2), 0.0)
        b = np.where(live, 0.5 * ((zz - theta[:, s]) ** 2).sum(2), 0.0)
        v.append(np.vstack([a, b]))
    v0, v1 = np.zeros(k), np.zeros(k)
    for t in range(size + refit):
        v0, v1 = np.minimum(v0, v1 + penalty) + v[0][t], np.minimum(v1, v0 + penalty) + v[1][t]
        low = np.minimum(v0, v1)
        v0, v1 = v0 - low, v1 - low
        if t >= size:
            i = t - size
            m = live[i]
            out[more[i][m]] = (v1 < v0)[m]
    return pd.Series(out, d.index)


def jump_model(d, start=504, window=3000, refit=126, penalty=50.0):
    s = jump_states(d, start, window, refit, penalty)
    return result(1.0 - s.fillna(0.0), 1.0 - s)
