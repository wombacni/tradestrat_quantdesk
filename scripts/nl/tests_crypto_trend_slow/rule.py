"""The frozen rule of ``crypto_trend_slow`` and its comparators.

The channel state machine, the volatility and every constant are the parent's
(``tests_crypto_trend.rule``). The book is written out again here because it needs three things the
parent's cannot do: another volatility target, coin shares times k, and decisions only before a
Xetra session. With the defaults it equals the parent's book (tested).

Timing as in the parent: row d is the UTC day that has ended; an order decided on d fills at the
close of d+1. With ``weekdays`` a decision is taken only when d+1 is a Xetra session (a calendar
fact, known in advance); channel states run every day.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from tests_crypto_trend import rule as parent

from quantdesk.store import xetra_holidays

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "research" / "crypto_trend_slow.yaml"
SETTINGS = yaml.safe_load(CONFIG.read_text())
PARENT_GRID = list(SETTINGS["parent_grid"])
VOL_ROW = float(SETTINGS["vol_target_row"])
SYNTHETIC = parent.SYNTHETIC_PREFIX


def shares(columns) -> np.ndarray:
    """The parent's share per coin; a set of coins it does not know gets 1/N each."""
    keys = [str(c).removeprefix(SYNTHETIC) for c in columns]
    known = [k in parent.COIN_SHARE for k in keys]
    if all(known):
        return np.array([parent.COIN_SHARE[k] for k in keys])
    if any(known):
        raise ValueError(f"coins of the parent mixed with others: {list(columns)}")
    return np.full(len(keys), 1.0 / len(keys))


def decision_days(index: pd.DatetimeIndex, weekdays: bool) -> np.ndarray:
    """True on the rows on which an order may be decided."""
    if not weekdays:
        return np.ones(len(index), dtype=bool)
    fill = index + pd.Timedelta(days=1)
    closed = xetra_holidays(range(fill[0].year, fill[-1].year + 1))
    return np.asarray((fill.day_of_week < 5) & ~fill.isin(list(closed)))


def cell_targets(prices: pd.DataFrame, n: int | None, *, vol_target: float,
                 scale: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """``(state, target)`` per day and coin; ``n=None`` is volatility-sized holding."""
    if n is not None and (int(n) != n or n < 2):
        raise ValueError(f"n must be a whole number of at least 2, got {n!r}")
    state, target = np.zeros(prices.shape), np.zeros(prices.shape)
    for j, (name, share) in enumerate(zip(prices.columns, shares(prices.columns), strict=True)):
        series = prices[name]
        traded = series.notna().to_numpy()
        if not traded.any():
            continue
        first = int(np.argmax(traded))
        close = series.iloc[first:].ffill().to_numpy(dtype=float)
        v = parent.volatility(close)
        eligible = ~np.isnan(v)
        raw = np.ones(len(close)) if n is None else parent.donchian_state(close, int(n))
        if n is not None:
            eligible &= np.arange(len(close)) >= n - 1
        eff = np.where(eligible, raw, 0.0)
        size = np.minimum(np.divide(vol_target, v, out=np.full(len(v), parent.CAP), where=v > 0),
                          parent.CAP)
        state[first:, j] = eff
        target[first:, j] = share * scale * eff * size
    return (pd.DataFrame(state, index=prices.index, columns=prices.columns),
            pd.DataFrame(target, index=prices.index, columns=prices.columns))


def book(panel, n: int | None, *, vol_target: float = parent.VOL_TARGET, scale: float = 1.0,
         weekdays: bool = False) -> parent.Book:
    """Order rows and self-computed weights of one cell (the parent's loop plus the decision mask).
    A coin orders on a decision day if its state differs from the one at the last decision day, or
    |target - held| > band x target."""
    prices = panel.prices
    state, target = cell_targets(prices, n, vol_target=vol_target, scale=scale)
    decide = decision_days(prices.index, weekdays)
    traded = prices.notna().to_numpy()
    filled = prices.ffill().to_numpy(dtype=float)
    returns = np.zeros(filled.shape)
    returns[1:] = filled[1:] / filled[:-1] - 1.0
    returns[np.isnan(returns)] = 0.0
    st, tg = state.to_numpy(), target.to_numpy()
    n_days, n_coins = filled.shape

    held = np.zeros((n_days, n_coins))
    triggered = np.zeros((n_days, n_coins), dtype=bool)
    rows, days = [], []
    w, before, pending = np.zeros(n_coins), np.zeros(n_coins), None
    for t in range(n_days):
        if t:
            w = w * (1.0 + returns[t]) / (1.0 + w @ returns[t])
        if pending is not None:  # decided yesterday, filled at today's close
            w = np.where(traded[t], pending, w)
            pending = None
        held[t] = w
        if not decide[t]:
            continue
        wants = (st[t] != before) | (np.abs(tg[t] - w) > parent.BAND * tg[t])
        if parent.ORDERS_NEED_A_TRADE:
            wants &= traded[t]
        if wants.any():
            pending = np.where(wants, tg[t], w)
            rows.append(pending)
            days.append(t)
            triggered[t] = wants
        before = st[t]

    def frame(values, index) -> pd.DataFrame:
        return pd.DataFrame(values, index=index, columns=prices.columns)

    return parent.Book(
        rows=frame(np.array(rows).reshape(len(rows), n_coins), prices.index[days]),
        held=frame(held, prices.index), state=state, target=target,
        triggered=frame(triggered, prices.index),
    )


def signal(panel, n: int, vol_target: float = parent.VOL_TARGET, scale: float = 1.0,
           weekdays: bool = False) -> pd.DataFrame:
    """Weights rows of the cell with channel length ``n``."""
    return book(panel, n, vol_target=vol_target, scale=scale, weekdays=weekdays).rows


def holding(panel, scale: float = 1.0) -> pd.DataFrame:
    """State always 1, same sizing and band, shares times ``scale``."""
    return book(panel, None, scale=scale).rows
