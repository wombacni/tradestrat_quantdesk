"""What trading costs: the half-spread read from the bars, its checks, market impact, and the
waiting order with partial fills.

The archive has no quotes. A bar says what takers who bought and takers who sold paid on average;
half of the gap between the two, over the close, is the estimate. Everything is a fraction (0.001 is
10 bp). The value charged at a fill uses bars that ended before it.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .settings import CONFIG

HS, WAIT, ORDER = CONFIG["half_spread"], CONFIG["waiting"], CONFIG["order"]


# ---------------------------------------------------------------------------- the estimate
def bar_gap(volume, quote, buy_base, buy_quote, close) -> np.ndarray:
    """Half of (average price paid by buyers minus that got by sellers) over the close, per bar.
    NaN where only one side traded."""
    with np.errstate(invalid="ignore", divide="ignore"):
        bought = buy_quote / buy_base
        sold = (quote - buy_quote) / (volume - buy_base)
        out = (bought - sold) / 2 / close
    both = (buy_base > 0) & (volume - buy_base > 1e-9 * np.maximum(volume, 1e-30))
    return np.where(both & np.isfinite(out), out, np.nan)


def price_step(prices: np.ndarray) -> float:
    """The smallest difference between two prices seen (open, high, low, close of a day)."""
    p = np.unique(prices[np.isfinite(prices)])
    if len(p) < 2:
        return 0.0
    d = np.diff(p)
    d = d[d > 1e-7 * p[-1]]
    return float(d.min()) if len(d) else 0.0


def abdi_ranaldo(high, low, close) -> np.ndarray:
    """Half-spread by Abdi and Ranaldo (2017), per bar: from the close and the mid-ranges of the bar
    and the next. Row t needs bar t+1, so a caller dates it by t+1. Negative products count as 0."""
    with np.errstate(invalid="ignore", divide="ignore"):
        c, eta = np.log(close), (np.log(high) + np.log(low)) / 2
        s2 = 4 * (c[:-1] - eta[:-1]) * (c[:-1] - eta[1:])
    return np.sqrt(np.maximum(s2, 0.0)) / 2


def abdi_ranaldo_mean(high, low, close) -> float:
    """The monthly form of the paper: the root of the mean product (cut at zero), halved."""
    with np.errstate(invalid="ignore", divide="ignore"):
        c, eta = np.log(close), (np.log(high) + np.log(low)) / 2
        s2 = 4 * (c[:-1] - eta[:-1]) * (c[:-1] - eta[1:])
    m = np.nanmean(s2) if np.isfinite(s2).any() else 0.0
    return float(np.sqrt(max(m, 0.0)) / 2)


def corwin_schultz(high, low) -> float:
    """Half-spread by Corwin and Schultz (2012), mean over pairs of bars, negatives as zero."""
    with np.errstate(invalid="ignore", divide="ignore"):
        h, lo = np.log(high), np.log(low)
        beta = (h[:-1] - lo[:-1]) ** 2 + (h[1:] - lo[1:]) ** 2
        gamma = (np.maximum(h[:-1], h[1:]) - np.minimum(lo[:-1], lo[1:])) ** 2
    k = 3 - 2 * np.sqrt(2)
    alpha = (np.sqrt(2 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
    s = 2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha))
    return float(np.nanmean(np.maximum(s, 0.0)) / 2) if np.isfinite(s).any() else 0.0


def day_value(gap: np.ndarray, o, h, lo, c, high_low: bool = HS["use_high_low"]) -> float:
    """One coin, one day of 5-minute bars: the day's half-spread with its floors."""
    est = np.nanmedian(gap) if np.isfinite(gap).any() else 0.0
    if high_low:
        est = max(est, abdi_ranaldo_mean(h, lo, c))
    last = c[np.isfinite(c)]
    step = price_step(np.concatenate([o, h, lo, c])) / 2 / last[-1] if len(last) else 0.0
    return max(float(est), step, HS["floor_bps"] / 1e4)


