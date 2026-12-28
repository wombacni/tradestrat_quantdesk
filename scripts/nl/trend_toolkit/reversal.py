# ruff: noqa: E501
"""Families 8 and 9: distance from the high, and warnings of a turn (thin evidence, tested all the same)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .averages import ema_cross
from .common import efficiency_ratio, ewma_vol, excess, latch, result, rsi


def filter_rule(d, down=0.10, up=0.10):
    v = d["close"].to_numpy()
    s, cur, ext = np.ones(len(v)), 1.0, v[0]
    for i, x in enumerate(v):
        if cur:
            ext = max(ext, x)
            if x <= ext * (1 - down):
                cur, ext = 0.0, x
        else:
            ext = min(ext, x)
            if x >= ext * (1 + up):
                cur, ext = 1.0, x
        s[i] = cur
    return result(pd.Series(s, d.index), d["close"] / d["close"].cummax())


def nearness(d, n=252) -> pd.Series:
    return d["close"] / d["close"].rolling(n, min_periods=1).max()


def high52(d, n=252, out=0.90, back=0.95):
    x = nearness(d, n)
    return result(latch(x >= back, x < out), x)


def grossman_zhou(d, n=252, limit=0.25):
    x = nearness(d, n)
    return result((1 - (1 - x) / limit).clip(0, 1), x)


def divergence(d, n=14, look=63, gap=5.0, apart=10, hold=21):
    """Bearish divergence: new high of the quarter, RSI well under its value at the high before."""
    c = d["close"].to_numpy()
    s = rsi(d["close"], n).to_numpy()
    top = d["close"].rolling(look).max().to_numpy()
    warn = np.zeros(len(c), bool)
    highs = []  # (day, close, RSI) of the peak days so far
    for i in range(len(c)):
        if np.isnan(top[i]) or c[i] < top[i]:
            continue
        old = [h for h in highs if apart <= i - h[0] <= look]
        if old:
            p = max(old, key=lambda h: h[1])
            warn[i] = c[i] > p[1] and s[i] < p[2] - gap
        highs = [h for h in highs if i - h[0] <= look] + [(i, c[i], s[i])]
    out = pd.Series(warn, d.index).rolling(hold, min_periods=1).max() > 0
    return result(1.0 - out.astype(float), pd.Series(s, d.index) / 100)


def parabolic(d, n=126, z=2.5, near=20, back=50, hold=63):
    """After an unusually steep rise the first close under the short mean sells."""
    c, r = d["close"], excess(d)
    speed = r.rolling(n).sum() / (ewma_vol(r, span=252) * n**0.5)
    armed = (speed > z).astype(float).rolling(hold, min_periods=1).max() > 0
    out = (armed & (c < c.rolling(near).mean())).to_numpy()
    up = (c > c.rolling(back).mean()).to_numpy()
    s, cur, since = np.ones(len(c)), 1.0, 0
    for i in range(len(c)):
        if cur and out[i]:
            cur, since = 0.0, i
        elif not cur and (i - since >= hold or (up[i] and not out[i])):
            cur = 1.0
        s[i] = cur
    return result(pd.Series(s, c.index), speed)


def range_bands(d, n=63, er=0.2, bands=20, width=2.0):
    c = d["close"]
    e = efficiency_ratio(c, n)
    mid, sd = c.rolling(bands).mean(), c.rolling(bands).std()
    flat = e < er
    return result(latch((c <= mid) | ~flat, flat & (c > mid + width * sd)), e)


def climax(d, fast=20, slow=100, band=0.005, z=2.5, drop=2.0, look=63, hold=42):
    """ema_cross with an early way back after a day of very large volume on a hard fall."""
    base = ema_cross(d, fast, slow, band)["state"]
    v = np.log(d["volume"]).ffill(limit=5)
    big = (v - v.rolling(look).mean().shift(1)) / v.rolling(look).std().shift(1) > z
    r = excess(d)
    hard = r < -drop * ewma_vol(r, span=look).shift(1)
    after = (big & hard).astype(float).rolling(hold, min_periods=1).max() > 0
    return result(np.maximum(base, after.astype(float)), after.astype(float))
