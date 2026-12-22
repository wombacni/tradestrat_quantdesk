"""The frozen rule of ``crypto_trend``: Donchian ensemble on crypto, long or cash.

Text: ``docs/research/next-level/prereg/crypto_trend.md`` (binding) and rulings C4 in
``CLARIFICATIONS.md`` (and C10). Constants: ``config/research/crypto_trend.yaml``. The nine cells
are ``signal(panel, n)``; ``benchmark(panel)`` is the same book with the state always 1 and decides.
``benchmark_same_start(panel, n)`` is a registered extra, no evidence (C10.3).

Timing. Row d of the panel is the UTC day that has ENDED: its close is the price at 24:00 UTC of
d. A weights row dated d uses closes through d, is filled at the close of d+1 (lag 1) and earns from
d+2. Nothing here reads a row after the one it decides on.

Sizing of a cell and coin: target = share x state x min(0.25 / v, 1), with v the sample sd (ddof 1)
of the last 90 daily returns x sqrt(365). A cell needs n closes and 90 returns, until then the coin
is 0.

Readings of the points the text leaves open, each in one place:

- the state machine: :func:`donchian_state`
- the volatility: :func:`volatility`
- self-computed drift (C4.2), the band, the full book of a row: :func:`book`
- orders only on a day with a trade, and the delisting return: the two settings in the config file
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from numpy.lib.stride_tricks import sliding_window_view

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "research" / "crypto_trend.yaml"

SETTINGS = yaml.safe_load(CONFIG.read_text())
VOL_DAYS = int(SETTINGS["vol_days"])
DAYS_PER_YEAR = int(SETTINGS["days_per_year"])
VOL_TARGET = float(SETTINGS["vol_target"])
CAP = float(SETTINGS["weight_cap"])
BAND = float(SETTINGS["band"])
COIN_SHARE = {k: float(v) for k, v in SETTINGS["coin_share"].items()}
ORDERS_NEED_A_TRADE = bool(SETTINGS["orders_need_a_trade"])
DELISTING = {"*": float(SETTINGS["delisting_return"])}  # for the engine: any coin that stops
SYNTHETIC_PREFIX = "SYN"  # made-up panels name their instruments "SYNBTC", ...


def coin_share(name: str) -> float:
    """Share of the sleeve that the coin ``name`` gets (a "SYN" prefix is ignored)."""
    key = name.removeprefix(SYNTHETIC_PREFIX)
    if key not in COIN_SHARE:
        raise ValueError(f"no coin share for {name!r} in {CONFIG.name}")
    return COIN_SHARE[key]


def donchian_state(close: np.ndarray, n: int) -> np.ndarray:
    """State (0 or 1) of the Donchian rule of length ``n`` on one coin's carried closes.

    ``close[0]`` is the coin's first close; no channel (state 0) before the n-th close. Up, Down are
    the max and min of the last n closes including today, Mid their mean. Out: enter if
    close = Up, stop = Mid of that day (no exit check on that day). In: first leave if
    close(t) <= stop(t), else stop(t+1) = max(stop(t), Mid(t)). One change a day at most, so
    after leaving on t the next entry is possible on t+1.
    """
    x = np.asarray(close, dtype=float)
    state = np.zeros(len(x), dtype=np.int8)
    if len(x) < n:
        return state
    windows = sliding_window_view(x, n)
    up = windows.max(axis=1)
    mid = (up + windows.min(axis=1)) / 2.0
    inside, stop = False, np.nan
    for i in range(n - 1, len(x)):
        c, j = x[i], i - n + 1
        if not inside:
            if c >= up[j]:
                inside, stop = True, mid[j]
        elif c <= stop:
            inside = False
        else:
            stop = max(stop, mid[j])
        state[i] = inside
    return state


def volatility(close: np.ndarray, days: int = VOL_DAYS) -> np.ndarray:
    """Annualised volatility at each close: sample sd (ddof 1) of the last ``days`` daily returns
    times sqrt(365); NaN until there are ``days`` returns. A day without a trade has return 0."""
    x = np.asarray(close, dtype=float)
    out = np.full(len(x), np.nan)
    if len(x) > days:
        returns = x[1:] / x[:-1] - 1.0
        out[days:] = sliding_window_view(returns, days).std(axis=1, ddof=1) * np.sqrt(DAYS_PER_YEAR)
    return out


def cell_targets(prices: pd.DataFrame, n: int | None,
                 *, always_in: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    """``(state, target)`` per day and coin, from closes up to that day.

    ``n=None`` is the benchmark: state 1 whenever the coin has 90 returns. A cell of length n also
    needs n closes; with ``always_in`` it keeps that start but holds throughout (the extra
    benchmark). ``state`` is 0 while the cell is not eligible. The first close of a coin is its
    first day with a price; after it, days without a trade carry the last close.
    """
    if n is not None and (int(n) != n or n < 2):
        raise ValueError(f"n must be a whole number of at least 2, got {n!r}")
    state = np.zeros(prices.shape)
    target = np.zeros(prices.shape)
    for j, name in enumerate(prices.columns):
        series = prices[name]
        traded = series.notna().to_numpy()
        if not traded.any():
            continue
        first = int(np.argmax(traded))
        close = series.iloc[first:].ffill().to_numpy(dtype=float)
        v = volatility(close)
        eligible = ~np.isnan(v)
        hold = n is None or always_in
        raw = np.ones(len(close)) if hold else donchian_state(close, int(n))
        if n is not None:
            eligible &= np.arange(len(close)) >= n - 1
        eff = np.where(eligible, raw, 0.0)
        # v == 0 (90 identical closes): the cap applies
        size = np.minimum(np.divide(VOL_TARGET, v, out=np.full(len(v), CAP), where=v > 0), CAP)
        state[first:, j] = eff
        target[first:, j] = coin_share(name) * eff * size
    return (pd.DataFrame(state, index=prices.index, columns=prices.columns),
            pd.DataFrame(target, index=prices.index, columns=prices.columns))


@dataclass(frozen=True)
class Book:
    """One cell's book. ``rows`` is the signal (decision date x coin, full book on order days only);
    ``held`` the self-computed weight at the close of each day, after any fill of that day."""

    rows: pd.DataFrame
    held: pd.DataFrame
    state: pd.DataFrame
    target: pd.DataFrame
    triggered: pd.DataFrame  # which coin's order made the row


def book(panel, n: int | None, *, always_in: bool = False) -> Book:
    """The order rows of a cell, with the weights the cell computes for itself.

    Drift (C4.2): a row dated d fills at the close of d+1 at the row's weights; from d+2 on the
    weights drift with returns, w (1 + r) / (1 + sum(w r)); T-bill income and costs are ignored. A
    coin without a price on the fill day is not filled and keeps its drifted weight (as in the
    engine). Decision at the close of d: a coin orders when its state changes or
    |target - held| > 0.2 x target; the row then holds its target, the other coins their drifted
    weight at the close of d (the one-day difference is traded and costed).
    """
    prices = panel.prices
    state, target = cell_targets(prices, n, always_in=always_in)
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
    w = np.zeros(n_coins)
    before = np.zeros(n_coins)
    pending = None
    for t in range(n_days):
        if t:
            w = w * (1.0 + returns[t]) / (1.0 + w @ returns[t])
        if pending is not None:  # the row decided yesterday fills at today's close
            w = np.where(traded[t], pending, w)
            pending = None
        held[t] = w
        wants = (st[t] != before) | (np.abs(tg[t] - w) > BAND * tg[t])
        if ORDERS_NEED_A_TRADE:
            wants &= traded[t]
        if wants.any():
            pending = np.where(wants, tg[t], w)
            rows.append(pending)
            days.append(t)
            triggered[t] = wants
        before = st[t]

    def frame(values, index) -> pd.DataFrame:
        return pd.DataFrame(values, index=index, columns=prices.columns)

    return Book(
        rows=frame(np.array(rows).reshape(len(rows), n_coins), prices.index[days]),
        held=frame(held, prices.index), state=state, target=target,
        triggered=frame(triggered, prices.index),
    )


def signal(panel, n: int) -> pd.DataFrame:
    """Weights rows of the cell with channel length ``n`` (the engine fills them at lag 1)."""
    return book(panel, n).rows


def benchmark(panel) -> pd.DataFrame:
    """The same coins with the same volatility sizing, band and costs, state always 1."""
    return book(panel, None).rows


def benchmark_same_start(panel, n: int) -> pd.DataFrame:
    """Extra, no evidence (C10.3): state always 1, but starting together with trend cell ``n``
    (n closes and 90 returns). For n up to 90 it is the benchmark itself."""
    return book(panel, n, always_in=True).rows
