"""Loaders for the volatility datasets ``cboe_vix_futures``, ``cboe_indices`` and ``vol_etps``.

Timing (all US Eastern). VX daily settlement prices are fixed at 16:15 up to 2020-10-23 and at
16:00 from 2020-10-26; VIX-family index closes are fixed at 16:15. Neither is known at 15:40 or
15:50. A rule that decides before the close of day t may use values dated t-1 or earlier
(``lag=1``). Trade dates are labels, not timestamps. See the data sheets in
``docs/research/next-level/data/``.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import read_clean  # noqa: E402

FUT, IDX, ETP = "cboe_vix_futures", "cboe_indices", "vol_etps"
SETTLE_SWITCH = pd.Timestamp("2020-10-26")  # settlement 16:15 -> 16:00 ET


# ----------------------------------------------------------------------- calendar and weights
def trading_days_between(days: pd.DatetimeIndex, start, end) -> int:
    """Number of days d in ``days`` (sorted) with start <= d < end."""
    return int(days.searchsorted(pd.Timestamp(end)) - days.searchsorted(pd.Timestamp(start)))


def roll_weights(days: pd.DatetimeIndex, expiries: pd.DatetimeIndex, first: int = 1,
                 last: int = 2) -> pd.DataFrame:
    """Constant-maturity roll weights (in numbers of contracts) set at the close of each day t.

    ``days``: sorted trading days, reaching at least to the second expiry after the last date a
    weight is wanted for. ``expiries``: sorted monthly final settlement dates. The holding is the
    contracts ranked ``first``..``last`` (1 = nearest after the next business day n). Weight of
    ``first`` is dr/dt, of ``last`` 1 - dr/dt, of those in between 1, where dt counts trading days
    in [previous expiry, next expiry) and dr those in [n, next expiry). So the holding moves by an
    equal fraction every day and nothing is held into final settlement. Columns ``e<k>`` (expiry
    of the contract) and ``w<k>`` (weight) for k in first..last. Days without enough calendar or
    expiries are dropped.
    """
    if not 1 <= first < last:
        raise ValueError("need 1 <= first < last")
    rows, index = [], []
    for i, t in enumerate(days[:-1]):
        n = days[i + 1]
        j = expiries.searchsorted(n, side="right")  # first expiry strictly after n
        if j == 0 or j + last - 1 >= len(expiries) or expiries[j] > days[-1]:
            continue
        dt_ = trading_days_between(days, expiries[j - 1], expiries[j])
        dr = trading_days_between(days, n, expiries[j])
        rec = {}
        for k in range(first, last + 1):
            rec[f"e{k}"] = expiries[j + k - 1]
            rec[f"w{k}"] = dr / dt_ if k == first else (1 - dr / dt_ if k == last else 1.0)
        rows.append(rec)
        index.append(t)
    return pd.DataFrame(rows, index=pd.DatetimeIndex(index, name="trade_date"))


def weighted_returns(prices: pd.DataFrame, weights: pd.DataFrame, first: int, last: int
                     ) -> pd.Series:
    """Return from close t to close t+1 of the holding fixed at t; same contracts on both days.

    ``prices``: trading days x expiry date. The value is indexed by t+1. NaN if any contract
    with a positive weight lacks a price on either day.
    """
    days = prices.index
    out = {}
    for t, rec in weights.iterrows():
        i = days.get_indexer([t])[0]
        if i < 0 or i + 1 >= len(days):
            continue
        p0 = p1 = 0.0
        for k in range(first, last + 1):
            w, e = rec[f"w{k}"], rec[f"e{k}"]
            if w <= 0:
                continue
            a = prices[e].iat[i] if e in prices.columns else np.nan
            b = prices[e].iat[i + 1] if e in prices.columns else np.nan
            p0 += w * a
            p1 += w * b
        out[days[i + 1]] = p1 / p0 - 1 if p0 > 0 else np.nan
    return pd.Series(out, dtype="float64", name="ret").rename_axis("date")


def held_expiry(days: pd.DatetimeIndex, expiries: pd.DatetimeIndex, roll_days: int,
                rank: int = 1) -> pd.Series:
    """Expiry of the contract held from the close of t under "roll ``roll_days`` before expiry".

    The holding is the ``rank``-th nearest expiry among those with more than ``roll_days``
    trading days left after t (days in (t, expiry]). ``roll_days=0`` holds into final
    settlement; ``roll_days=1`` leaves at the close of the day before expiry.
    """
    if roll_days < 0 or rank < 1:
        raise ValueError("roll_days >= 0 and rank >= 1")
    out, index = [], []
    for i, t in enumerate(days):
        j = expiries.searchsorted(t, side="right")
        while j < len(expiries) and expiries[j] <= days[-1] and (
                days.searchsorted(expiries[j], side="right") - (i + 1)) <= roll_days:
            j += 1
        k = j + rank - 1
        if k >= len(expiries) or expiries[j] > days[-1]:
            continue
        out.append(expiries[k])
        index.append(t)
    return pd.Series(out, index=pd.DatetimeIndex(index, name="trade_date"), name="expiry")


def single_contract_returns(prices: pd.DataFrame, held: pd.Series) -> pd.DataFrame:
    """Returns t -> t+1 of the contract ``held`` at t, indexed by t+1, with that expiry."""
    days = prices.index
    rows, index = [], []
    for t, e in held.items():
        i = days.get_indexer([t])[0]
        if i < 0 or i + 1 >= len(days):
            continue
        a = prices[e].iat[i] if e in prices.columns else np.nan
        b = prices[e].iat[i + 1] if e in prices.columns else np.nan
        rows.append({"ret": b / a - 1, "expiry": e})
        index.append(days[i + 1])
    return pd.DataFrame(rows, index=pd.DatetimeIndex(index, name="date"))


# ----------------------------------------------------------------------- VIX futures
def vx_contracts(symbol: str = "VX", monthly_only: bool = False) -> pd.DataFrame:
    """Long table of daily contract rows, index ``trade_date``. Prices in VIX points.

    Columns: expiry (final settlement date), contract, symbol, weekly, open, high, low, close
    (NaN when not traded), settle (NaN when not given), change, volume, efp, oi, days_to_expiry
    (calendar), bdays_to_expiry (trading days in (t, expiry]), source, rescaled (price divided
    by 10 for the 2007-03-26 multiplier change). On the expiry date ``settle`` is what Cboe's
    file shows; the official final settlement value is in :func:`vx_final_settlement`. ``volume``
    and ``oi`` count contracts as traded then (before 2007-03-26 a contract was 100 x the x10
    price, the same notional). Known after the settlement time of ``trade_date``.
    """
    d = read_clean(FUT, "contracts")
    d = d[d.symbol == symbol]
    return d[~d.weekly] if monthly_only else d


def vx_final_settlement(symbol: str = "VX") -> pd.DataFrame:
    """Official final settlement values (SOQ), index = expiry date. Known on the morning of expiry.

    Columns: value (VIX points, rescaled before 2007-03-26), weekly, source.
    """
    d = read_clean(FUT, "final_settlement")
    return d[d.symbol == symbol].drop(columns="symbol")


def vx_calendar() -> tuple[pd.DatetimeIndex, pd.DatetimeIndex]:
    """(trading days incl. scheduled future ones, monthly VX expiries incl. future and unlisted)."""
    days = pd.DatetimeIndex(read_clean(FUT, "trading_days")["date"])
    exp = pd.DatetimeIndex(read_clean(FUT, "monthly_expiries")["expiry"])
    return days, exp


def vx_price_matrix(symbol: str = "VX", final_on_expiry: bool = False) -> pd.DataFrame:
    """Settlement prices of monthly contracts: trading days x expiry date.

    With ``final_on_expiry`` the price on the expiry date is the official final settlement value
    (needed for roll_days=0). Known after the settlement time of each day.
    """
    d = vx_contracts(symbol, monthly_only=True)
    m = d.reset_index().pivot(index="trade_date", columns="expiry", values="settle").sort_index()
    if final_on_expiry:
        fs = vx_final_settlement(symbol)
        soq = fs.loc[~fs.weekly, "value"]
        for e in m.columns.intersection(soq.index).intersection(m.index):
            m.loc[e, e] = soq[e]
    return m


def vx_monthly_wide(n: int = 8, symbol: str = "VX") -> pd.DataFrame:
    """Monthly curve M1..Mn per trade date: settle_k, expiry_k, volume_k, oi_k.

    M1 is the nearest monthly expiry strictly after the trade date (by the calendar of all
    months, so a month without a listed contract gives NaN, never a farther contract). Known
    after the settlement time: use row t-1 for decisions before the close of t.
    """
    d = read_clean(FUT, "monthly_wide")
    d = d[d.symbol == symbol].drop(columns="symbol")
    keep = [f"{c}_{k}" for k in range(1, n + 1) for c in ("settle", "expiry", "volume", "oi")]
    return d[keep]


def vx_constant_maturity_returns(first: int = 1, last: int = 2, symbol: str = "VX"
                                 ) -> pd.DataFrame:
    """Daily excess returns (decimal) of the constant-maturity holding, indexed by the end date.

    first=1, last=2: about 30 days, the roll of the S&P 500 VIX Short-Term Futures Index (equal
    daily fractions from month 1 to month 2). first=4, last=7: the mid-term analogue. Columns:
    ret, w_first, w_last (weights fixed at the previous close). Futures only: no collateral
    interest, no fees, no trading costs. The return dated t uses settlement prices of t-1 and t.
    Listing gaps: NaN on many days before 2006 and 18 days in 2006.
    """
    days, exp = vx_calendar()
    prices = vx_price_matrix(symbol)
    w = roll_weights(days, exp, first, last)
    w = w[(w.index >= prices.index[0]) & (w.index < prices.index[-1])]
    r = weighted_returns(prices, w, first, last)
    prev = days[days.searchsorted(r.index) - 1]
    return pd.DataFrame({"ret": r, "w_first": w.loc[prev, f"w{first}"].to_numpy(),
                         "w_last": w.loc[prev, f"w{last}"].to_numpy()}, index=r.index)


def vx_roll_returns(roll_days: int = 5, rank: int = 1, symbol: str = "VX") -> pd.DataFrame:
    """Daily returns of one monthly contract, switched ``roll_days`` trading days before expiry.

    ``rank`` 1 is the front month. roll_days=0 holds into the final settlement value. Columns:
    ret (decimal, same contract on both days), expiry (contract that earned it). No costs, no
    collateral interest.
    """
    days, exp = vx_calendar()
    prices = vx_price_matrix(symbol, final_on_expiry=roll_days == 0)
    held = held_expiry(days, exp, roll_days, rank)
    held = held[(held.index >= prices.index[0]) & (held.index < prices.index[-1])]
    return single_contract_returns(prices, held)


# ----------------------------------------------------------------------- Cboe indices
def load_index(symbol: str, lag: int = 0) -> pd.DataFrame:
    """One Cboe index history (open, high, low, close; NaN where Cboe gives only a close).

    ``lag=0``: the value dated t, fixed at or after 16:00 ET of t (16:15 for VIX-family).
    ``lag=1``: row t holds the values of the previous row, what a rule deciding before the close
    of t can know. Much of the early history is back-calculated, see the data sheet. ``flag`` is
    "error" (the bad value is NaN here) or "suspect" (kept as published); both are listed in
    ``clean/bad_prints.parquet``. VIX-family files have rows on some US stock holidays (no stock
    trading that day): align on your own calendar.
    """
    d = read_clean(IDX, "indices")
    d = d[d.symbol == symbol].drop(columns="symbol")
    if d.empty:
        raise KeyError(f"no index {symbol}")
    return d.shift(lag).iloc[lag:] if lag else d


def load_index_closes(symbols: list[str], lag: int = 0) -> pd.DataFrame:
    """Wide closes (index level or points). ``lag`` shifts by rows of the joint calendar."""
    out = pd.concat({s: load_index(s)["close"] for s in symbols}, axis=1).sort_index()
    return out.shift(lag).iloc[lag:] if lag else out


# ----------------------------------------------------------------------- ETPs
def load_etp(ticker: str) -> pd.DataFrame:
    """One volatility ETP from Yahoo, index ``date``; prices known at 16:00 ET of that day.

    Columns: open, high, low, close (split-adjusted, not dividend-adjusted), adj_close, volume,
    dividend, split (ratio, 0 if none), ret (decimal total return (close + dividend) / previous
    close - 1). Split-adjusted price levels before a reverse split never traded: use returns.
    """
    d = read_clean(ETP, "etps")
    d = d[d.ticker == ticker].drop(columns="ticker")
    if d.empty:
        raise KeyError(f"no ETP {ticker}")
    return d
