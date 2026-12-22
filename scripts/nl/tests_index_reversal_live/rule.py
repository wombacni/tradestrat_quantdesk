"""index_reversal_live: the frozen rule as pure functions on a panel.

Text: prereg/index_reversal_live.md. Binding readings: prereg/CLARIFICATIONS.md, C6.

Every signal returns a weights frame with a row only on days with an order; a row is the full
target book (held: 1/N of N instruments, others: 0). Between rows the weights drift.

15:40 forms (US, DAX): row dated t, from bars complete 20 minutes before the scheduled close and
other data through t-1; filled at the close of t (lag=0, execution="intraday_1540").
Lag-1 forms: row dated d, from data through the close of d; filled at the close of the next
session (lag=1).
"""

from __future__ import annotations

from types import SimpleNamespace

import _paths  # noqa: F401
import numpy as np
import pandas as pd
from bench import intraday

EXITS = ("one_day", "ibs_above_half")
FILTERS = ("none", "above_median")
MEDIAN_WINDOW = 252
VOL_WINDOW = 20
#: DAX sessions whose bars stop early (C6.9): no order, position held
DAX_NO_ORDER = pd.DatetimeIndex(["2014-07-31", "2024-12-17"])


# ------------------------------------------------------------------------------ building blocks
def ibs(high: pd.DataFrame, low: pd.DataFrame, last: pd.DataFrame) -> pd.DataFrame:
    """(last - low) / (high - low); 0.5 where high = low; NaN where any of the three is missing."""
    spread = high - low
    out = ((last - low) / spread).where(spread != 0, 0.5)
    return out.where(high.notna() & low.notna() & last.notna())


def above_median(x: pd.Series, window: int = MEDIAN_WINDOW) -> pd.Series:
    """Per date of ``x`` (NaN rows dropped): is the value STRICTLY above the median of the
    ``window`` values ending with it? False until ``window`` values exist."""
    v = x.dropna()
    return v > v.rolling(window, min_periods=window).median()


def as_of(flag: pd.Series, sessions: pd.DatetimeIndex, strictly_before: bool) -> pd.Series:
    """For each session the latest ``flag`` dated before it (``strictly_before``: through t-1) or
    on or before it (through d). False where there is none yet."""
    at = flag.index.searchsorted(sessions, side="left" if strictly_before else "right") - 1
    values = np.r_[flag.to_numpy(dtype=bool), False]  # position -1: nothing known yet
    return pd.Series(values[at], index=sessions)


def held_states(x: pd.DataFrame, entry_ok: pd.Series, *, entry: float, exit: str) -> pd.DataFrame:
    """The state of every instrument after the decision of each day (True = hold).

    Flat: enter if IBS < ``entry`` and ``entry_ok``. Held, "one_day": stay only if IBS < ``entry``
    again (``entry_ok`` does not apply, C6.1). Held, "ibs_above_half": leave on the first day with
    IBS > 0.5. A day without an IBS changes nothing.
    """
    if exit not in EXITS:
        raise ValueError(f"exit must be one of {EXITS}, got {exit!r}")
    if not x.index.equals(entry_ok.index):
        raise ValueError("x and entry_ok need the same dates")
    values, ok = x.to_numpy(dtype=float), entry_ok.to_numpy(dtype=bool)
    out = np.zeros(values.shape, dtype=bool)
    state = np.zeros(values.shape[1], dtype=bool)
    for i, row in enumerate(values):
        below = row < entry  # NaN: False
        keep = below if exit == "one_day" else ~(row > 0.5)
        new = np.where(state, keep, below & ok[i])
        state = np.where(np.isnan(row), state, new)
        out[i] = state
    return pd.DataFrame(out, index=x.index, columns=x.columns)


def order_days(held: pd.DataFrame) -> pd.Series:
    """True where the set of held instruments changes (the first day against "all flat")."""
    return (held != held.shift(1, fill_value=False)).any(axis=1)


def order_rows(held: pd.DataFrame) -> pd.DataFrame:
    """Weights rows: only order days, each the full book, 1/N per held instrument."""
    return held[order_days(held)].astype(float) / held.shape[1]


def average_book(states: list[pd.DataFrame]) -> pd.DataFrame:
    """The average of the cells' TARGET books, written on every day on which any cell orders
    (used for the whole-share run)."""
    target = sum(s.astype(float) for s in states) / (len(states) * states[0].shape[1])
    any_order = np.logical_or.reduce([order_days(s).to_numpy() for s in states])
    return target[any_order]


def session_bars(bars: pd.DataFrame, closes: pd.Series) -> pd.DataFrame:
    """Full-session high, low and last price per (symbol, date), from the 1-minute bars (stamped
    at their start) that end by the scheduled close. Later bars are not part of the session.
    Every day with bars needs a row in ``closes``; a bar whose close is unknown (NaT) is not
    used."""
    times = bars.index.get_level_values("time")
    day = times.normalize()
    unknown = ~day.isin(closes.index)
    if unknown.any():
        raise ValueError(f"bars on a day without a scheduled close, first {day[unknown][0]}")
    end = pd.DatetimeIndex(closes.reindex(day).to_numpy())
    keep = np.asarray(times + pd.Timedelta(minutes=1) <= end)  # False against NaT
    seen = bars[keep]
    keys = [seen.index.get_level_values("symbol"), day[keep].rename("date")]
    grouped = seen.groupby(keys, sort=True)
    return pd.DataFrame({"high": grouped["high"].max(), "low": grouped["low"].min(),
                         "last": grouped["close"].last()})


