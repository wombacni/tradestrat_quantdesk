"""ETF vs replicating basket ("tracking-error" stat-arb).

Idea: an ETF and a basket of its largest holdings should move together. When
the ETF temporarily runs ahead of (or lags) the basket, bet on convergence.

1. Every ``refit_every`` days, fit non-negative weights w so that
   r_ETF ~ sum_i w_i * r_i over the trailing ``fit_lookback`` days (NNLS).
   Using fitted weights instead of published holdings avoids look-ahead from
   today's holdings file and adapts to index rebalances.
2. The weights fitted at day t are only used from t+1 (out-of-sample).
3. residual_t = r_ETF,t - r_basket,t ; spread = cumulative residual
4. z-score of the spread drives a band strategy:
   z high  -> ETF rich  -> short ETF, long basket
   z low   -> ETF cheap -> long ETF, short basket
   Each side is half the book; the basket leg uses the fitted weights, so the
   trade is beta-matched.

On daily closes this captures slow statistical divergence, not the intraday
NAV-premium arbitrage done by authorised participants (see docs/STRATEGIES.md).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import nnls

from .base import StrategyOutput, band_positions, count_trades, zscore


def tickers(params: dict) -> list[str]:
    return [params["etf"], *params["constituents"]]


def fit_weights(y: np.ndarray, X: np.ndarray) -> tuple[np.ndarray, float]:
    w, _ = nnls(X, y)
    resid = y - X @ w
    ss_tot = ((y - y.mean()) ** 2).sum()
    r2 = 1 - (resid ** 2).sum() / ss_tot if ss_tot > 0 else 0.0
    return w, float(r2)


def run(prices: pd.DataFrame, params: dict) -> StrategyOutput:
    etf = params["etf"]
    cons = [c for c in params["constituents"] if c in prices and c != etf]
    rets = prices[[etf, *cons]].pct_change(fill_method=None)
    lb, every = params["fit_lookback"], params["refit_every"]

    fitted = pd.DataFrame(np.nan, index=rets.index, columns=cons)
    r2_hist = pd.Series(np.nan, index=rets.index)
    for i in range(lb, len(rets), every):
        window = rets.iloc[i - lb + 1:i + 1]
        usable = [c for c in cons if window[c].notna().all()]
        if not usable or window[etf].isna().any():
            continue
        w, r2 = fit_weights(window[etf].values, window[usable].values)
        row = pd.Series(0.0, index=cons)
        row[usable] = w
        fitted.iloc[i] = row.values
        r2_hist.iloc[i] = r2

    # weights decided at close t apply to returns from t+1 -> shift by one
    basket_w = fitted.ffill()
    applied = basket_w.shift(1)
    basket_ret = (applied * rets[cons].fillna(0)).sum(axis=1, min_count=1)
    basket_ret[applied.isna().all(axis=1)] = np.nan
    residual = rets[etf] - basket_ret
    spread = residual.cumsum()
    z = zscore(spread, params["z_lookback"])
    pos = band_positions(z, params["entry_z"], params["exit_z"], params.get("stop_z"),
                         params.get("max_hold_days"))

    weights = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
    weights[etf] = 0.5 * pos
    for c in cons:
        weights[c] = (-0.5 * pos * basket_w[c]).fillna(0.0)

    te = residual.rolling(63).std() * np.sqrt(252)
    last_w = basket_w.dropna(how="all").iloc[-1] if basket_w.notna().any().any() else None
    basket = ([{"ticker": t, "weight": float(v)} for t, v in
               last_w.sort_values(ascending=False).items() if v > 1e-4]
              if last_w is not None else [])
    return StrategyOutput(
        weights=weights,
        extras={
            "kind": "etf_tracking",
            "etf": etf,
            "basket": basket,
            "basket_weight_sum": float(last_w.sum()) if last_w is not None else None,
            "fit_r2": float(r2_hist.dropna().iloc[-1]) if r2_hist.notna().any() else None,
            "tracking_error": float(te.dropna().iloc[-1]) if te.notna().any() else None,
            "z": float(z.dropna().iloc[-1]) if z.notna().any() else None,
            "position": int(pos.iloc[-1]),
            "trades": count_trades(pos),
            "bands": {"entry": params["entry_z"], "exit": params["exit_z"]},
            "series": {"z": z, "position": pos, "tracking_error": te,
                       "etf": (1 + rets[etf].fillna(0)).cumprod(),
                       "basket": (1 + basket_ret.fillna(0)).cumprod()},
        },
    )
