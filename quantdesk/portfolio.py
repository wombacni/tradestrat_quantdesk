"""A book of strategies: combine daily return streams of finished research records.

Pure functions on daily return frames (no store, no network); the research script
``scripts/research_portfolio.py`` feeds them. Design in ``config/research/portfolio.yaml``.

Contract (same as the backtest engine): weights are decided on the close of a month-end day t
from data up to and including t; the rebalancing trade is charged on t+1 and the new weights
earn from t+1. Between month ends the weights drift with the components' returns. A component
is *absent* (NaN in the return matrix, weight 0) on days it is not out of sample; this is not
a zero return. Nothing here looks at a return after the date a weight is decided.

    R = component_matrix({"a": ret_a, "b": ret_b}, {"a": oos_a, "b": oos_b})
    targets = target_weights(R, "inverse_vol")
    book = run_book(R, targets, cost_bp=5.0)        # book["ret"], book["weights"], ...
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252


# ------------------------------------------------------------------ building blocks
def component_matrix(rets: dict[str, pd.Series], oos: dict[str, pd.Series]) -> pd.DataFrame:
    """Union-calendar return matrix. A component is NaN (absent) before its first out-of-sample
    day and on any day its oos flag is 0; on a union date where it has no row but is in sample
    (its own holidays) its return is 0 (flat)."""
    idx = pd.DatetimeIndex(sorted(set().union(*[s.index for s in rets.values()])))
    cols = {}
    for k, r in rets.items():
        flag = oos[k].reindex(r.index).fillna(0).astype(int) == 1
        if not flag.any():
            cols[k] = pd.Series(np.nan, index=idx)
            continue
        first = flag[flag].index[0]
        s = r.where(flag).reindex(idx)
        s[idx < first] = np.nan
        # in sample but no own row (holiday of its calendar): flat
        s[(idx >= first) & ~idx.isin(r.index)] = 0.0
        cols[k] = s
    return pd.DataFrame(cols, index=idx)


def month_ends(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Last date of each calendar month present in ``index``."""
    s = pd.Series(index, index=index)
    return pd.DatetimeIndex(s.groupby([index.year, index.month]).max().to_numpy())


def trailing_vol(R: pd.DataFrame, window: int = TRADING_DAYS, min_obs: int = 126) -> pd.DataFrame:
    """Daily-return standard deviation over the trailing ``window`` rows of each column's own
    available returns, using data up to and including each row; NaN until ``min_obs`` returns
    exist. Absent days (NaN) are skipped, not counted."""
    return R.rolling(window, min_periods=min_obs).std()


def target_weights(
    R: pd.DataFrame,
    scheme: str,
    members: list[str] | None = None,
    window: int = TRADING_DAYS,
    min_obs: int = 126,
) -> pd.DataFrame:
    """Month-end target weights, one row per decision date, columns of ``R``.

    ``scheme``: ``equal`` (1/n among available members) or ``inverse_vol`` (proportional to
    1 / trailing volatility). Available = a return exists on that day and the trailing window
    holds at least ``min_obs`` returns. Weights sum to 1 over the available members (all zero
    when none is available); members outside ``members`` get 0.
    """
    if scheme not in ("equal", "inverse_vol"):
        raise ValueError(f"unknown scheme {scheme!r}")
    cols = list(R.columns) if members is None else list(members)
    vol = trailing_vol(R, window, min_obs)
    dates = month_ends(R.index)
    out = pd.DataFrame(0.0, index=dates, columns=R.columns)
    for d in dates:
        avail = [c for c in cols if pd.notna(R.at[d, c]) and pd.notna(vol.at[d, c])]
        if not avail:
            continue
        if scheme == "equal":
            w = pd.Series(1.0 / len(avail), index=avail)
        else:
            inv = 1.0 / vol.loc[d, avail].clip(lower=1e-8)
            w = inv / inv.sum()
        out.loc[d, avail] = w.to_numpy()
    return out


