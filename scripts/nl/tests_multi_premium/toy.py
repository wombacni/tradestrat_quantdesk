"""Made-up sleeves for the tests of multi_premium. No real data: the dates are NYSE sessions by
the holiday rules, everything else is random numbers and simple rules on them.

What it covers: several cells per sleeve, idle days, sleeves that start late (crypto in July 2009),
two sleeves that trade SYNSPY against each other, an overlay with a short leg (SYNMUB), a crypto
sleeve on calendar days, stocks that delist. All rules use data through the day of their row only,
so data cut at t gives the same rows up to t.

Instrument names are the real ones with "SYN" in front, so that the pre-registered cost map can be
applied to them (:func:`costs_of`).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from bench import engine, validate
from bench.panel import Panel, synthetic_panel

from quantdesk.feeds import calendar as exchange
from tests_multi_premium import inputs, rule

ETFS = ["SYNSPY", "SYNTLT", "SYNIEF", "SYNGLD"]
STOCKS = [f"SYNS{i:02d}" for i in range(1, 13)]
FUNDS = ["SYNAFB", "SYNBMN", "SYNMUB"]
CRYPTO = "SYN" + inputs.CRYPTO
#: stock to the first day without a price
DELISTS = {"SYNS03": "2009-03-16", "SYNS07": "2010-05-10", "SYNS11": "2011-02-01"}
#: first day of each sleeve's returns (its own dev_start)
STARTS = {"rb_core": "2007-08-01", "rb_core_no_gold": "2007-08-01", "xa_trend": "2007-07-02",
          "mom_div": "2007-04-02", "tsy_eom": "2007-02-01", "muni_cef_january": "2007-12-03"}
SLEEVE_BPS = 5.0
NAMES = [*STARTS, "crypto_trend"]


def sessions(first: str, last: str) -> pd.DatetimeIndex:
    """NYSE sessions of the standing holiday rules."""
    days = pd.date_range(first, last)
    return days[[exchange.is_session("XNYS", date(d.year, d.month, d.day)) for d in days]]


@dataclass(frozen=True)
class Market:
    prices: pd.DataFrame  # sessions x every exchange instrument
    crypto: pd.Series     # the coin's return per calendar day
    rf: pd.Series         # per session


def market(seed: int = 0, first: str = "2007-01-03", last: str = "2011-12-30") -> Market:
    rng = np.random.default_rng(seed)
    days = sessions(first, last)
    names = ETFS + STOCKS + FUNDS
    sd = np.array([0.012, 0.009, 0.004, 0.011] + [0.022] * len(STOCKS) + [0.007, 0.008, 0.003])
    moves = rng.normal(2e-4, 1.0, (len(days), len(names))) * sd
    moves[0] = 0.0
    prices = pd.DataFrame(100.0 * np.cumprod(1.0 + moves, axis=0), index=days, columns=names)
    for name, day in DELISTS.items():
        prices.loc[day:, name] = np.nan
    calendar = pd.date_range("2009-07-01", last)
    crypto = pd.Series(rng.normal(1.5e-3, 0.035, len(calendar)), index=calendar)
    rf = pd.Series(1e-4, index=days)
    rf.loc["2009-01-01":] = 2e-5
    return Market(prices, crypto, rf)


# ------------------------------------------------------------------------------ sleeve rules
def _to_come(day: pd.Timestamp) -> int:
    """Sessions of the calendar left in the month of ``day`` after it (known in advance)."""
    count, at = 0, rule.next_session(day)
    while at.month == day.month:
        count, at = count + 1, rule.next_session(at)
    return count


def _four_a_month(days: pd.DatetimeIndex) -> list[int]:
    """Positions of the sessions before sessions 1, 6, 11 and 16 of a month."""
    out, number = [], 0
    for i, day in enumerate(days):
        number = number + 1 if i and days[i - 1].month == day.month else 1
        following = rule.next_session(day) if i + 1 == len(days) else days[i + 1]
        if (number + 1 if following.month == day.month else 1) in (1, 6, 11, 16):
            out.append(i)
    return out


def _rows(days, at: list[int], values: list, names: list[str]) -> pd.DataFrame:
    return pd.DataFrame(np.reshape(values, (len(at), len(names))),
                        index=days[np.array(at, dtype=int)], columns=names)


def _inverse_vol(prices: pd.DataFrame, names: list[str], window: int) -> pd.DataFrame:
    part = prices[names]
    at = [i for i in np.flatnonzero(rule.month_end_mask(part.index)) if i >= window]
    moves = part.pct_change(fill_method=None)
    values = [1.0 / moves.iloc[i - window + 1 : i + 1].std() for i in at]
    return _rows(part.index, at, [v / v.sum() for v in values], names)


def _trend(prices: pd.DataFrame, lookback: int) -> pd.DataFrame:
    """A quarter in every ETF that rose over ``lookback`` sessions, else cash for that quarter."""
    part = prices[ETFS]
    at = [i for i in _four_a_month(part.index) if i >= lookback]
    values = [0.25 * (part.iloc[i] > part.iloc[i - lookback]).to_numpy(float) for i in at]
    return _rows(part.index, at, values, ETFS)


def _momentum(prices: pd.DataFrame, n: int) -> pd.DataFrame:
    part = prices[STOCKS]
    at = [i for i in _four_a_month(part.index) if i >= 21]
    values = []
    for i in at:
        past = (part.iloc[i] / part.iloc[i - 21] - 1.0).dropna()
        best = past.sort_values(ascending=False, kind="stable").index[:n]
        values.append(np.where(part.columns.isin(best), 1.0 / n, 0.0))
    return _rows(part.index, at, values, STOCKS)


def _month_window(days: pd.DatetimeIndex, k: int, etf: str, weight: float) -> pd.DataFrame:
    """Buy at the close of the k-th last session, sell at the last: rows one session before."""
    at, values = [], []
    for i, day in enumerate(days):
        fill = rule.next_session(day) if i + 1 == len(days) else days[i + 1]
        left = _to_come(fill)
        if left in (k, 0):
            at.append(i)
            values.append([weight if left == k and name == etf else 0.0 for name in ETFS])
    return _rows(days, at, values, ETFS)


def _january(days: pd.DatetimeIndex, hedge: float) -> pd.DataFrame:
    """Long two funds from the last session of December to that of January, short MUB ``hedge``."""
    at, values = [], []
    for i, day in enumerate(days):
        fill = rule.next_session(day) if i + 1 == len(days) else days[i + 1]
        if fill.month in (12, 1) and _to_come(fill) == 0:
            at.append(i)
            values.append([0.5, 0.5, -hedge] if fill.month == 12 else [0.0, 0.0, 0.0])
    return _rows(days, at, values, FUNDS)


def crypto_path(coin: pd.Series) -> validate.Headline:
    """A trend rule on the coin, calendar days, lag 1: half in it after 20 rising days, else
    T-bills. Its cost, 27.5 bp on the traded weight, is inside its return (twice in net_2x)."""
    signal = (coin.rolling(20).sum() > 0).astype(float) * 0.5
    weight = signal.shift(2).fillna(0.0)
    rf = pd.Series(7e-5, index=coin.index)
    pre = weight * coin + (1.0 - weight) * rf
    cost = 27.5e-4 * weight.diff().abs().fillna(0.0)
    net, net_2x = (1 + pre) * (1 - cost) - 1, (1 + pre) * (1 - 2 * cost) - 1
    daily = pd.DataFrame({"net": net, "net_2x": net_2x, "gross": pre, "excess": net - rf,
                          "excess_2x": net_2x - rf, "rf": rf, "exposure": weight,
                          "n_pos": (weight > 0).astype(float), "turnover": weight.diff().abs(),
                          "cost": cost, "pre": pre}).fillna(0.0)
    return validate.Headline("grid_average", daily, None, {}, "synthetic", 365, 1)


# ------------------------------------------------------------------------------- the inputs
def inputs_of(data: Market, end=None) -> dict[str, inputs.SleeveInput]:
    """Every input of the book, and "rb_core_no_gold" for the variant, from data through
    ``end``: each cell is a rule run through the bench engine."""
    end = data.prices.index[-1] if end is None else pd.Timestamp(end)
    prices, rf = data.prices.loc[:end], data.rf.loc[:end]
    days = prices.index
    cells = {
        "rb_core": [_inverse_vol(prices, ["SYNSPY", "SYNIEF", "SYNGLD"], w) for w in (63, 126)],
        "rb_core_no_gold": [_inverse_vol(prices, ["SYNSPY", "SYNIEF"], w) for w in (63, 126)],
        "xa_trend": [_trend(prices, n) for n in (40, 80)],
        "mom_div": [_momentum(prices, n) for n in (3, 5)],
        "tsy_eom": [_month_window(days, 2, "SYNIEF", 1.0),
                    _month_window(days, 4, "SYNTLT", 0.5)],
        "muni_cef_january": [_january(days, h) for h in (0.0, 1.0)],
    }
    out = {}
    costs = engine.Costs(bps=SLEEVE_BPS)
    for name, frames in cells.items():
        names = [n for n in prices.columns if any(n in f.columns for f in frames)]
        hold = name in ("mom_div", "muni_cef_january")
        out[name] = inputs.from_engine(
            prices[names], rf, frames, costs, start=STARTS[name],
            missing="hold" if hold else "error", delisting={"*": -0.30} if hold else None,
            close=prices[names])
    out["crypto_trend"] = inputs.crypto_input(crypto_path(data.crypto.loc[:end]), days, CRYPTO)
    return out


def rf_of(data: Market) -> Callable:
    return lambda days: data.rf.reindex(days)


def fetch(data: Market) -> Callable:
    """The ``fetch(start, end)`` of the guard over the made-up sleeves (``inputs.fetch_of``)."""
    built: dict = {}

    def adapter(name: str) -> Callable:
        def load(end):
            end = min(pd.Timestamp(end), data.prices.index[-1])
            if end not in built:
                built[end] = inputs_of(data, end)
            return built[end][name]

        return load

    return inputs.fetch_of({name: adapter(name) for name in NAMES}, rf_of(data))


def panel_of(built: dict, rf: pd.Series, end=None) -> Panel:
    """A synthetic panel of assembled inputs; results count from the first fill on."""
    end = rf.index[-1] if end is None else pd.Timestamp(end)
    data = inputs.assemble(built, rf.loc[:end], end)
    first = pd.Timestamp(rule.PARAMS["first_fill"])
    return synthetic_panel(data["prices"], data["rf"], data["extra"],
                           eval_start=first if first <= data["prices"].index[-1] else None)


def costs_of(pre) -> engine.Costs:
    """The pre-registered costs with the toy names."""
    bps = {k if k == "*" else "SYN" + k: v for k, v in pre.costs["bps"].items()}
    return engine.Costs(bps, pre.costs["borrow_bps"], pre.costs["financing_spread"])
