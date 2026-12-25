"""Made-up worlds: the sister map's panel (no effect of any kind) with open, high, low and
half-hour highs and lows, and three effects that can be planted.

``pattern``: every signal of a tight base earns this much extra over the five sessions after the
close of t+1. ``shape``: drift per week and standard deviation of a shape that the plain numbers
hold only in part: how far the path of the last ten closes sags below or bulges above the straight
line between its ends. ``balance``: the owner's hypothesis, drift per week and standard deviation
of the buyer and seller balance of the last ten sessions, only while a stock is in a range.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_x_rs_short_map import data as sister
from tests_x_rs_short_map import fake as base

from . import data, patterns, targets

K = data.K


def make(seed: int, stocks: int = 300, start="2016-01-04", end="2021-12-31",
         pattern: float = 0.0, shape: float = 0.0, balance: float = 0.0,
         minutes: bool = True) -> dict:
    g = base.make(seed, stocks=stocks, start=start, end=end, minutes=minutes)
    rng = np.random.default_rng([seed, 2])
    names = [c for c in g["prices"].columns if c != sister.MARKET]
    days, extra = g["prices"].index, g["extra"]
    close = g["prices"][names].to_numpy()
    factor = np.ones(close.shape)
    if shape:
        factor = np.exp(shape_path(close, shape))
    close = close * factor
    ret = np.diff(np.log(close), axis=0, prepend=np.log(close[:1]))
    sigma = np.nanstd(ret, axis=0)
    calm = pd.DataFrame(np.abs(ret)).rolling(10, min_periods=1).mean().to_numpy()
    open_ = np.exp(np.log(close) - ret * rng.uniform(0.3, 1, close.shape)
                   + rng.normal(0, 0.2, close.shape) * sigma)
    wide = 0.5 * calm + 0.3 * sigma
    high = np.maximum(open_, close) * np.exp(np.abs(rng.normal(0, 1, close.shape)) * wide)
    low = np.minimum(open_, close) * np.exp(-np.abs(rng.normal(0, 1, close.shape)) * wide)
    dollars = extra["dollars"].to_numpy()
    if pattern:
        b = data.Bars(days, open_, high, low, close, np.nan_to_num(dollars / close), close)
        hit = patterns.cooled(patterns.base(b))
        push = np.zeros(close.shape)
        for k in range(2, 7):
            push[k:] += hit[:-k] * pattern / 5
        more = np.exp(np.cumsum(push, axis=0))
        factor, close = factor * more, close * more
        open_, high, low = (x * more for x in (open_, high, low))
    if minutes:
        m = g["minutes"]
        jump = np.abs(np.diff(m["hp"], axis=2))
        far, near = (0.3 * jump * np.abs(rng.normal(0, 1, jump.shape)) for _ in range(2))
        m["hh"] = np.maximum(m["hp"][:, :, 1:], m["hp"][:, :, :-1]) + far
        m["hl"] = np.minimum(m["hp"][:, :, 1:], m["hp"][:, :, :-1]) - near
    if balance:
        b = data.Bars(days, open_, high, low, close, np.nan_to_num(dollars / close),
                      extra["raw"].to_numpy())
        b = data.with_half_hours(b, names, g["minutes"])
        inside = targets.in_range(b).length > 0
        z = patterns.roll(targets.balance(b)["up_down"], 10, "mean")
        z = np.where(inside & np.isfinite(z), z, np.nan)
        z = z - np.nanmean(z, axis=1, keepdims=True)
        z = np.nan_to_num(z / np.nanstd(z, axis=1, keepdims=True))
        push = np.zeros(close.shape)
        for k in range(2, 7):
            push[k:] += z[:-k] * balance / 5 / np.sqrt(5)
        more = np.exp(np.cumsum(push, axis=0))
        factor, close = factor * more, close * more
        open_, high, low = (x * more for x in (open_, high, low))
    prices = pd.DataFrame(close, index=days, columns=names).rename_axis("date")
    step = prices.pct_change(fill_method=None).to_numpy()
    with np.errstate(invalid="ignore"):
        prices[sister.MARKET] = 100 * np.cumprod(1 + np.nan_to_num(np.nanmean(step, axis=1)))
    extra["raw"] = extra["raw"] * factor
    for k, x in (("open", open_), ("high", high), ("low", low)):
        extra[k] = pd.DataFrame(x, index=days, columns=names).rename_axis("date")
    if minutes:
        for k in ("hp", "hh", "hl"):
            m[k] = (m[k] * factor[:, :, None]).astype(np.float32)
    return {"prices": prices, "rf": g["rf"], "extra": extra, "minutes": g["minutes"]}


def shape_path(close: np.ndarray, size: float) -> np.ndarray:
    """Log of the cumulative factor that plants ``size`` a week per standard deviation of the
    ten-session bulge; the bulge is measured on the changed path."""
    log, n = np.log(close), len(close)
    add, total = np.zeros((n + 7, close.shape[1])), np.zeros(close.shape)
    line = np.linspace(0, 1, 10)[:, None]
    for d in range(1, n):
        total[d] = total[d - 1] + add[d]
        if d < 10:
            continue
        x = log[d - 9: d + 1] + total[d - 9: d + 1]
        bulge = (x - (x[:1] * (1 - line) + x[-1:] * line)).mean(axis=0)
        noise = np.diff(x, axis=0).std(axis=0)
        z = np.clip(np.divide(bulge, noise, out=np.full(bulge.shape, np.nan), where=noise > 0),
                    -3, 3)
        z = np.nan_to_num((z - np.nanmean(z)) / np.nanstd(z))
        add[d + 2: d + 7] += z * size / 5 / np.sqrt(5)      # overlapping weeks add up
    return total


def make_large(seed: int, stocks: int = 120) -> tuple[pd.DataFrame, dict]:
    """A small pre-training set: prices and tables as ``data.fetch_large`` returns them."""
    g = make(seed, stocks, "2012-01-02", "2016-12-30", minutes=False)
    prices = g["prices"].drop(columns=sister.MARKET)
    e = g["extra"]
    shares = (e["dollars"] / prices).fillna(0.0)
    return prices, {k: e[k] for k in ("open", "high", "low")} | {
        "volume": shares, "close_raw": e["raw"], "member": prices.notna()}
