"""The rule of prereg/xa_trend.md (with CLARIFICATIONS C2) as pure functions, for ETFs and futures.

Timing: every row dated t uses data through the close of t. Rows are written only on the session
before a fill day F (session 1, 6, 11 or 16 of a month), so the bench's lag 1 fills them at the
close of F. Units: prices are total-return levels (or the chained futures index), returns and
``rf`` are decimals per session, weights are fractions of NAV.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from . import sessions
from .settings import RuleParams, Universe

VERSIONS = ("long", "long_short", "static")


def daily_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Return of each day on the previous one; NaN up to a market's first price."""
    return prices / prices.shift(1) - 1.0


def available(returns: pd.DataFrame, min_returns: int) -> pd.DataFrame:
    """True once a market has ``min_returns`` daily returns through that day."""
    return returns.notna().cumsum() >= min_returns


def ewma_vol(returns: pd.DataFrame, com: float) -> pd.DataFrame:
    """v: square root of the exponentially weighted mean of squared daily returns through t."""
    return np.sqrt((returns**2).ewm(com=com, adjust=True).mean())


def tbill_over(rf: pd.Series, lookback: int) -> pd.Series:
    """T-bill return compounded over the last ``lookback`` sessions through t."""
    level = (1.0 + rf).cumprod()
    return level / level.shift(lookback) - 1.0


# ------------------------------------------------------------------ the three states (0 or 1)
def return_sign_state(prices: pd.DataFrame, hurdle: pd.Series | None, lookback: int,
                      tie: float) -> pd.DataFrame:
    """1 if P(t) / P(t - L) - 1 exceeds ``hurdle`` (None: 0), else 0; 0 while P(t - L) is
    missing."""
    gain = prices / prices.shift(lookback) - 1.0
    over = gain if hurdle is None else gain.sub(hurdle, axis=0)
    return (over > tie).astype(float)


def moving_average_state(prices: pd.DataFrame, lookback: int, tie: float) -> pd.DataFrame:
    """1 if P(t) is above the mean of the last L closes (t included), else 0; 0 before L closes."""
    mean = prices.rolling(lookback, min_periods=lookback).mean()
    return (prices - mean > tie * mean).astype(float)


def breakout_state(prices: pd.DataFrame, lookback: int, tie: float) -> pd.DataFrame:
    """Starts at 0; 1 on a close that is the highest of the last L, 0 on a close that is the
    lowest of the last L // 2 (both windows include t, ties count, "lowest" wins), else unchanged.
    No change before L (or L // 2) closes exist. Run on every session from the start."""
    half = lookback // 2
    high = prices.rolling(lookback, min_periods=lookback).max()
    low = prices.rolling(half, min_periods=half).min()
    up = prices >= high * (1.0 - tie)
    down = prices <= low * (1.0 + tie)
    events = np.where(down, 0.0, np.where(up, 1.0, np.nan))
    return pd.DataFrame(events, index=prices.index, columns=prices.columns).ffill().fillna(0.0)


def state(kind: str, prices: pd.DataFrame, rf: pd.Series, lookback: int, tbill_hurdle: bool,
          tie: float) -> pd.DataFrame:
    if kind == "return_sign":
        hurdle = tbill_over(rf, lookback) if tbill_hurdle else None
        return return_sign_state(prices, hurdle, lookback, tie)
    if kind == "moving_average":
        return moving_average_state(prices, lookback, tie)
    if kind == "breakout":
        return breakout_state(prices, lookback, tie)
    raise ValueError(f"unknown rule {kind!r}")


def strength(kind: str, prices: pd.DataFrame, rf: pd.Series, lookbacks: Sequence[int],
             tbill_hurdle: bool, tie: float, long_short: bool) -> pd.DataFrame:
    """s: the mean of the states over ``lookbacks``; long-short maps each state 0/1 to -1/+1."""
    states = [state(kind, prices, rf, n, tbill_hurdle, tie) for n in lookbacks]
    if long_short:
        states = [2.0 * s - 1.0 for s in states]
    return sum(states) / len(states)