def run_book(R: pd.DataFrame, targets: pd.DataFrame, cost_bp: float = 5.0) -> dict:
    """Run monthly-rebalanced weights over the return matrix.

    Returns ``ret`` (net of rebalancing cost), ``ret_gross``, ``cost``, ``turnover`` (sum of
    absolute weight changes at each rebalance, on the day it is charged), ``weights`` (held
    during each day, i.e. start-of-day after any rebalance) and ``active`` (the book holds
    something). ``targets`` rows apply from the day after their date.
    """
    dates = R.index
    X = R.fillna(0.0).to_numpy(dtype=float)
    n, k = X.shape
    tgt = targets.reindex(columns=R.columns).fillna(0.0)
    decide = {d: tgt.loc[d].to_numpy(dtype=float) for d in tgt.index if d in set(dates)}
    w = np.zeros(k)
    pending = None
    W = np.zeros((n, k))
    gross = np.zeros(n)
    cost = np.zeros(n)
    turn = np.zeros(n)
    for t in range(n):
        if pending is not None:
            turn[t] = np.abs(pending - w).sum()
            cost[t] = turn[t] * cost_bp / 1e4
            w = pending
            pending = None
        W[t] = w
        r = float(w @ X[t])
        gross[t] = r
        if w.sum() > 0 and 1 + r > 0:
            w = w * (1 + X[t]) / (1 + r)
        d = dates[t]
        if d in decide:
            pending = decide[d]
    ret = gross - cost
    wdf = pd.DataFrame(W, index=dates, columns=R.columns)
    return {
        "ret": pd.Series(ret, index=dates, name="ret"),
        "ret_gross": pd.Series(gross, index=dates, name="ret_gross"),
        "cost": pd.Series(cost, index=dates, name="cost"),
        "turnover": pd.Series(turn, index=dates, name="turnover"),
        "weights": wdf,
        "active": pd.Series(W.sum(axis=1) > 0, index=dates, name="active"),
    }


def risk_contributions(weights: pd.DataFrame, R: pd.DataFrame, ret_gross: pd.Series) -> pd.Series:
    """Share of the book's return variance from each component: cov(w_i r_i, r_book) / var(r_book)
    over the days the book holds something (sums to 1). ``ret_gross`` is the book return before
    rebalancing cost, i.e. the sum of the weighted component returns."""
    act = weights.sum(axis=1) > 0
    contrib = (weights * R.fillna(0.0)).loc[act]
    rb = ret_gross.loc[act]
    v = rb.var()
    if not v > 0:
        return pd.Series(np.nan, index=weights.columns)
    return contrib.apply(lambda c: c.cov(rb)) / v


# --------------------------------------------------------------- volatility matching
def leverage_path(
    book_ret: pd.Series,
    active: pd.Series,
    target_ret: pd.Series,
    cap: float = 2.0,
    window: int = TRADING_DAYS,
    min_obs: int = 126,
) -> pd.Series:
    """Leverage L = clip(target_vol / book_vol, 0, cap), decided on month-end closes from the
    trailing ``window`` days of the book (active days only) and of ``target_ret`` (for example
    SPY), applied from the next day. NaN until the book has ``min_obs`` active days."""
    br = book_ret.where(active)
    bvol = br.rolling(window, min_periods=min_obs).std()
    tvol = target_ret.reindex(br.index).fillna(0.0).rolling(window, min_periods=min_obs).std()
    L = pd.Series(np.nan, index=br.index)
    cur = np.nan
    ends = set(month_ends(br.index))
    for i, d in enumerate(br.index):
        L.iloc[i] = cur
        if d in ends and pd.notna(bvol.iloc[i]) and bvol.iloc[i] > 0 and pd.notna(tvol.iloc[i]):
            cur = float(np.clip(tvol.iloc[i] / bvol.iloc[i], 0.0, cap))
    return L