def _frames(day: pd.DataFrame, sessions: pd.DatetimeIndex, names: list[str]) -> list[pd.DataFrame]:
    """(high, low, last) as date x instrument on the panel's calendar."""
    return [day[k].unstack("symbol").reindex(index=sessions, columns=names)
            for k in ("high", "low", "last")]


def _ok_from(flag: pd.Series, sessions: pd.DatetimeIndex, kind: str,
             strictly_before: bool) -> pd.Series:
    if kind not in FILTERS:
        raise ValueError(f"vix must be one of {FILTERS}, got {kind!r}")
    if kind == "none":
        return pd.Series(True, index=sessions)
    return as_of(flag, sessions, strictly_before)


def _vix_flag(panel) -> pd.Series:
    """VIX above the median of its last 252 closes, on SPY sessions only."""
    vix = panel.extra["vix"]
    return above_median(vix[vix.index.isin(panel.prices.index)])


def dax_vol_flag(official: pd.Series) -> pd.Series:
    """20-day standard deviation of the official index returns, above its 252-value median."""
    returns = official.dropna().pct_change()
    return above_median(returns.rolling(VOL_WINDOW).std())


# ------------------------------------------------------------------------------ US and funds
def states_1540(panel, entry: float, exit: str, vix: str) -> pd.DataFrame:
    """SPY and QQQ, decided at 15:40 (12:40 on early closes)."""
    sessions, names = panel.prices.index, list(panel.prices.columns)
    day = intraday.day_so_far(panel.extra["bars"], panel.extra["closes"], stamp="start")
    x = ibs(*_frames(day, sessions, names))
    ok = _ok_from(_vix_flag(panel), sessions, vix, strictly_before=True)
    return held_states(x, ok, entry=entry, exit=exit)


def states_lag1(panel, entry: float, exit: str, vix: str) -> pd.DataFrame:
    """IBS from the full daily bar of the decision day d; VIX through d."""
    sessions, names = panel.prices.index, list(panel.prices.columns)
    high, low, close = (panel.extra[k].reindex(index=sessions, columns=names)
                        for k in ("high", "low", "close"))
    ok = _ok_from(_vix_flag(panel), sessions, vix, strictly_before=False)
    return held_states(ibs(high, low, close), ok, entry=entry, exit=exit)


# ------------------------------------------------------------------------------ DAX
def states_dax_1540(panel, entry: float, exit: str, vix: str) -> pd.DataFrame:
    """Decided at 17:10 (13:40 on the shortened sessions); ``vix`` = the DAX volatility filter."""
    sessions, names = panel.prices.index, list(panel.prices.columns)
    day = intraday.day_so_far(panel.extra["bars"], panel.extra["closes"], stamp="start")
    x = ibs(*_frames(day, sessions, names))
    x[x.index.isin(DAX_NO_ORDER)] = np.nan
    flag = dax_vol_flag(panel.extra["official"])
    ok = _ok_from(flag, sessions, vix, strictly_before=True)
    return held_states(x, ok, entry=entry, exit=exit)


def states_dax_lag1(panel, entry: float, exit: str, vix: str) -> pd.DataFrame:
    """IBS from the full session bar of d; no order filled on a session of :data:`DAX_NO_ORDER`
    and none decided on its broken bar."""
    sessions, names = panel.prices.index, list(panel.prices.columns)
    x = ibs(*_frames(session_bars(panel.extra["bars"], panel.extra["closes"]), sessions, names))
    broken = sessions.isin(DAX_NO_ORDER)
    fills_on_broken = np.r_[broken[1:], False]  # the order of d is filled at the next session
    x[broken | fills_on_broken] = np.nan
    flag = dax_vol_flag(panel.extra["official"])
    ok = _ok_from(flag, sessions, vix, strictly_before=False)
    return held_states(x, ok, entry=entry, exit=exit)


# ------------------------------------------------------------------------------ signals
def signal_1540(panel, entry: float, exit: str, vix: str) -> pd.DataFrame:
    return order_rows(states_1540(panel, entry, exit, vix))


def signal_lag1(panel, entry: float, exit: str, vix: str) -> pd.DataFrame:
    return order_rows(states_lag1(panel, entry, exit, vix))


def _fred(panel) -> SimpleNamespace:
    """The panel with FRED VIXCLS in the place of the store's VIX (robustness, decides nothing)."""
    return SimpleNamespace(prices=panel.prices,
                           extra={**panel.extra, "vix": panel.extra["vix_fred"]})


def signal_1540_fredvix(panel, entry: float, exit: str, vix: str) -> pd.DataFrame:
    return signal_1540(_fred(panel), entry, exit, vix)


def signal_lag1_fredvix(panel, entry: float, exit: str, vix: str) -> pd.DataFrame:
    return signal_lag1(_fred(panel), entry, exit, vix)


def signal_dax_1540(panel, entry: float, exit: str, vix: str) -> pd.DataFrame:
    return order_rows(states_dax_1540(panel, entry, exit, vix))


def signal_dax_lag1(panel, entry: float, exit: str, vix: str) -> pd.DataFrame:
    return order_rows(states_dax_lag1(panel, entry, exit, vix))