# ------------------------------------------------------------------------------- sizing
def risk_weights(window: np.ndarray, vol: np.ndarray, classes: np.ndarray) -> np.ndarray:
    """B_c * b_i of the available markets on one decision date.

    ``window``: their last ``basket_window`` daily returns through t (days x markets), ``vol``: v_i
    at t, ``classes``: class of each. b is inverse to v inside a class. The class basket is the
    b-weighted return with today's b over those past days; B is inverse to its sample standard
    deviation and sums to 1 over the classes present (an absent class has budget 0).
    """
    if (vol == 0).any():
        raise ValueError("a market with zero volatility has no weight")
    inside, inverse_sd = {}, {}
    for name in dict.fromkeys(classes):
        member = classes == name
        b = 1.0 / vol[member]
        b = b / b.sum()
        inside[name] = member, b
        sd = (window[:, member] @ b).std(ddof=1)
        if sd == 0:
            raise ValueError(f"the {name} basket has zero volatility")
        inverse_sd[name] = 1.0 / sd
    total = sum(inverse_sd.values())
    out = np.zeros(len(vol))
    for name, (member, b) in inside.items():
        out[member] = b * inverse_sd[name] / total
    return out


def risk_table(returns: pd.DataFrame, rows: np.ndarray, universe: Universe,
               params: RuleParams) -> tuple[pd.DataFrame, np.ndarray]:
    """(B_c * b_i on every row date, 0 for a market not available; number of available
    markets on each). ``rows``: mask of the row dates over ``returns``."""
    values = returns.to_numpy()
    ready = available(returns, params.min_returns).to_numpy()
    vol = ewma_vol(returns, params.vol_com).to_numpy()
    classes = np.array([universe.classes[m] for m in returns.columns])
    positions = np.flatnonzero(rows)
    table = np.zeros((len(positions), len(returns.columns)))
    counts = np.zeros(len(positions), dtype=int)
    for k, i in enumerate(positions):
        use = ready[i]
        counts[k] = use.sum()
        if counts[k]:
            window = values[i + 1 - params.basket_window : i + 1][:, use]
            table[k, use] = risk_weights(window, vol[i, use], classes[use])
    index = returns.index[positions]
    return pd.DataFrame(table, index=index, columns=returns.columns), counts


def tranche_average(targets: np.ndarray, tranches: int) -> np.ndarray:
    """Book target of each fill day: the mean of the latest ``tranches`` tranche targets. The
    first row sets all of them; every later row replaces the oldest."""
    slots = np.repeat(targets[:1], tranches, axis=0)
    out = np.empty_like(targets)
    for k in range(len(targets)):
        if k:
            slots[(k - 1) % tranches] = targets[k]
        out[k] = slots.mean(axis=0)
    return out


# ------------------------------------------------------------------------------ the book
def book_weights(prices: pd.DataFrame, rf: pd.Series, calendar: pd.DatetimeIndex,
                 universe: Universe, params: RuleParams, *, version: str,
                 rule: str | None = None, speed: str | None = None) -> pd.DataFrame:
    """The order rows of one book: date t = F-1, columns = the universe's markets, values = the
    target weights to be held from the close of F (the rest is cash).

    ``version`` "long": target B_c * b_i * s_i; "long_short": s from the states -1/+1;
    "static": s = 1 (the benchmark), ``rule`` and ``speed`` are then not allowed. Rows start at
    the first fill day with ``params.min_markets`` available markets.
    """
    if version not in VERSIONS:
        raise ValueError(f"version {version!r}")
    if (version == "static") != (rule is None) or (version == "static") != (speed is None):
        raise ValueError("static takes no rule and speed; the others need both")
    closes = prices[universe.markets]
    returns = daily_returns(closes)
    rows = sessions.fill_row_mask(closes.index, calendar, params.fill_sessions)
    risk, counts = risk_table(returns, rows, universe, params)
    enough = counts >= params.min_markets
    if not enough.any():
        return risk.iloc[:0]
    if version == "static":
        targets = risk
    else:
        s = strength(rule, closes, rf, params.lookbacks[speed], universe.tbill_hurdle,
                     params.tie, version == "long_short")
        targets = risk * s.loc[risk.index]
    first = int(np.argmax(enough))
    book = tranche_average(targets.to_numpy()[first:], params.tranches)
    return pd.DataFrame(book, index=risk.index[first:], columns=risk.columns)


def fixed_weights(prices: pd.DataFrame, calendar: pd.DatetimeIndex, weights: dict,
                  params: RuleParams) -> pd.DataFrame:
    """A constant mix (60/40, the base alone), ordered on the same fill days, from the first one
    on which every one of its markets has a price."""
    rows = sessions.fill_row_mask(prices.index, calendar, params.fill_sessions)
    priced = prices[list(weights)].notna().all(axis=1).to_numpy()
    dates = prices.index[rows & priced]
    return pd.DataFrame({m: np.full(len(dates), w) for m, w in weights.items()}, index=dates)
