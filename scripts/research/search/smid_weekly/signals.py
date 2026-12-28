# ruff: noqa: E501
"""Scores of the stock rules (plan in the area file). Every table: row t uses data to the close of t."""

from __future__ import annotations

import numpy as np
import pandas as pd
from lib import Data, lag, roll


def past(d: Data, n: int, skip: int = 0) -> np.ndarray:
    """Return over n sessions ending ``skip`` sessions ago."""
    with np.errstate(all="ignore"):
        x = lag(d.close, skip) / lag(d.level, n + skip) - 1 if skip else d.close / lag(d.level, n) - 1
    return x


def top(score: np.ndarray, ok: np.ndarray, share: float = 0.2):
    """pick(t): equal weights on the best ``share`` of the eligible stocks with a score."""
    def pick(t):
        w = np.zeros(score.shape[1])
        c = np.flatnonzero(ok[t] & np.isfinite(score[t]))
        if len(c) >= 20:
            # ties by a fixed shuffle, not by the alphabet
            o = np.lexsort((np.random.default_rng(t).random(len(c)), -score[t, c]))
            w[c[o[: max(1, round(len(c) * share))]]] = 1.0
        return w
    return pick


def flagged(mask: np.ndarray):
    return lambda t: mask[t].astype(float)


def by_industry(x: np.ndarray, use: np.ndarray, ind: np.ndarray, least: int, k: int) -> np.ndarray:
    """day x industry mean of x over the stocks in ``use``."""
    out = np.full((len(x), k), np.nan)
    good = use & np.isfinite(x) & (ind >= 0)
    for t in range(len(x)):
        c = np.flatnonzero(good[t])
        if len(c):
            n = np.bincount(ind[t, c], minlength=k)
            s = np.bincount(ind[t, c], weights=x[t, c], minlength=k)
            out[t] = np.where(n >= least, s / np.maximum(n, 1), np.nan)
    return out


def spread_out(table: np.ndarray, ind: np.ndarray) -> np.ndarray:
    out = np.take_along_axis(table, np.maximum(ind, 0).astype(int), axis=1)
    return np.where(ind >= 0, out, np.nan)


def large(d: Data) -> np.ndarray:
    """Russell 1000 members outside the small and mid lists' traded universe: upper half by volume."""
    r = d.m1000 & d.good
    v = np.where(r, d.dv, np.nan)
    mid = np.nanmedian(v, axis=1, keepdims=True)
    return r & (d.dv >= mid)


def residuals(d: Data) -> np.ndarray:
    """Daily return left after the universe and the own industry, betas from the 252 days before
    the month (updated every 21 days, always on earlier data)."""
    r = d.raw
    k = len(d.inds)
    im = spread_out(by_industry(r, np.vstack([np.zeros((1, r.shape[1]), bool), d.ok[:-1]]), d.ind, 5, k), d.ind)
    mk = np.broadcast_to(d.eq[:, None], r.shape)
    im = np.where(np.isfinite(im), im, mk) - mk                 # industry less market
    out = np.full(r.shape, np.nan)
    for a in range(126, len(r), 21):
        s = slice(max(1, a - 252), a)
        y, m, q = r[s], d.eq[s][:, None], im[s]
        f = np.isfinite(y) & np.isfinite(q)
        n = f.sum(0)
        y0, m0, q0 = np.where(f, y, 0), np.where(f, m, 0), np.where(f, q, 0)
        my, mm, mq = y0.sum(0) / n.clip(1), m0.sum(0) / n.clip(1), q0.sum(0) / n.clip(1)
        cm = (m0 * m0).sum(0) - n * mm ** 2
        cq = (q0 * q0).sum(0) - n * mq ** 2
        cx = (m0 * q0).sum(0) - n * mm * mq
        ym = (y0 * m0).sum(0) - n * my * mm
        yq = (y0 * q0).sum(0) - n * my * mq
        det = cm * cq - cx ** 2
        with np.errstate(all="ignore"):
            b1 = np.where(det > 1e-12, (ym * cq - yq * cx) / det, ym / cm)
            b2 = np.where(det > 1e-12, (yq * cm - ym * cx) / det, 0.0)
        b1, b2 = np.where(n >= 100, b1, np.nan), np.where(n >= 100, b2, np.nan)
        e = slice(a, min(a + 21, len(r)))
        out[e] = r[e] - b1 * d.eq[e][:, None] - b2 * im[e]
    return out


def beta(d: Data, n: int = 252, least: int = 120) -> np.ndarray:
    m = pd.Series(d.eq)
    x = pd.DataFrame(d.raw)
    mx = x.mul(m, axis=0)
    a = mx.rolling(n, min_periods=least).mean() - x.rolling(n, min_periods=least).mean().mul(
        m.rolling(n, min_periods=least).mean(), axis=0)
    return a.div(m.rolling(n, min_periods=least).var(ddof=0), axis=0).to_numpy()


def worst_days(d: Data, days: int = 63, worst: int = 10):
    """Per day t: mean stock return on the ``worst`` market days of the window, the market's mean
    on them, and the same for the other days."""
    n, w = d.raw.shape
    a, b = np.full((n, w), np.nan), np.full((n, w), np.nan)
    ma, mb = np.full(n, np.nan), np.full(n, np.nan)
    for t in range(days, n):
        s = np.arange(t - days + 1, t + 1)
        o = np.argsort(d.eq[s])
        x, y = s[o[:worst]], s[o[worst:]]
        rx, ry = d.raw[x], d.raw[y]
        full = np.isfinite(rx).sum(0) >= worst - 1
        with np.errstate(all="ignore"):
            a[t] = np.where(full, np.nansum(rx, 0) / np.isfinite(rx).sum(0), np.nan)
            b[t] = np.where(full, np.nansum(ry, 0) / np.isfinite(ry).sum(0), np.nan)
        ma[t], mb[t] = d.eq[x].mean(), d.eq[y].mean()
    return a, b, ma, mb


def vol(d: Data, n: int = 252, least: int = 120) -> np.ndarray:
    return roll(d.raw, n, "std", least)
