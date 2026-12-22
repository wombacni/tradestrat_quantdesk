"""Shared risk measures on daily data: pure functions, no I/O, no look-ahead.

Used by the sector radar (:mod:`quantdesk.radar`) and meant for the later risk layer of the
strategies.

Conventions

- Inputs are a ``pandas.Series`` (one instrument) or a ``DataFrame`` (dates x tickers); the result
  has the same type and index. Where a second input is a market or sector series, a Series is
  applied to every column of a DataFrame.
- The value at row t uses rows up to and including t only.
- ``window`` counts rows (sessions). Missing values inside a window are skipped, never filled; the
  result is NaN when fewer than ``min_obs`` observations are there (default: the full window).
- Volatilities and deviations are per day (not annualised).
- Prices must be split-adjusted, otherwise a split looks like a jump.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TINY = 1e-12                  # relative size below which a variance counts as zero


def _frame(x) -> pd.DataFrame:
    return x.to_frame("_") if isinstance(x, pd.Series) else x


def _like(out: pd.DataFrame, template):
    """Give the result the type (and name) of the input."""
    if isinstance(template, pd.Series):
        return out.iloc[:, 0].rename(template.name)
    return out


def _pair(y, x) -> tuple[pd.DataFrame, pd.DataFrame]:
    """y as a frame and x broadcast to the same columns and index."""
    yf = _frame(y)
    if isinstance(x, pd.Series):
        xs = x.reindex(yf.index)
        xf = pd.DataFrame(np.repeat(xs.to_numpy(float)[:, None], yf.shape[1], axis=1),
                          index=yf.index, columns=yf.columns)
    else:
        xf = x.reindex(index=yf.index, columns=yf.columns)
    return yf.astype(float), xf.astype(float)


def _min(window: int, min_obs: int | None) -> int:
    return window if min_obs is None else min_obs


# ------------------------------------------------------------------------- returns
def log_returns(close):
    """``ln(p_t / p_{t-1})``. NaN when either price is missing or not positive."""
    c = close.where(close > 0)
    return np.log(c / c.shift(1))


def period_return(close, h: int):
    """Simple return over ``h`` sessions, ``p_t / p_{t-h} - 1``."""
    c = close.where(close > 0)
    return c / c.shift(h) - 1


# ------------------------------------------------------------------------- volatility
def realised_vol(returns, window: int, min_obs: int | None = None):
    """Standard deviation (ddof 1) of the daily returns in the window."""
    return returns.rolling(window, min_periods=_min(window, min_obs)).std()


def ewma_vol(returns, lam: float = 0.94, seed_window: int = 20):
    """RiskMetrics EWMA daily volatility, identical to :func:`quantdesk.market.ewma_sigma`.

    Per column, on the non-missing returns: ``v = var(r_1..r_seed)`` (ddof 1), then from return
    number ``seed_window + 1`` on ``v_t = lam * v_{t-1} + (1 - lam) * r_t^2``; the result is
    ``sqrt(v_t)``. NaN for the first ``seed_window`` returns.
    """
    frame = _frame(returns)
    out = {}
    for col in frame.columns:
        r = frame[col].dropna()
        if len(r) < seed_window + 1:
            out[col] = pd.Series(np.nan, index=frame.index)
            continue
        x = r.iloc[seed_window - 1:] ** 2
        x.iloc[0] = float(r.iloc[:seed_window].var())
        v = np.sqrt(x.ewm(alpha=1 - lam, adjust=False).mean())
        v.iloc[0] = np.nan
        out[col] = v.reindex(frame.index)
    return _like(pd.DataFrame(out, index=frame.index, columns=frame.columns), returns)


def downside_deviation(returns, window: int, min_obs: int | None = None, target: float = 0.0):
    """``sqrt(mean(min(r - target, 0)^2))`` over all observations in the window."""
    short = (returns - target).clip(upper=0) ** 2
    return np.sqrt(short.rolling(window, min_periods=_min(window, min_obs)).mean())


def percentile_in_window(values, window: int, min_obs: int | None = None):
    """Share of the values in the last ``window`` rows (the current one included) that are
    less than or equal to the current value. NaN where the current value is missing."""
    out = values.rolling(window, min_periods=_min(window, min_obs)).rank(method="max", pct=True)
    return out.where(values.notna())


def true_range(high, low, close):
    """``max(high - low, |high - close_{t-1}|, |low - close_{t-1}|)``. NaN without the previous
    close (first row, or the row after a gap)."""
    prev = close.shift(1)
    a = high - low
    b = (high - prev).abs()
    c = (low - prev).abs()
    out = a.where(~(b > a), b)
    out = out.where(~(c > out), c)
    return out.where(a.notna() & b.notna() & c.notna())


def atr_pct(high, low, close, window: int = 14, min_obs: int | None = None):
    """Average daily range as a fraction of price: ``mean(TR_t / close_{t-1})`` over the window,
    with TR the :func:`true_range` of adjusted OHLC."""
    ratio = true_range(high, low, close) / close.shift(1)
    return ratio.rolling(window, min_periods=_min(window, min_obs)).mean()


# ------------------------------------------------------------------------- market model
def rolling_beta(y, x, window: int, min_obs: int | None = None):
    """Trailing regression ``y = a + beta * x + e`` on the pairs where both exist.

    Returns ``(beta, residual_vol)``: ``beta = cov(x, y) / var(x)`` and ``residual_vol =
    sqrt(sum(e^2) / (n - 2))`` (ddof 2, one for the intercept, one for the slope). NaN with fewer
    than ``min_obs`` pairs (at least 3) or when x does not vary.
    """
    yf, xf = _pair(y, x)
    both = yf.notna() & xf.notna()
    ym, xm = yf.where(both).fillna(0.0), xf.where(both).fillna(0.0)

    def total(a):
        return a.rolling(window, min_periods=1).sum()

    n = total(both.astype(float))
    n_ = n.where(n > 0)
    sx, sy = total(xm), total(ym)
    rxx, ryy, rxy = total(xm * xm), total(ym * ym), total(xm * ym)
    sxx = rxx - sx * sx / n_
    syy = ryy - sy * sy / n_
    sxy = rxy - sx * sy / n_
    ok = (n >= max(_min(window, min_obs), 3)) & (sxx > TINY * rxx)
    beta = (sxy / sxx.where(ok)).where(ok)
    sse = (syy - beta * sxy).clip(lower=0)
    sse = sse.where(~(sse <= TINY * syy), 0.0)          # a perfect fit is exactly zero
    resid = np.sqrt(sse / (n - 2).where(n > 2)).where(ok)
    return _like(beta, y), _like(resid, y)


def excess_move(y, x, h: int, window: int = 252, min_obs: int | None = None):
    """The part of y's last ``h`` sessions that x does not explain: ``(own, z)``.

    With y, x daily log returns and ``gap = sum_h y - beta * sum_h x``: ``own = exp(gap) - 1`` (as
    a simple return) and ``z = gap / (s * sqrt(h))``. Beta and residual volatility s come from
    :func:`rolling_beta` over the window that **ends before the horizon starts** (shifted by
    ``h``), so a large move cannot hide itself. NaN unless all ``h`` returns of both exist; z is
    also NaN when s is not positive.
    """
    yf, xf = _pair(y, x)
    beta, resid = rolling_beta(yf, xf, window, min_obs)
    b, s = beta.shift(h), resid.shift(h)
    gap = yf.rolling(h, min_periods=h).sum() - b * xf.rolling(h, min_periods=h).sum()
    z = gap / (s * np.sqrt(h)).where(s > 0)
    return _like(np.expm1(gap), y), _like(z, y)


def excess_z(y, x, h: int, window: int = 252, min_obs: int | None = None):
    """How unusual the last ``h`` sessions of y were against x, in units of y's own noise: the
    ``z`` of :func:`excess_move`."""
    return excess_move(y, x, h, window, min_obs)[1]


# ------------------------------------------------------------------------- price path
def drawdown_now(close, window: int, min_obs: int | None = None):
    """``p_t / max(p over the window) - 1`` (zero or negative)."""
    high = close.rolling(window, min_periods=_min(window, min_obs)).max()
    return (close / high - 1).where(close.notna())


def max_drawdown(close, window: int, min_obs: int | None = None):
    """Deepest fall from a peak inside the window: ``min over s <= u of p_u / p_s - 1`` with s and
    u among the last ``window`` rows (zero or negative)."""
    frame = _frame(close)
    values = frame.to_numpy(float)
    need = _min(window, min_obs)
    have = frame.notna().rolling(window, min_periods=1).sum().to_numpy()
    out = np.full(values.shape, np.nan)
    for t in range(len(values)):
        seg = values[max(0, t - window + 1): t + 1]
        peak = np.fmax.accumulate(seg, axis=0)
        ratio = np.where(np.isfinite(seg / peak), seg / peak, 1.0)
        out[t] = ratio.min(axis=0) - 1
    out = np.where(have >= need, out, np.nan)
    return _like(pd.DataFrame(out, index=frame.index, columns=frame.columns), close)


def range_position(close, window: int, min_obs: int | None = None):
    """``(p_t - low) / (high - low)`` of the closes in the window: 0 at the low, 1 at the high.
    NaN when high equals low."""
    roll = close.rolling(window, min_periods=_min(window, min_obs))
    lo, hi = roll.min(), roll.max()
    return (close - lo) / (hi - lo).where(hi > lo)


def distance_to_ma(close, window: int, min_obs: int | None = None):
    """``p_t / mean(p over the window) - 1``."""
    ma = close.rolling(window, min_periods=_min(window, min_obs)).mean()
    return close / ma - 1


def distance_to_ma_atr(close, atr_fraction, window: int, min_obs: int | None = None):
    """Distance to the moving average in average daily ranges:
    ``(p_t - ma_t) / (atr_fraction_t * p_t)`` with :func:`atr_pct` as ``atr_fraction``."""
    ma = close.rolling(window, min_periods=_min(window, min_obs)).mean()
    unit = atr_fraction * close
    return (close - ma) / unit.where(unit > 0)


# ------------------------------------------------------------------------- loss, volume
def historical_var(returns, window: int, level: float = 0.95, min_obs: int | None = None):
    """Historical one-day value at risk: minus the ``1 - level`` quantile (linear interpolation)
    of the returns in the window, as a positive number (0 if even that quantile is a gain)."""
    q = returns.rolling(window, min_periods=_min(window, min_obs)).quantile(1 - level)
    return (-q).clip(lower=0)


def relative_volume(volume, short: int = 5, long: int = 63, min_obs: int | None = None):
    """Mean volume of the last ``short`` rows over the mean of the ``long`` rows **before** those.
    ``min_obs`` applies to the long window; the short window needs more than half its rows."""
    recent = volume.rolling(short, min_periods=short // 2 + 1).mean()
    base = volume.rolling(long, min_periods=_min(long, min_obs)).mean().shift(short)
    return recent / base.where(base > 0)


def z_against_past(values, window: int, min_obs: int | None = None):
    """``(v_t - mean) / std`` with mean and std (ddof 1) of the previous ``window`` rows, the
    current one excluded. NaN when the past values do not vary."""
    past = values.shift(1).rolling(window, min_periods=_min(window, min_obs))
    mean, sd = past.mean(), past.std()
    return (values - mean) / sd.where(sd > TINY * mean.abs())
