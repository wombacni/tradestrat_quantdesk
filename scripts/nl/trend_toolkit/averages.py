# ruff: noqa: E501
"""Family 1: moving averages, crossings, adaptive and lag-corrected averages."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .common import efficiency_ratio, ema, latch, log_level, result, wma


def _cross(a, b, band=0.0) -> pd.DataFrame:
    gap = a / b - 1
    return result(latch(gap > band, gap < -band), gap)


def ten_month(d, months=10):
    """Level against the mean of itself and the month ends before (the desk's 10-month rule)."""
    c = d["close"]
    m = c.index.to_period("M")
    end = np.append(m[1:] != m[:-1], False)  # the last day of the data never counts as a month end
    prev = c.where(end).dropna().rolling(months - 1).sum().reindex(c.index).ffill().shift(1)
    out = (c < (prev + c) / months) & prev.notna()
    return result(1.0 - out.astype(float), c * months / (prev + c) - 1)


def sma_200(d, n=200, band=0.01):
    return _cross(d["close"], d["close"].rolling(n).mean(), band)


def sma_cross(d, fast=50, slow=200, band=0.0):
    c = d["close"]
    return _cross(c.rolling(fast).mean(), c.rolling(slow).mean(), band)


def ema_cross(d, fast=20, slow=100, band=0.005):
    return _cross(ema(d["close"], fast), ema(d["close"], slow), band)


def macd(d, fast=12, slow=26, signal=9):
    x = log_level(d)
    line = ema(x, fast) - ema(x, slow)
    s = ema(line, signal)
    return result(latch(line > s, line < s), line - s)


def kama_line(x, n, fast, slow) -> pd.Series:
    er = efficiency_ratio(np.exp(x), n).fillna(0.0)
    a, b = 2 / (fast + 1), 2 / (slow + 1)
    k = ((er * (a - b) + b) ** 2).to_numpy()
    v, y = x.to_numpy(), np.empty(len(x))
    y[0] = v[0]
    for i in range(1, len(v)):
        y[i] = y[i - 1] + k[i] * (v[i] - y[i - 1])
    return pd.Series(y, x.index)


def kama(d, n=10, fast=2, slow=30, filter=1.0):
    """Kaufman: turns when the adaptive average has moved off its extreme by `filter` deviations."""
    k = kama_line(log_level(d), n, fast, slow)
    f = (filter * k.diff().rolling(20).std()).fillna(np.inf).to_numpy()
    v, s = k.to_numpy(), np.ones(len(k))
    cur, ext = 1.0, v[0]
    for i, x in enumerate(v):
        if cur:
            ext = max(ext, x)
            if x < ext - f[i]:
                cur, ext = 0.0, x
        else:
            ext = min(ext, x)
            if x > ext + f[i]:
                cur, ext = 1.0, x
        s[i] = cur
    return result(pd.Series(s, k.index), efficiency_ratio(d["close"], n))


def vidya(d, n=50, m=9, band=0.01):
    """Chande: exponential mean whose speed follows the size of his momentum oscillator."""
    c = d["close"]
    x = c.diff().fillna(0.0)
    up, down = x.clip(lower=0).rolling(m).sum(), -x.clip(upper=0).rolling(m).sum()
    k = (2 / (n + 1) * ((up - down) / (up + down).replace(0, np.nan)).abs()).fillna(0.0).to_numpy()
    v, y = c.to_numpy(), np.empty(len(c))
    y[0] = v[0]
    for i in range(1, len(v)):
        y[i] = y[i - 1] + k[i] * (v[i] - y[i - 1])
    return _cross(c, pd.Series(y, c.index), band)


def frama(d, n=16, band=0.01):
    """Ehlers: speed from the fractal dimension of the last n closes."""
    c, h = d["close"], n // 2
    hi, lo = c.rolling(h).max(), c.rolling(h).min()
    n1, n2 = (hi - lo) / h, (hi.shift(h) - lo.shift(h)) / h
    n3 = (c.rolling(2 * h).max() - c.rolling(2 * h).min()) / (2 * h)
    ok = (n1 > 0) & (n2 > 0) & (n3 > 0)
    dim = (np.log(n1 + n2) - np.log(n3)).where(ok) / np.log(2)
    a = np.exp(-4.6 * (dim - 1)).clip(0.01, 1).fillna(0.01).to_numpy()
    v, y = c.to_numpy(), np.empty(len(c))
    y[0] = v[0]
    for i in range(1, len(v)):
        y[i] = y[i - 1] + a[i] * (v[i] - y[i - 1])
    return _cross(c, pd.Series(y, c.index), band)


def hma(d, n=55):
    x = log_level(d)
    h = wma(2 * wma(x, max(n // 2, 1)) - wma(x, n), max(int(round(n**0.5)), 1))
    g = h.diff()
    return result(latch(g > 0, g < 0), g)


def zlema(d, fast=20, slow=100, band=0.005):
    """Exponential mean of the price plus its own change over half the length (cancels the lag)."""

    def line(n):
        lag = (n - 1) // 2
        c = d["close"]
        return ema(2 * c - c.shift(lag).fillna(c), n)

    return _cross(line(fast), line(slow), band)
