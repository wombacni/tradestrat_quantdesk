# ruff: noqa: E501
"""Family 3: channels, bands around an average, and measures of a trend's strength."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .common import (
    efficiency_ratio,
    ema,
    fir,
    high_low,
    latch,
    log_level,
    result,
    true_range,
    wilder,
)


def donchian(d, enter=55, leave=20):
    c = d["close"]
    up, low = c.rolling(enter).max(), c.rolling(leave).min()
    return result(latch(c >= up, c <= low), (c - low) / (up - low).replace(0, np.nan))


def _channel_stop(c, n) -> np.ndarray:
    """In at an n-day high; out under a stop at the middle of the channel that never falls."""
    v = c.to_numpy()
    hi, lo = c.rolling(n).max().to_numpy(), c.rolling(n).min().to_numpy()
    s, cur, stop = np.ones(len(v)), 1.0, -np.inf
    for i, x in enumerate(v):
        if np.isnan(hi[i]):
            continue
        mid = (hi[i] + lo[i]) / 2
        if cur:
            if x < stop:
                cur = 0.0
            else:
                stop = max(stop, mid)
        elif x >= hi[i]:
            cur, stop = 1.0, mid
        s[i] = cur
    return s


def donchian_ens(d, lengths=(5, 10, 20, 30, 60, 90, 150, 250, 360)):
    m = np.mean([_channel_stop(d["close"], int(n)) for n in lengths], axis=0)
    s = pd.Series(m, d.index)
    return result(s, s)


def keltner(d, n=20, atr=10, width=2.0):
    c = d["close"]
    mid, r = ema(c, n), wilder(true_range(d), atr)
    return result(latch(c > mid + width * r, c < mid - width * r), (c - mid) / r)


def bollinger(d, n=20, width=2.0):
    c = d["close"]
    mid, sd = c.rolling(n).mean(), c.rolling(n).std()
    return result(latch(c > mid + width * sd, c < mid - width * sd), (c - mid) / sd)


def supertrend(d, atr=10, width=3.0):
    h, lo = high_low(d)
    c = d["close"].to_numpy()
    mid, r = ((h + lo) / 2).to_numpy(), wilder(true_range(d), atr).to_numpy()
    up, down = mid + width * r, mid - width * r
    s, cur = np.ones(len(c)), 1.0
    top, floor = up[0], down[0]
    for i in range(1, len(c)):
        top = up[i] if (up[i] < top or c[i - 1] > top) else top
        floor = down[i] if (down[i] > floor or c[i - 1] < floor) else floor
        if cur and c[i] < floor:
            cur, top = 0.0, up[i]
        elif not cur and c[i] > top:
            cur, floor = 1.0, down[i]
        s[i] = cur
    return result(pd.Series(s, d.index))


def slope_stat(x, n) -> pd.Series:
    """t-statistic of the least-squares slope of x on time over n days."""
    i = np.arange(n) - (n - 1) / 2
    sxx = float((i**2).sum())
    b = fir(x, i / sxx)
    syy = x.rolling(n).var() * (n - 1)
    rest = ((syy - b**2 * sxx).clip(lower=1e-12) / (n - 2)) ** 0.5
    return b / rest * sxx**0.5


def slope_t(d, n=252, t=2.0):
    s = slope_stat(log_level(d), n)
    return result(latch(s > t, s < -t), s)


def efficiency(d, n=63, er=0.3):
    """Out in a clean fall (net move down, efficiency over the line), back when that is over."""
    e, m = efficiency_ratio(d["close"], n), log_level(d).diff(n)
    down = (m < 0) & (e >= er)
    return result(1.0 - down.astype(float), e * np.sign(m))


def directional(d, n):
    h, lo = high_low(d)
    up, down = h.diff().fillna(0.0), -lo.diff().fillna(0.0)
    plus = up.where((up > down) & (up > 0), 0.0)
    minus = down.where((down > up) & (down > 0), 0.0)
    r = wilder(true_range(d), n).replace(0, np.nan)
    p, m = 100 * wilder(plus, n) / r, 100 * wilder(minus, n) / r
    dx = (100 * (p - m).abs() / (p + m).replace(0, np.nan)).fillna(0.0)
    return p, m, wilder(dx, n)


def adx(d, n=14, level=25):
    p, m, a = directional(d, n)
    return result(latch(p > m, (m > p) & (a > level)), a / 100)
