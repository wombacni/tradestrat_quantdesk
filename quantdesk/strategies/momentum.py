"""Momentum: cross-sectional (relative strength) and time-series (trend).

cross_sectional
    Each month-end, rank the universe by return over ``lookback`` days, skipping
    the most recent ``skip`` days. Hold the ``top_n`` winners equally weighted.
    With ``absolute_filter`` a winner whose own momentum is negative is replaced
    by cash (dual momentum).

time_series
    Each month-end, go long assets with positive trailing return and (unless
    ``long_only``) short those with negative return. Each sleeve is sized to
    ``vol_target`` using trailing realised volatility; gross is capped at
    ``max_leverage``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .base import StrategyOutput, hold_between, month_end_dates


def tickers(params: dict) -> list[str]:
    return list(params["universe"])


def _scores(prices: pd.DataFrame, lookback: int, skip: int) -> pd.DataFrame:
    return prices.shift(skip) / prices.shift(lookback) - 1


def run(prices: pd.DataFrame, params: dict) -> StrategyOutput:
    uni = [t for t in params["universe"] if t in prices]
    px = prices[uni]
    scores = _scores(px, params["lookback"], params.get("skip", 0))
    rebal = month_end_dates(px.index)
    signals: dict[pd.Timestamp, pd.Series] = {}
    history = []

    if params["mode"] == "cross_sectional":
        top_n = params["top_n"]
        for d in rebal:
            s = scores.loc[d].dropna()
            if len(s) < top_n:
                continue
            winners = s.sort_values(ascending=False).head(top_n)
            if params.get("absolute_filter"):
                winners = winners[winners > 0]
            w = pd.Series(1.0 / top_n, index=winners.index)
            signals[d] = w
            history.append({"date": d.strftime("%Y-%m-%d"), "holdings": list(w.index)})
    elif params["mode"] == "time_series":
        vol = px.pct_change(fill_method=None).rolling(params["vol_lookback"]).std() * np.sqrt(252)
        for d in rebal:
            s = scores.loc[d].dropna()
            v = vol.loc[d].reindex(s.index)
            ok = v.notna() & (v > 0)
            s, v = s[ok], v[ok]
            if s.empty:
                continue
            sign = np.sign(s)
            if params.get("long_only"):
                sign = sign.clip(lower=0)
            w = sign * (params["vol_target"] / v) / len(uni)
            gross = w.abs().sum()
            cap = params.get("max_leverage", 1.0)
            if gross > cap:
                w *= cap / gross
            signals[d] = w
            history.append({"date": d.strftime("%Y-%m-%d"),
                            "holdings": [f"{'+' if x > 0 else '-'}{t}"
                                         for t, x in w.items() if abs(x) > 1e-9]})
    else:
        raise ValueError(f"unknown momentum mode {params['mode']!r}")

    weights = hold_between(signals, px.index, uni).reindex(columns=prices.columns).fillna(0.0)
    last = scores.dropna(how="all").iloc[-1].dropna().sort_values(ascending=False)
    last_w = weights.iloc[-1]
    ranking = [{"ticker": t, "score": float(v), "weight": float(last_w.get(t, 0.0))}
               for t, v in last.items()]
    return StrategyOutput(
        weights=weights,
        extras={"kind": "momentum", "mode": params["mode"], "ranking": ranking,
                "rebalances": history[-24:]},
    )
