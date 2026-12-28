# ruff: noqa: E501
"""Family 4: volatility as the early signal. No tool here ever holds more than the whole."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .common import ewma_vol, excess, high_low, latch, result


def _size(vol, start) -> pd.DataFrame:
    """Usual (median so far) over present volatility, at most 1."""
    usual = vol.expanding(start).median()
    w = (usual / vol).clip(upper=1.0).fillna(1.0)
    return result(w, vol / usual)


def vol_target(d, halflife=20, start=252):
    return _size(ewma_vol(excess(d), halflife=halflife), start)


def vol_inverse(d, n=21, start=252):
    return _size(excess(d).rolling(n).var().clip(lower=1e-8), start)


def semi_vol(d, halflife=20, start=252):
    return _size(ewma_vol(excess(d).clip(upper=0), halflife=halflife), start)


def yang_zhang(d, n) -> pd.Series:
    """Daily volatility from open, high, low and close (overnight, open to close, and range part)."""
    h, lo = high_low(d)
    c, o = np.log(d["close"]), np.log(d["open"].fillna(d["close"].shift(1)))
    h, lo = np.maximum(np.log(h), o), np.minimum(np.log(lo), o)
    night, day = o - c.shift(1), c - o
    rs = (h - o) * (h - c) + (lo - o) * (lo - c)
    k = 0.34 / (1.34 + (n + 1) / (n - 1))
    v = night.rolling(n).var() + k * day.rolling(n).var() + (1 - k) * rs.rolling(n).mean()
    return np.sqrt(v.clip(lower=1e-8))


def range_vol(d, n=21, start=252):
    vol = yang_zhang(d, n).where(d["high"].notna())
    return _size(vol, start)


def vol_shock(d, halflife=5, start=252, high=2.0, low=1.25, back=20, drop=10):
    """Fast-crash trigger: about a week's volatility at twice the usual while the index is falling."""
    c = d["close"]
    vol = ewma_vol(excess(d), halflife=halflife)
    ratio = vol / vol.expanding(start).median()
    out = (ratio >= high) & (c < c.shift(drop))
    calm = (ratio <= low) | (c > c.rolling(back).mean())
    return result(latch(calm & ~out, out), ratio)


def crash_on(d, params) -> pd.Series:
    """True while the fast-crash trigger is on (for the ensembles)."""
    return pd.Series(vol_shock(d, **params)["state"] < 0.5, d.index)
