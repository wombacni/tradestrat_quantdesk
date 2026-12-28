# ruff: noqa: E501
"""Shared pieces: the form of a tool, switches with a dead zone, smoothing, true ranges.

A tool takes the frame of data.frame (close, ret, rf, open, high, low, volume) and returns, for every day,
`state` (wanted share between 0 and 1) and `conf` (a probability or strength, where the method gives one).
Row t may use rows up to t only. Trading happens later: see execution.py.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def frame(close, ret=None, rf=0.0, high=None, low=None, open_=None, volume=None) -> pd.DataFrame:
    """A frame from plain numbers (tests, users of the library)."""
    c = pd.Series(close).astype(float)
    if not isinstance(c.index, pd.DatetimeIndex):
        c.index = pd.bdate_range("1990-01-01", periods=len(c))
    d = pd.DataFrame({"close": c})
    d["ret"] = c.pct_change().fillna(0.0) if ret is None else np.asarray(ret)
    d["rf"] = rf
    for name, x in (("open", open_), ("high", high), ("low", low), ("volume", volume)):
        d[name] = np.nan if x is None else np.asarray(x, float)
    return d


def result(state, conf=None) -> pd.DataFrame:
    out = pd.DataFrame({"state": state.astype(float)})
    out["conf"] = np.nan if conf is None else conf
    return out


def latch(back, out, start=1.0) -> pd.Series:
    """In since the last `back`, out since the last `out`; between the two the old state stays."""
    s = pd.Series(np.nan, back.index)
    s[out.to_numpy(bool)] = 0.0
    s[back.to_numpy(bool)] = 1.0
    return s.ffill().fillna(start)


def by_odds(p, out, back) -> pd.Series:
    """Out when the probability of a rising market falls under `out`, back when it reaches `back`."""
    return latch(p >= back, p < out)


def min_hold(state, n) -> pd.Series:
    """No second switch within n sessions of the last one (looked at again every day afterwards)."""
    x = state.to_numpy()
    held, last, cur = np.empty(len(x)), -(10**9), x[0]
    for i, v in enumerate(x):
        if v != cur and i - last >= n:
            cur, last = v, i
        held[i] = cur
    return pd.Series(held, state.index)


def ema(x, span) -> pd.Series:
    return x.ewm(span=span, adjust=False).mean()


def wma(x, n) -> pd.Series:
    w = np.arange(1, n + 1, dtype=float)
    return fir(x, w / w.sum())


def fir(x, w) -> pd.Series:
    """Sum of w[i] * x[t - len(w) + 1 + i]; missing until the window is full."""
    v = x.to_numpy(float)
    first = int(np.argmax(~np.isnan(v)))
    y = np.full(len(v), np.nan)
    if len(v) - first >= len(w):
        y[first + len(w) - 1 :] = np.convolve(v[first:], w[::-1], "valid")
    return pd.Series(y, x.index)


def log_level(d) -> pd.Series:
    return np.log(d["close"])


def excess(d) -> pd.Series:
    """Log return above cash, day by day."""
    return np.log1p(d["ret"]) - np.log1p(d["rf"])


def ewma_vol(r, halflife=None, span=None, floor=1e-4) -> pd.Series:
    """Daily volatility around zero from squared returns."""
    return np.sqrt((r**2).ewm(halflife=halflife, span=span, adjust=True).mean()).clip(lower=floor)


def scaled(d, vol) -> pd.Series:
    """Return above cash over YESTERDAY's volatility (at most eight of them either way)."""
    r = excess(d)
    s = ewma_vol(r, span=vol).shift(1).bfill(limit=1)
    return (r / s).clip(-8, 8).fillna(0.0)


def high_low(d) -> tuple[pd.Series, pd.Series]:
    """High and low, never inside the close; the close itself where a bar has none."""
    c = d["close"]
    return np.maximum(d["high"].fillna(c), c), np.minimum(d["low"].fillna(c), c)


def true_range(d) -> pd.Series:
    h, lo = high_low(d)
    p = d["close"].shift(1).fillna(d["close"])
    return np.maximum(h, p) - np.minimum(lo, p)


def wilder(x, n) -> pd.Series:
    return x.ewm(alpha=1 / n, adjust=False).mean()


def rsi(c, n) -> pd.Series:
    x = c.diff().fillna(0.0)
    up, down = wilder(x.clip(lower=0), n), wilder(-x.clip(upper=0), n)
    return 100 * up / (up + down).replace(0, np.nan)


def efficiency_ratio(c, n) -> pd.Series:
    """Net move over the sum of all moves: 1 for a straight line, near 0 for noise."""
    x = np.log(c)
    return x.diff(n).abs() / x.diff().abs().rolling(n).sum().replace(0, np.nan)
