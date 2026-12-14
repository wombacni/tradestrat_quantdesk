"""Cross-sectional signals on wide frames (dates x tickers) of adjusted closes.

Every function returns a frame of the same shape in which the value at date t uses data up to
and including t only (rolling windows and shifts looking back, never forward). Higher is
better for every signal, so they can be ranked and combined without sign gymnastics.
Lookbacks are in trading days: 252 ~ 12 months, 126 ~ 6, 63 ~ 3, 21 ~ 1.

References: Jegadeesh & Titman (1993) total_return; George & Hwang (2004) high_proximity;
Blitz, Huij & Martens (2011) residual_momentum; Da, Gurun & Warachka (2014) fip;
Barroso & Santa-Clara (2015) vol_adjusted.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def total_return(close: pd.DataFrame, lookback: int, skip: int = 0) -> pd.DataFrame:
    """Return from t-lookback to t-skip: ``close[t-skip] / close[t-lookback] - 1``.
    ``(252, 21)`` is the classic 12-1 month momentum."""
    if lookback <= skip:
        raise ValueError("lookback must exceed skip")
    return close.shift(skip) / close.shift(lookback) - 1.0


def high_proximity(close: pd.DataFrame, window: int = 252) -> pd.DataFrame:
    """``close / rolling max(close, window)``: 1.0 at a new high (George & Hwang 2004).
    NaN until a full window exists."""
    return close / close.rolling(window, min_periods=window).max()


def residual_momentum(close: pd.DataFrame, bench: pd.Series, lookback: int = 252,
                      skip: int = 21, beta_window: int = 252) -> pd.DataFrame:
    """Momentum of the part of the return the market does not explain (Blitz et al. 2011).

    Daily residual = r - beta_t * r_bench, with beta_t from the trailing ``beta_window`` days
    ending at t. The score is the sum of residuals over t-lookback+1 ... t-skip divided by
    their standard deviation over the same window (needs at least half a beta window of data).
    """
    r = close.pct_change(fill_method=None)
    m = bench.reindex(close.index).pct_change(fill_method=None)
    mp = max(20, beta_window // 2)
    beta = r.rolling(beta_window, min_periods=mp).cov(m).div(
        m.rolling(beta_window, min_periods=mp).var(), axis=0)
    resid = r - beta.mul(m, axis=0)
    n = lookback - skip
    num = resid.rolling(n, min_periods=int(n * 0.8)).sum()
    den = resid.rolling(n, min_periods=int(n * 0.8)).std()
    score = (num / den.replace(0.0, np.nan)).shift(skip)
    return score


def fip(close: pd.DataFrame, lookback: int = 252, skip: int = 21) -> pd.DataFrame:
    """Frog-in-the-pan continuity (Da, Gurun & Warachka 2014), higher = more continuous.

    The paper's information discreteness is ID = sign(PRET) * (share of negative days - share of
    positive days) over the formation window, low ID = a smooth path. This returns -ID, so a
    smooth winner scores high. Only meaningful among stocks with PRET > 0 (a smooth loser also
    scores high): combine with ``total_return`` or mask on it.
    """
    r = close.pct_change(fill_method=None)
    n = lookback - skip
    mp = int(n * 0.8)
    pos = (r > 0).astype(float).where(r.notna()).rolling(n, min_periods=mp).mean().shift(skip)
    neg = (r < 0).astype(float).where(r.notna()).rolling(n, min_periods=mp).mean().shift(skip)
    sign = np.sign(total_return(close, lookback, skip))
    return -(sign * (neg - pos))


def vol_adjusted(close: pd.DataFrame, lookback: int, skip: int = 0,
                 vol_window: int = 63) -> pd.DataFrame:
    """Momentum per unit of risk: ``total_return(lookback, skip)`` divided by the annualised
    standard deviation of daily returns over the trailing ``vol_window`` days (to t)."""
    vol = close.pct_change(fill_method=None).rolling(
        vol_window, min_periods=int(vol_window * 0.8)).std() * np.sqrt(TRADING_DAYS)
    return total_return(close, lookback, skip) / vol.replace(0.0, np.nan)


def rank_pct(score: pd.DataFrame, mask: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional percentile (0..1, 1 = best) within ``mask`` each day; NaN outside it."""
    m = mask.reindex(index=score.index, columns=score.columns).fillna(False).astype(bool)
    return score.where(m).rank(axis=1, pct=True)


def _zscore(score: pd.DataFrame, mask: pd.DataFrame | None) -> pd.DataFrame:
    s = score if mask is None else score.where(
        mask.reindex(index=score.index, columns=score.columns).fillna(False).astype(bool))
    mu = s.mean(axis=1)
    sd = s.std(axis=1).replace(0.0, np.nan)
    return s.sub(mu, axis=0).div(sd, axis=0)


def composite(scores: dict, weights: dict | None = None,
              mask: pd.DataFrame | None = None) -> pd.DataFrame:
    """Weighted mean of the cross-sectional z-scores of several signals (within ``mask``).
    A name scores only where every signal is available that day."""
    if not scores:
        raise ValueError("no scores")
    w = {k: 1.0 for k in scores} if weights is None else {k: float(weights[k]) for k in scores}
    z = {k: _zscore(v, mask) for k, v in scores.items()}
    first = next(iter(z.values()))
    num = pd.DataFrame(0.0, index=first.index, columns=first.columns)
    ok = pd.DataFrame(True, index=first.index, columns=first.columns)
    for k, v in z.items():
        v = v.reindex(index=first.index, columns=first.columns)
        num = num + w[k] * v.fillna(0.0)
        ok &= v.notna()
    return (num / sum(w.values())).where(ok)
