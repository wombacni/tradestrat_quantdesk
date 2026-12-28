"""The rule "coin demand from America", the book `America` of the frozen plan
docs/research/next-level/prereg/coin_premia.md.

Two signals, coin against coin: what a coin costs at Coinbase above its perpetual at Binance (three
days), and how much more of its trading happens there than in the 60 days before (seven days). Long
the coins with much American demand, short the others, no net money and no net market exposure, a
fifth of the way to the target a day. Same arithmetic as scripts/research/coin_premia and
scripts/research/neutral; ``tests/test_coin_demand.py`` holds them against each other. A table row
is one day that ends at 00:00 UTC, the position decided there is filled at 01:00.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .tables import Tables


def eligible(close, quote, spread, cfg: dict) -> pd.DataFrame:
    n = cfg["median_days"]
    median = quote.rolling(n, min_periods=n).median()
    ok = (median >= cfg["least_usd_day"]) & close.notna() & spread.notna()
    ok &= close.notna().cumsum() >= cfg["least_days"]
    return ok & (median.where(ok).rank(axis=1, ascending=False) <= cfg["top"])


def scores(close, quote, us_close, us_usd) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(gap, share): the larger, the more demand from America."""
    gap = np.log(us_close / close)
    gap = gap.sub(gap.median(axis=1), axis=0)
    gap = gap.where(gap.abs().rolling(30, min_periods=5).median() < 0.05)  # another coin's name
    usd = us_usd.where(gap.notna())
    share = np.log(usd.where(usd > 0) / quote.where(quote > 0))
    share = share.sub(share.median(axis=1), axis=0)
    before = share.shift(7).rolling(60, min_periods=40).mean()
    return gap.rolling(3, min_periods=3).mean(), share.rolling(7, min_periods=7).mean() - before


def ranked(s: pd.DataFrame, least: int) -> pd.DataFrame:
    """Ranks of a day, centred, with a spread of about one; empty on a day with too few coins."""
    n = s.notna().sum(axis=1)
    x = s.rank(axis=1).sub((n + 1) / 2, axis=0).div(n, axis=0) * 12**0.5
    return x.where(n >= least)


def betas(close, ok) -> pd.DataFrame:
    r = close.pct_change(fill_method=None)
    m = r.where(ok).mean(axis=1)

    def mean(x):
        return x.rolling(60, min_periods=40).mean()

    cov = mean(r.mul(m, axis=0)) - mean(r).mul(mean(m), axis=0)
    return (cov.div(m.rolling(60, min_periods=40).var(), axis=0) * 0.75 + 0.25).clip(0, 3)


def neutral(score, vol, beta, ok) -> pd.DataFrame:
    """Score over volatility, money and beta taken out, one unit gross on both sides together."""
    w, b, v = score.div(vol).where(ok).to_numpy(), beta.where(ok).to_numpy(), vol.to_numpy()
    out = np.zeros_like(w)
    for t in range(len(w)):
        m = np.isfinite(w[t]) & np.isfinite(b[t])
        if m.sum() < 15:
            continue
        x = np.column_stack([np.ones(m.sum()), b[t, m]])
        iv = 1 / v[t, m] ** 2
        e = w[t, m] - iv * (x @ np.linalg.solve(x.T @ (x * iv[:, None]), x.T @ w[t, m]))
        out[t, m] = e / np.abs(e).sum()
    return pd.DataFrame(out, index=score.index, columns=score.columns)


def held_return(close, fill) -> pd.DataFrame:
    """From the fill of a day to that of the next; a coin that stops is closed at its last price."""
    f = fill.where(close.notna())
    return (fill.shift(-1) / f - 1).where(f.notna())


def targets(T: Tables, cfg: dict, own: pd.Series | None = None
            ) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """(shares of the money by decision before slowing, which coins count, daily returns of the
    unscaled book). ``own``: those returns for the days before, known from the research."""
    close, quote = T.close, T.usd
    ok = eligible(close, quote, T.spread, cfg)
    vol = np.log(close).diff().rolling(30, min_periods=25).std()
    gap, share = (ranked(s.where(ok), cfg["least_names"])
                  for s in scores(close, quote, T.us_close, T.us_usd))
    score = (gap.fillna(0) + share.fillna(0)).where(gap.notna())
    raw = neutral(score, vol, betas(close, ok), ok & score.notna())
    gross = raw.abs().sum(axis=1)
    gain = (raw * held_return(close, T.fill).fillna(0)).sum(axis=1).where(gross > 0)
    gain.iloc[-1] = np.nan                                     # its next fill is not known yet
    if own is not None and len(own):
        gain = pd.concat([own[own.index < gain.index[0]],
                          own.reindex(gain.index[gain.index <= own.index[-1]]),
                          gain[gain.index > own.index[-1]]])
    sd = gain.ewm(span=cfg["vol_span"], min_periods=cfg["vol_least"]).std() * 365**0.5
    scale = (cfg["vol_target"] / sd).shift(2).reindex(raw.index)   # known two days before
    scale = np.minimum(scale, cfg["most_gross"] / gross.replace(0, np.nan))
    return raw.mul(scale, axis=0).fillna(0), ok, gain


def step(target: pd.Series, held: pd.Series, ok: pd.Series, cfg: dict) -> pd.Series:
    """One day of slow trading: ``rate`` of the way, only for coins off target by more than ``band``
    mean positions; a coin that no longer qualifies goes at once."""
    size = 1 / max(int((target != 0).sum()), 1)
    gap = target - held
    move = gap.where(~ok, cfg["rate"] * gap)
    return held + move.where((gap.abs() > cfg["band"] * size) | ~ok, 0.0)


def path(target: pd.DataFrame, ok: pd.DataFrame, cfg: dict, held: dict | None = None,
         after: pd.Timestamp | None = None) -> pd.DataFrame:
    """The position held by decision, from ``held`` on the day ``after`` (or from nothing)."""
    now = pd.Series(held or {}, dtype=float).reindex(target.columns).fillna(0.0)
    days = target.index if after is None else target.index[target.index > after]
    rows = []
    for t in days:
        now = step(target.loc[t], now, ok.loc[t], cfg)
        rows.append(now)
    return pd.DataFrame(rows, index=days, columns=target.columns)