def day_values(gap, o, h, lo, c, per: int = 288, high_low: bool = HS["use_high_low"]) -> np.ndarray:
    """Per UTC day of one coin (5-minute tables from 00:00); NaN on days without a trade."""
    out = np.full(len(c) // per, np.nan)
    for d in range(len(out)):
        s = slice(d * per, (d + 1) * per)
        if np.isfinite(c[s]).any():
            out[d] = day_value(gap[s], o[s], h[s], lo[s], c[s], high_low)
    return out


def charged(daily: np.ndarray, recent: np.ndarray, day: np.ndarray) -> np.ndarray:
    """The larger of the median of the last 30 ended days and the value of the last 12 ended bars.
    ``daily``: day x coin. ``recent``: signal rows x coin. ``day``: last ended day of each row. NaN
    where neither is known: the floor alone is no estimate, and such a coin is not eligible."""
    med = pd.DataFrame(daily).rolling(HS["days"], min_periods=1).median().to_numpy()
    out = np.where(day[:, None] >= 0, med[np.maximum(day, 0)], np.nan)
    known = np.fmax(out, recent)
    return np.maximum(known, HS["floor_bps"] / 1e4).astype(np.float32)        # NaN stays NaN


def last_bars(gap: np.ndarray, n: int = HS["last_bars"]) -> np.ndarray:
    """Median of the last n bars of every column, NaN bars left out."""
    return pd.DataFrame(gap).rolling(n, min_periods=1).median().to_numpy(np.float32)


# ------------------------------------------------------------------- made-up bars, known spread
def ticks_day(rng: np.random.Generator, half: float, vol_day: float = 0.05, bars: int = 288,
              trades: int = 60, chase: float = 0.5, run: float = 20.0) -> dict:
    """5-minute bars built from single trades around a middle price with a known half-spread.
    Orders come in runs of about ``run`` trades of one side, and ``chase`` is the share of the
    price variance that moves with them: buyers cluster while the price rises, sellers while it
    falls, which bends the estimate."""
    n = bars * trades
    lean = np.zeros(n)
    shock, keep = rng.normal(0, 1, n), np.exp(-1 / run)
    for i in range(1, n):
        lean[i] = keep * lean[i - 1] + np.sqrt(1 - keep**2) * shock[i]
    own = rng.standard_t(4, n) / np.sqrt(2)
    # a run moves the price while it lasts: variance over a bar, not over a trade, is what counts
    push = lean / np.sqrt((1 + keep) / (1 - keep))
    step = (np.sqrt(1 - chase) * own + np.sqrt(chase) * push) * vol_day / np.sqrt(n)
    mid = 100 * np.exp(np.cumsum(step))
    buyer = rng.random(n) < 0.5 + 0.35 * np.tanh(lean)
    price = mid * (1 + np.where(buyer, half, -half))
    size = np.exp(rng.normal(0, 1, n))
    p, q, b = (x.reshape(bars, trades) for x in (price, size, buyer))
    return {"open": p[:, 0], "high": p.max(1), "low": p.min(1), "close": p[:, -1],
            "volume": q.sum(1), "quote": (p * q).sum(1), "buy_base": (q * b).sum(1),
            "buy_quote": (p * q * b).sum(1)}


def spread_check(seed: int = 1, days: int = 10, vol_day: float = 0.05, chase: float = 0.5,
                 high_low: bool = False, trades: int = 60) -> pd.DataFrame:
    """The plan's test: known half-spreads against the estimate (median of the days)."""
    rng = np.random.default_rng(seed)
    out = []
    for bps in HS["known_bps"]:
        got = []
        for _ in range(days):
            t = ticks_day(rng, bps / 1e4, vol_day, trades=trades, chase=chase)
            g = bar_gap(t["volume"], t["quote"], t["buy_base"], t["buy_quote"], t["close"])
            got.append(day_value(g, t["open"], t["high"], t["low"], t["close"], high_low))
        out.append({"half_spread_bps": bps, "estimate_bps": float(np.median(got)) * 1e4})
    f = pd.DataFrame(out)
    f["factor"] = f["estimate_bps"] / f["half_spread_bps"]
    k = HS["factor_allowed"]
    f["inside"] = (f["factor"] <= k) & (f["factor"] >= 1 / k)
    return f


# --------------------------------------------------------------------------- larger orders
def impact(order_usd, median_volume, day_volatility) -> np.ndarray:
    """The square-root rule: daily volatility times the root of the order's share of the volume."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return ORDER["impact_factor"] * day_volatility * np.sqrt(order_usd / median_volume)


# ------------------------------------------------------------------------ the waiting order
def waiting_fill(limit: float, usd: float, low: np.ndarray, sold: np.ndarray, step: float,
                 bars: int) -> tuple[float, int]:
    """(share of a buy order filled, bar of the last part). ``low``, ``sold`` (dollar volume sold
    by takers): 5-minute bars from the moment the order rests. The first bar never fills. A bar
    fills only if it traded below the limit by the larger of one price step and 1 bp, and then at
    most a tenth of what sellers sold in it."""
    need = max(step, WAIT["below_bps"] / 1e4 * limit)
    got, last = 0.0, -1
    for k in range(1, min(bars, len(low))):
        if np.isfinite(low[k]) and low[k] <= limit - need:
            part = min(WAIT["take"] * sold[k], usd - got)
            if part > 0:
                got, last = got + part, k
            if got >= usd * (1 - 1e-9):
                break
    return got / usd, last
