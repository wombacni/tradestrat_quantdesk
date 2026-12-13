"""Pairs trading: rolling-hedge-ratio spread with z-score bands.

For each pair (A, B):
1. hedge ratio beta = rolling OLS slope of log(A) on log(B)
2. spread = log(A) - beta * log(B)
3. z = (spread - rolling mean) / rolling std
4. trade only while an Engle-Granger cointegration test on the trailing window
   has p-value below the threshold (re-tested monthly)
5. enter at |z| > entry_z, exit at |z| < exit_z, stop at |z| > stop_z

Capital is split equally across pairs; each pair is dollar-weighted
1 : beta so that gross exposure per pair is 1 / n_pairs.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import coint

from .base import StrategyOutput, band_positions, count_trades, zscore


def tickers(params: dict) -> list[str]:
    return sorted({t for pair in params["pairs"] for t in pair})


def rolling_beta(y: pd.Series, x: pd.Series, window: int) -> pd.Series:
    return y.rolling(window).cov(x) / x.rolling(window).var()


def half_life(spread: pd.Series) -> float | None:
    s = spread.dropna()
    if len(s) < 30:
        return None
    lag = s.shift(1).iloc[1:]
    delta = s.diff().iloc[1:]
    lam = np.polyfit(lag.values, delta.values, 1)[0]
    return float(-np.log(2) / lam) if lam < 0 else None


def rolling_coint_pvalue(la: pd.Series, lb: pd.Series, window: int, every: int = 21) -> pd.Series:
    out = pd.Series(np.nan, index=la.index)
    for i in range(window, len(la), every):
        a, b = la.iloc[i - window:i + 1], lb.iloc[i - window:i + 1]
        if a.isna().any() or b.isna().any():
            continue
        try:
            out.iloc[i] = coint(a.values, b.values)[1]
        except Exception:
            continue
    return out.ffill()


def run(prices: pd.DataFrame, params: dict) -> StrategyOutput:
    pairs = [p for p in params["pairs"] if p[0] in prices and p[1] in prices]
    n = max(len(pairs), 1)
    weights = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
    rets = prices.pct_change(fill_method=None).fillna(0.0)
    pair_info = []

    for a, b in pairs:
        la, lb = np.log(prices[a]), np.log(prices[b])
        beta = rolling_beta(la, lb, params["hedge_lookback"])
        spread = la - beta * lb
        z = zscore(spread, params["z_lookback"])
        pval = rolling_coint_pvalue(la, lb, params["coint_lookback"])
        allowed = pval < params["coint_pvalue"]
        pos = band_positions(z, params["entry_z"], params["exit_z"], params.get("stop_z"),
                             params.get("max_hold_days"), allowed)

        gross = 1 + beta.abs()
        wa = (pos / gross / n).fillna(0.0)
        wb = (-pos * beta / gross / n).fillna(0.0)
        weights[a] += wa
        weights[b] += wb

        contrib = wa.shift(1).fillna(0) * rets[a] + wb.shift(1).fillna(0) * rets[b]
        last_z = z.dropna()
        pair_info.append({
            "pair": f"{a}/{b}",
            "a": a,
            "b": b,
            "beta": float(beta.dropna().iloc[-1]) if beta.notna().any() else None,
            "z": float(last_z.iloc[-1]) if len(last_z) else None,
            "coint_pvalue": float(pval.dropna().iloc[-1]) if pval.notna().any() else None,
            "half_life_days": half_life(spread.iloc[-params["coint_lookback"]:]),
            "position": int(pos.iloc[-1]),
            "trades": count_trades(pos),
            "pnl": float((1 + contrib).prod() - 1),
            "series": {"z": z, "position": pos, "pnl": (1 + contrib).cumprod()},
        })

    return StrategyOutput(
        weights=weights,
        extras={"kind": "pairs", "pairs": pair_info,
                "bands": {"entry": params["entry_z"], "exit": params["exit_z"],
                          "stop": params.get("stop_z")}},
    )
