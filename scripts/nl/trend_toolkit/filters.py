# ruff: noqa: E501
"""Family 7: trend extraction with PAST days only (a two-sided filter would see the future)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.linalg import solve
from scipy.special import ndtr

from .common import by_odds, ewma_vol, excess, fir, latch, log_level, result, scaled


def kalman(d, lengths=(20, 40, 60, 125, 250), start=504, refit=252, vol=60, out=0.3, back=0.5):
    """Drift as a random walk seen through noise (local linear trend without price error).

    In its steady state this is an exponential mean of the returns. Which speed fits best is read off the
    one-step errors of all past days, once a year; before `start` the middle speed is used.
    """
    x = scaled(d, vol)
    p, err = {}, {}
    for n in lengths:
        g = 2 / (n + 1)
        mu = x.ewm(alpha=g, adjust=False).mean()
        e2 = (x - mu.shift(1).fillna(0.0)) ** 2
        err[n] = e2.cumsum()
        p[n] = pd.Series(ndtr(mu / np.sqrt(g)), x.index)
    err, p = pd.DataFrame(err), pd.DataFrame(p)
    choice = np.full(len(x), len(lengths) // 2)
    for t in range(start, len(x), refit):
        choice[t : t + refit] = int(np.argmin(err.iloc[t - 1].to_numpy()))
    q = pd.Series(p.to_numpy()[np.arange(len(x)), choice], x.index)
    return result(by_odds(q, out, back), q)


def second_difference(n) -> np.ndarray:
    m = np.zeros((n - 2, n))
    i = np.arange(n - 2)
    m[i, i], m[i, i + 1], m[i, i + 2] = 1.0, -2.0, 1.0
    return m


def hp_slope_weights(window, lam) -> np.ndarray:
    """Weights on the last `window` levels that give the slope of the smoothed line at its last day."""
    m = second_difference(window)
    a = np.eye(window) + 2 * lam * m.T @ m
    e = np.zeros(window)
    e[-1], e[-2] = 1.0, -1.0
    return solve(a, e, assume_a="pos")


def hp_filter(d, horizon=130, window=504, out=0.3, back=0.5):
    lam = 10.27 * 0.5 * (horizon / (2 * np.pi)) ** 4
    w = hp_slope_weights(window, lam)
    w = w - w.mean()  # a level shift has no slope (removes rounding only)
    slope = fir(log_level(d), w)
    on_returns = np.cumsum(w[::-1])[::-1][1:]  # the same weights as they fall on daily returns
    sd = ewma_vol(excess(d), span=60) * np.sqrt((on_returns**2).sum())
    p = pd.Series(ndtr(slope / sd), d.index).where(slope.notna())
    return result(by_odds(p, out, back), p)


def _solve_banded(diag, r):
    """(D D' + diag) u = r for many right-hand sides; D D' has 6, -4, 1 on its bands."""
    n = r.shape[0]
    l1, l2, dd, y = (np.zeros_like(r) for _ in range(4))
    for i in range(n):
        a0 = 6.0 + diag[i]
        a1 = -4.0
        if i >= 2:
            l2[i] = 1.0 / dd[i - 2]
            a1 = a1 - l2[i] * dd[i - 2] * l1[i - 1]
            a0 = a0 - l2[i] ** 2 * dd[i - 2]
        if i >= 1:
            l1[i] = a1 / dd[i - 1]
            a0 = a0 - l1[i] ** 2 * dd[i - 1]
        dd[i] = a0
        y[i] = r[i]
        if i >= 1:
            y[i] -= l1[i] * y[i - 1]
        if i >= 2:
            y[i] -= l2[i] * y[i - 2]
    u = y / dd
    for i in range(n - 2, -1, -1):
        u[i] -= l1[i + 1] * u[i + 1]
        if i + 2 < n:
            u[i] -= l2[i + 2] * u[i + 2]
    return u


def _ddt(z):
    """D D' z."""
    p = np.pad(z, ((2, 2), (0, 0)))
    return p[:-4] - 4 * p[1:-3] + 6 * p[2:-2] - 4 * p[3:-1] + p[4:]


def l1_trend(y, lam, steps=40):
    """L1 trend filter of every column of y (Kim and others: interior point on the dual)."""
    n, k = y.shape
    dy = y[2:] - 2 * y[1:-1] + y[:-2]
    scale = np.maximum(lam, 1e-12)
    dy, z = dy / scale, np.zeros((n - 2, k))
    m1, m2 = np.ones_like(z), np.ones_like(z)
    t = np.full(k, 1e-6)
    f1, f2 = z - 1, -z - 1
    for _ in range(steps):
        gap = -(f1 * m1 + f2 * m2).sum(0)
        if (gap < 1e-7).all():
            break
        t = np.maximum(2 * (n - 2) * 2 / np.maximum(gap, 1e-12), t * 1.05)
        r = dy - _ddt(z) + (1 / t) / f1 - (1 / t) / f2
        dz = _solve_banded(-(m1 / f1 + m2 / f2), r)
        d1 = -(m1 + ((1 / t) + dz * m1) / f1)
        d2 = -(m2 + ((1 / t) - dz * m2) / f2)
        step = np.ones(k)
        for v, dv in ((m1, d1), (m2, d2)):
            q = np.where(dv < 0, -v / np.where(dv < 0, dv, -1), np.inf).min(0)
            step = np.minimum(step, 0.99 * q)
        old = z
        for _ in range(30):  # stay strictly inside the box
            f1, f2 = old + step * dz - 1, -(old + step * dz) - 1
            bad = (np.maximum(f1, f2) >= 0).any(0)
            if not bad.any():
                break
            step = np.where(bad, step * 0.5, step)
        z, m1, m2 = old + step * dz, m1 + step * d1, m2 + step * d2
    p = np.pad(z, ((2, 2), (0, 0)))
    return y - scale * (p[2:] - 2 * p[1:-1] + p[:-2])


def largest_penalty(y) -> np.ndarray:
    """Above this penalty the filtered line has no kink (per column)."""
    m = second_difference(len(y))
    return np.abs(solve(m @ m.T, m @ y, assume_a="pos")).max(0)


def l1_filter(d, window=260, parts=2, every=5):
    """Direction of the last straight piece; solved every fifth session on the last `window` days."""
    y = log_level(d).to_numpy()
    days = np.arange(window - 1, len(y), every)
    slope = pd.Series(np.nan, d.index)
    size = window // parts
    for i in range(0, len(days), 2000):
        part = days[i : i + 2000]
        x = y[part[None, :] - window + 1 + np.arange(window)[:, None]]
        x = x - x[0]
        lam = np.mean([largest_penalty(x[j * size : (j + 1) * size]) for j in range(parts)], axis=0)
        fit = l1_trend(x, lam)
        slope.iloc[part] = fit[-1] - fit[-2]
    return result(latch(slope > 0, slope < 0), slope.ffill())
