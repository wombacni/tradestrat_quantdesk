"""Performance statistics. All inputs are daily simple returns."""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def drawdown(returns: pd.Series) -> pd.Series:
    eq = (1 + returns).cumprod()
    return eq / eq.cummax() - 1


def summary(returns: pd.Series, weights: pd.DataFrame | None = None,
            turnover: pd.Series | None = None, benchmark: pd.Series | None = None) -> dict:
    r = returns.dropna()
    if r.empty:
        return {}
    years = len(r) / TRADING_DAYS
    total = float((1 + r).prod() - 1)
    cagr = float((1 + total) ** (1 / years) - 1) if years > 0 and total > -1 else float("nan")
    vol = float(r.std() * np.sqrt(TRADING_DAYS))
    sharpe = float(r.mean() / r.std() * np.sqrt(TRADING_DAYS)) if r.std() > 0 else 0.0
    # downside deviation with target 0: over all days, as in quantdesk/tearsheet.py
    downside = float(np.sqrt((r.clip(upper=0) ** 2).mean()) * np.sqrt(TRADING_DAYS))
    sortino = float(r.mean() * TRADING_DAYS / downside) if downside > 0 else 0.0
    dd = drawdown(r)
    mdd = float(dd.min())
    calmar = float(cagr / abs(mdd)) if mdd < 0 else 0.0
    active = r[r != 0]
    out = {
        "start": r.index[0].strftime("%Y-%m-%d"),
        "end": r.index[-1].strftime("%Y-%m-%d"),
        "total_return": total,
        "cagr": cagr,
        "vol": vol,
        "sharpe": sharpe,
        "sortino": sortino,
        "max_drawdown": mdd,
        "calmar": calmar,
        "hit_rate": float((active > 0).mean()) if len(active) else 0.0,
        "best_day": float(r.max()),
        "worst_day": float(r.min()),
        "last_1m": float((1 + r.iloc[-21:]).prod() - 1),
        "ytd": float((1 + r[r.index.year == r.index[-1].year]).prod() - 1),
    }
    if weights is not None:
        gross = weights.abs().sum(axis=1)
        out["avg_gross_exposure"] = float(gross.mean())
        out["time_in_market"] = float((gross > 1e-9).mean())
    if turnover is not None:
        out["annual_turnover"] = float(turnover.mean() * TRADING_DAYS)
    if benchmark is not None:
        b = benchmark.reindex(r.index).fillna(0)
        out["beta"] = float(np.cov(r, b)[0, 1] / b.var()) if b.var() > 0 else 0.0
        out["correlation"] = float(r.corr(b))
    return {k: (None if isinstance(v, float) and not np.isfinite(v) else v)
            for k, v in out.items()}


def monthly_returns(returns: pd.Series) -> list[dict]:
    m = (1 + returns).resample("ME").prod() - 1
    return [{"y": int(d.year), "m": int(d.month), "r": float(v)} for d, v in m.items()]


def rolling_sharpe(returns: pd.Series, window: int = 126) -> pd.Series:
    mu = returns.rolling(window).mean()
    sd = returns.rolling(window).std()
    return (mu / sd * np.sqrt(TRADING_DAYS)).replace([np.inf, -np.inf], np.nan)
