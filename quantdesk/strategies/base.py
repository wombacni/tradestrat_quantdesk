"""Shared types and helpers for strategies.

A strategy is a pure function ``(prices, params) -> StrategyOutput``. It never
looks at prices after the date it is deciding on; the backtester shifts the
weights by one day before applying returns.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass
class StrategyOutput:
    weights: pd.DataFrame                 # target weights, decided at each close
    extras: dict = field(default_factory=dict)   # strategy-specific diagnostics for the UI
    returns: pd.Series | None = None      # intraday strategies report daily P&L directly


def month_end_dates(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Last trading day of each calendar month present in ``index``."""
    s = pd.Series(index, index=index)
    ends = pd.DatetimeIndex(s.groupby([index.year, index.month]).max().values)
    # the current, unfinished month is not a rebalance date yet
    last = index[-1]
    if len(ends) and ends[-1] == last and (last + pd.offsets.BDay(1)).month == last.month:
        ends = ends[:-1]
    return ends


def hold_between(signals: dict[pd.Timestamp, pd.Series], index: pd.DatetimeIndex,
                 columns: list[str]) -> pd.DataFrame:
    """Turn sparse rebalance-date weights into a daily frame (forward filled)."""
    w = pd.DataFrame(index=index, columns=columns, dtype=float)
    for d, row in signals.items():
        w.loc[d] = row.reindex(columns).fillna(0.0).values
    return w.ffill().fillna(0.0)


def zscore(s: pd.Series, window: int) -> pd.Series:
    return (s - s.rolling(window).mean()) / s.rolling(window).std()


def band_positions(z: pd.Series, entry: float, exit_: float, stop: float | None = None,
                   max_hold: int | None = None, allowed: pd.Series | None = None) -> pd.Series:
    """Mean-reversion state machine on a z-score.

    +1 = long the spread (z very negative), -1 = short the spread (z very positive).
    Exits when z crosses back inside ``exit_``, on a stop beyond ``stop`` or after
    ``max_hold`` days. New entries only where ``allowed`` is True.
    """
    pos = 0
    held = 0
    out = []
    allowed_v = allowed.reindex(z.index).fillna(False).values if allowed is not None else None
    for i, v in enumerate(z.values):
        if pd.isna(v):
            pos, held = 0, 0
            out.append(0)
            continue
        if pos != 0:
            held += 1
            if (pos == 1 and v >= -exit_) or (pos == -1 and v <= exit_):
                pos = 0
            elif stop is not None and abs(v) >= stop:
                pos = 0
            elif max_hold is not None and held >= max_hold:
                pos = 0
        if pos == 0:
            held = 0
            ok = True if allowed_v is None else bool(allowed_v[i])
            stopped_out = stop is not None and abs(v) >= stop
            if ok and not stopped_out:
                if v >= entry:
                    pos = -1
                elif v <= -entry:
                    pos = 1
        out.append(pos)
    return pd.Series(out, index=z.index, dtype=float)


def count_trades(pos: pd.Series) -> int:
    return int(((pos != 0) & (pos.shift(1).fillna(0) != pos)).sum())


def count_openings(weights: pd.DataFrame, tol: float = 1e-9) -> int:
    """Position openings in a weights frame, per asset: zero to non-zero, or a sign flip.

    Resizing an open position (weight changes, same sign) is not a trade.
    """
    if weights.empty:
        return 0
    sign = np.sign(weights.where(weights.abs() > tol, 0.0).fillna(0.0))
    prev = sign.shift(1).fillna(0.0)
    return int(((sign != 0) & (sign != prev)).to_numpy().sum())