def apply_leverage(
    book_ret: pd.Series,
    L: pd.Series,
    rate_pct: pd.Series,
    spread: float = 0.005,
    cost_bp: float = 5.0,
) -> pd.Series:
    """Levered return: ``L * book_ret`` plus financing. Borrowed amount ``max(L - 1, 0)`` pays
    the T-bill rate (``rate_pct``, % a year, forward-filled) plus ``spread`` a year; where
    ``L < 1`` the rest earns the T-bill rate. Days count 252 a year. ``cost_bp`` per unit of
    leverage changed. NaN where ``L`` is NaN."""
    rate = rate_pct.reindex(book_ret.index.union(rate_pct.index)).ffill().reindex(book_ret.index)
    rate = rate.bfill().fillna(0.0) / 100.0
    borrow = (L - 1.0).clip(lower=0.0)
    lend = (1.0 - L).clip(lower=0.0)
    fin = -borrow * (rate + spread) / TRADING_DAYS + lend * rate / TRADING_DAYS
    dL = L.diff().abs()
    dL.iloc[0] = np.nan
    first = L.first_valid_index()
    if first is not None:
        dL.loc[first] = abs(L.loc[first])
    cost = dL.fillna(0.0) * cost_bp / 1e4
    return (L * book_ret + fin - cost).where(L.notna())


def monthly_rebalanced(a: pd.Series, b: pd.Series, w_a: float = 0.6) -> pd.Series:
    """Two-asset portfolio (for example 60/40 SPY/IEF) rebalanced to ``w_a`` at each month end,
    drifting in between, no costs. ``a`` and ``b`` are daily returns on the same index."""
    idx = a.index
    ends = set(month_ends(idx))
    wa = w_a
    out = np.zeros(len(idx))
    for i, d in enumerate(idx):
        ra, rb = float(a.iloc[i]), float(b.reindex(idx).iloc[i])
        r = wa * ra + (1 - wa) * rb
        out[i] = r
        wa = wa * (1 + ra) / (1 + r)
        if d in ends:
            wa = w_a
    return pd.Series(out, index=idx)


# ------------------------------------------------------------------------- statistics
def perf(ret: pd.Series) -> dict:
    """Sharpe (raw, no risk-free), CAGR, volatility, max drawdown of a daily return series."""
    r = ret.dropna()
    if len(r) < 2 or r.std() == 0:
        return {"sharpe": None, "cagr": None, "vol": None, "max_dd": None, "n_days": len(r)}
    eq = (1 + r).cumprod()
    years = len(r) / TRADING_DAYS
    return {
        "sharpe": float(r.mean() / r.std() * np.sqrt(TRADING_DAYS)),
        "cagr": float(eq.iloc[-1] ** (1 / years) - 1),
        "vol": float(r.std() * np.sqrt(TRADING_DAYS)),
        "max_dd": float((eq / eq.cummax() - 1).min()),
        "n_days": int(len(r)),
    }


def alpha_beta(ret: pd.Series, bench: pd.Series) -> dict:
    """OLS of ``ret`` on ``bench`` (daily): annualised alpha, beta, alpha t, correlation."""
    d = pd.concat([ret, bench], axis=1, keys=["r", "b"]).dropna()
    if len(d) < 30 or d["b"].var() == 0:
        return {"alpha_ann": None, "beta": None, "alpha_t": None, "corr": None}
    b = d["b"]
    beta = float(d["r"].cov(b) / b.var())
    a = float(d["r"].mean() - beta * b.mean())
    resid = d["r"] - a - beta * b
    se = float(np.sqrt(resid.var(ddof=2) / len(d) * (1 + b.mean() ** 2 / b.var())))
    return {
        "alpha_ann": a * TRADING_DAYS,
        "beta": beta,
        "alpha_t": a / se if se > 0 else None,
        "corr": float(d["r"].corr(b)),
    }
