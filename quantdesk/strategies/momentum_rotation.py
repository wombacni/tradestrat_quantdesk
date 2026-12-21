"""Cross-sectional momentum rotation: hold the N best-ranked members of a universe, with risk rules.

RESEARCH ONLY. Not registered in ``quantdesk/strategies/__init__.py`` or ``config/strategies.yaml``;
the research runner is ``scripts/research_momentum_rotation.py`` and its parameters live in
``config/research/momentum_rotation.yaml``. Results: ``docs/STRATEGIES.md`` (section 2b).

Contract (the engine's): everything decided at the close of day t uses data up to and including t;
the weights chosen then earn day t+1. ``rotation_weights`` is a pure function of its inputs and
returns TARGET weights on the days a trade is decided (NaN on all other days: the book drifts with
prices, nothing is traded). ``simulate`` earns the returns, lets weights drift, charges costs on the
real trades (target minus drifted weight) and pays the T-bill rate on idle cash.

Rules, in the order they act at a decision day t:
1. Eligible = members of the universe on t with a score on t.
2. Rank by score (higher is better), hold the top N. With ``buffer`` b > 1 a name already held stays
   while it ranks within the top ``b * N`` (cuts turnover); the rest of the slots go to the best
   ranked names not held.
3. Weights: equal, or proportional to 1 / trailing volatility.
4. Absolute momentum (dual momentum): a selected asset whose own return over ``abs_lookback``
   does not beat the T-bill return over the same window is replaced by the ``defensive``
   asset (or cash).
5. Trend filter: the benchmark's close above its ``trend`` day average, checked every day;
   below it the whole book is in T-bills. Re-entry buys the model's current holdings.
6. Volatility targeting (Barroso & Santa-Clara 2015): the book is scaled by
   ``target / realised volatility`` of the model portfolio over ``vol_window`` days, capped at
   ``vol_cap`` (1.0: no leverage), updated at each rebalance.

Execution lag (``params["lag"]``, default 0). With ``lag=1`` every input of the decision (score,
membership, volatility, absolute-momentum test, trend state, volatility scale) is the row of the
trading day before the decision day: the decision is made on data through the close of t-1 and the
trade is filled at the close of t (the day's order must be in by 15:50 ET, so the day-t close is
not usable). The schedule is unchanged (the last trading day of the month); the book earns from
t+1 as before. ``lag=0`` is the same-close contract and is not implementable for these rules.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

TRADING_DAYS = 252

REFERENCES = [
    "Jegadeesh & Titman (1993), Returns to buying winners and selling losers, J. Finance",
    "George & Hwang (2004), The 52-week high and momentum investing, J. Finance",
    "Blitz, Huij & Martens (2011), Residual momentum, J. Empirical Finance",
    "Da, Gurun & Warachka (2014), Frog in the pan, Review of Financial Studies",
    "Barroso & Santa-Clara (2015), Momentum has its moments, J. Financial Economics",
    "Daniel & Moskowitz (2016), Momentum crashes, J. Financial Economics",
    "Moskowitz & Grinblatt (1999), Do industries explain momentum?, J. Finance",
    "Antonacci (2014), Dual Momentum Investing, McGraw-Hill",
]


# --------------------------------------------------------------------------- schedule
def rebalance_dates(index: pd.DatetimeIndex, freq: str = "monthly") -> pd.DatetimeIndex:
    """Decision days: the last trading day of each month, or of every second ISO week."""
    idx = pd.DatetimeIndex(index)
    s = pd.Series(idx, index=idx)
    if freq == "monthly":
        return pd.DatetimeIndex(s.groupby([idx.year, idx.month]).max().to_numpy())
    if freq == "biweekly":
        iso = idx.isocalendar()
        g = s.groupby([iso["year"].to_numpy(), iso["week"].to_numpy()]).max()
        weeks = np.array([w for _, w in g.index])
        return pd.DatetimeIndex(g.to_numpy()[weeks % 2 == 0])
    raise ValueError(f"unknown rebalance frequency {freq!r}")


def select_holdings(scores: pd.Series, prev, n: int, buffer: float = 1.0) -> list[str]:
    """Top ``n`` by score; a previously held name stays while it ranks within ``buffer * n``."""
    ranked = scores.dropna().sort_values(ascending=False, kind="mergesort")
    if len(ranked) == 0:
        return []
    names = list(ranked.index)
    if buffer <= 1.0 or not prev:
        return names[:n]
    band = set(names[:int(round(n * buffer))])
    keep = [t for t in names if t in band and t in set(prev)][:n]
    fill = [t for t in names if t not in set(keep)][:n - len(keep)]
    return keep + fill


def trend_on(bench: pd.Series, window: int | None) -> pd.Series:
    """True where the benchmark closes above its ``window``-day average (no history: False)."""
    if not window:
        return pd.Series(True, index=bench.index)
    return (bench > bench.rolling(window, min_periods=window).mean()).fillna(False)


def vol_scale(base_w: pd.DataFrame, rets: pd.DataFrame, target: float, window: int,
              cap: float = 1.0) -> pd.Series:
    """``min(cap, target / realised volatility)`` of the model portfolio (the base weights held
    every day, no costs), with data up to and including t. No history yet: ``cap``."""
    model = (base_w.shift(1) * rets).sum(axis=1)
    sig = model.rolling(window, min_periods=max(20, window // 2)).std() * np.sqrt(TRADING_DAYS)
    return (target / sig.replace(0.0, np.nan)).clip(upper=cap).fillna(cap)


def tbill_daily(rates: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """Daily T-bill return from the annual rate (percent) known at the previous close, money-market
    convention (actual days / 360)."""
    idx = pd.DatetimeIndex(index)
    r = rates.reindex(idx.union(rates.index)).ffill().reindex(idx).shift(1) / 100.0
    days = pd.Series(idx, index=idx).diff().dt.days.fillna(1.0)
    return (r * days / 360.0).fillna(0.0)


# ------------------------------------------------------------------------------ weights
def decision_weights(score_row: pd.Series, member_row: pd.Series, cand_mask: pd.Series, prev,
                     params: dict, cols, vol_row: pd.Series | None = None,
                     abs_ok_row: pd.Series | None = None) -> tuple[pd.Series, list[str]]:
    """The rules 1 to 4 of the module docstring at ONE decision day: base weights (share of the
    book) and the selected names (the ``prev`` of the next decision). ``rotation_weights`` calls
    this for every decision day and the forward paper book (``quantdesk.paper_books``) calls it
    on the last row, so both apply the same code."""
    n = int(params["top_n"])
    defensive = params.get("defensive")
    s = score_row.where(member_row & cand_mask)
    hold = select_holdings(s, prev, n, float(params.get("buffer", 1.0)))
    w = pd.Series(0.0, index=cols)
    if hold:
        if params.get("weighting", "equal") == "inv_vol":
            iv = 1.0 / vol_row[hold]
            iv = iv.fillna(iv.mean() if iv.notna().any() else 1.0)
            w[hold] = iv / iv.sum() * (len(hold) / n)
        else:
            w[hold] = 1.0 / n
        if abs_ok_row is not None:
            fail = [t for t in hold if not bool(abs_ok_row[t])]
            if fail:
                slot = w[fail].sum()
                w[fail] = 0.0
                if defensive is not None and defensive in w.index:
                    w[defensive] += slot
    return w, hold


@dataclass
class Rotation:
    targets: pd.DataFrame     # target weights on decision days, NaN elsewhere
    base: pd.DataFrame        # model weights (before overlays), held until the next rebalance
    scale: pd.Series          # volatility scale in force
    on: pd.Series             # trend filter state
    rebalances: pd.DatetimeIndex


def rotation_weights(close: pd.DataFrame, member: pd.DataFrame, score: pd.DataFrame, params: dict,
                     bench: pd.Series | None = None, rf: pd.Series | None = None) -> Rotation:
    """Target weights for one parameter set; see the module docstring for the rules.

    ``close``: adjusted closes; ``member``: point-in-time membership (bool, same shape); ``score``:
    signal (higher is better); ``params``: ``top_n``, ``weighting`` (equal | inv_vol), ``rebalance``
    (monthly | biweekly), ``buffer``, ``trend`` (days or None), ``vol_target`` (annual or None),
    ``vol_window``, ``vol_cap``, ``abs_lookback`` (days or None), ``defensive`` (ticker or None),
    ``candidates`` (tickers eligible for ranking; default all but ``defensive``).
    ``bench`` is needed for ``trend``, ``rf`` (daily T-bill return) for ``abs_lookback``.
    """
    idx = close.index
    cols = list(close.columns)
    defensive = params.get("defensive")
    cand = list(params.get("candidates") or [c for c in cols if c != defensive])
    cand_mask = pd.Series([c in set(cand) for c in cols], index=cols)
    rets = close.pct_change(fill_method=None)
    inv_vol = params.get("weighting", "equal") == "inv_vol"
    vol = rets.rolling(63, min_periods=40).std() if inv_vol else None
    abs_lb = params.get("abs_lookback")
    abs_ok = None
    if abs_lb:
        if rf is None:
            raise ValueError("abs_lookback needs rf")
        cum = (1.0 + rf.reindex(idx).fillna(0.0)).cumprod()
        abs_ok = (close / close.shift(abs_lb) - 1.0).gt(cum / cum.shift(abs_lb) - 1.0,
                                                                axis=0)
    lag = int(params.get("lag", 0))
    if lag < 0:
        raise ValueError("lag must be >= 0")
    reb = rebalance_dates(idx, params.get("rebalance", "monthly"))
    base = pd.DataFrame(np.nan, index=idx, columns=cols)
    prev: list[str] = []
    for d in reb:
        # information date: the decision day itself (lag 0) or lag trading days before it
        k = idx[max(idx.get_loc(d) - lag, 0)]
        w, hold = decision_weights(
            score.loc[k], member.loc[k], cand_mask, prev, params, cols,
            vol_row=vol.loc[k] if inv_vol else None,
            abs_ok_row=abs_ok.loc[k] if abs_ok is not None else None)
        prev = hold
        base.loc[d] = w
    base_ff = base.ffill().fillna(0.0)

    on = trend_on(bench, params.get("trend")) if params.get("trend") else pd.Series(True, index=idx)
    on = on.reindex(idx).fillna(False)
    if lag and params.get("trend"):
        on = on.shift(lag, fill_value=False)       # the filter state known at the close of t-lag
    if params.get("vol_target"):
        sc = vol_scale(base_ff, rets, float(params["vol_target"]),
                       int(params.get("vol_window", 126)), float(params.get("vol_cap", 1.0)))
        if lag:
            sc = sc.shift(lag).fillna(float(params.get("vol_cap", 1.0)))
        sc = sc.where(idx.isin(reb)).ffill().fillna(float(params.get("vol_cap", 1.0)))
    else:
        sc = pd.Series(1.0, index=idx)
    full = base_ff.mul(on.astype(float) * sc, axis=0)
    flips = on.ne(on.shift(1, fill_value=True))
    trade = idx.isin(reb) | flips.to_numpy()
    targets = full.where(pd.Series(trade, index=idx), np.nan, axis=0)
    return Rotation(targets=targets, base=base_ff, scale=sc, on=on, rebalances=reb)


# ---------------------------------------------------------------------------- simulation
def simulate(rets: pd.DataFrame, targets: pd.DataFrame, rf: pd.Series | None = None,
             keep_weights: bool = False) -> pd.DataFrame:
    """Earn the book. ``targets`` row t (non-NaN) = weights chosen at the close of t, held through
    t+1; weights drift with returns between trades; idle cash earns ``rf`` (daily return).

    Columns: ``gross`` (daily return before costs), ``turnover`` (sum of |trade|, traded at the
    close of t, so the cost belongs to day t as in ``quantdesk.backtest``), ``exposure`` and
    ``n_pos`` (weights held DURING day t). Net return at c bp per unit of turnover is
    ``gross - turnover * c / 1e4``. With ``keep_weights`` the weights held during each day are in
    ``attrs["weights"]``.
    """
    r = np.nan_to_num(rets.to_numpy(dtype=float), nan=0.0)
    tgt = targets.reindex(index=rets.index, columns=rets.columns).to_numpy(dtype=float)
    trade = ~np.isnan(tgt).all(axis=1)
    cash_r = (rf.reindex(rets.index).fillna(0.0).to_numpy(dtype=float) if rf is not None
              else np.zeros(len(rets)))
    n, m = r.shape
    w = np.zeros(m)
    out = np.zeros((n, 4))
    held = np.zeros((n, m)) if keep_weights else None
    for t in range(n):
        if held is not None:
            held[t] = w
        gross_t = float(w @ r[t]) + (1.0 - w.sum()) * cash_r[t]
        out[t, 0] = gross_t
        out[t, 2] = w.sum()
        out[t, 3] = int((w > 1e-12).sum())
        pre = w * (1.0 + r[t]) / (1.0 + gross_t)
        if trade[t]:
            new = np.nan_to_num(tgt[t], nan=0.0)
            out[t, 1] = np.abs(new - pre).sum()
            w = new
        else:
            w = pre
    res = pd.DataFrame(out, index=rets.index, columns=["gross", "turnover", "exposure", "n_pos"])
    if keep_weights:
        res.attrs["weights"] = pd.DataFrame(held, index=rets.index, columns=rets.columns)
    return res


def net_returns(sim: pd.DataFrame, cost_bps: float) -> pd.Series:
    return sim["gross"] - sim["turnover"] * cost_bps / 1e4


# ---------------------------------------------------------------------------- benchmark
def ew_returns(close: pd.DataFrame, member: pd.DataFrame) -> pd.Series:
    """Equal-weight holding of the point-in-time members, rebalanced daily: the return on day t is
    the mean return of the names that were members at the close of t-1 and have prices on both
    days. A basket, so it reveals no single price."""
    r = close.pct_change(fill_method=None)
    m = member.reindex(index=close.index, columns=close.columns).fillna(False).astype(bool)
    ok = m.shift(1, fill_value=False) & r.notna()
    return r.where(ok).mean(axis=1).fillna(0.0)
