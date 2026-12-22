"""A book of frozen rules, the sleeves (prereg/multi_premium.md, steps 1 to 5). Pure functions.

Every frame is dated by the close at which its content is known:

    net[t]     a sleeve's net return from the close of t-1 to the close of t
    rows[t]    a sleeve's order decided at the close of t, filled at the close of t+1
    held[t]    its weights after the close of t, a fill of that day included. This is NOT
               engine ``Result.held``, whose row t holds the weights at the start of day t
    book[t]    the book's order; ``engine.run_weights(lag=1)`` fills it at the close of t+1

Shares: d is the first session of a month. The targets c use ``net`` through d-1 and are compared
with the shares after the close of d-1; a reset fills at the close of d, so it belongs to the book
row dated d-1 (``Shares.resets`` and ``Shares.targets`` are dated d-1).

What the book row dated t uses:
    a sleeve or overlay with an order at t    its order row dated t (``orders``)
    every other one                           its weights after the close of t (``held``): the
                                              drifted weights at the fill are not known at t
    a sleeve's share                          c if a reset is decided at t, else the share after
                                              the close of t

In a bench signal take the prices from ``panel.prices`` and the net returns (:func:`net_table`)
and order rows (order days only) from ``panel.extra``, so that guard and probe can cut them::

    shares = sleeve_shares(panel.extra["net"], budgets, caps, "core", window=252)
    state = {name: sleeve_state(panel.extra[name], panel.prices) for name in names}
    return book({n: s[1] for n, s in state.items()}, shares.after, shares.resets,
                {n: s[0] for n, s in state.items()}, overlays={"tsy_eom": 0.5})

A sleeve given only by its net return (crypto) is one instrument whose price is
``series.levels(net)`` and whose one order row holds 1.0; name it ``CRYPTO_SLEEVE``, to which
terms.yaml gives 0 bps.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import NamedTuple

import numpy as np
import pandas as pd

from .engine import read_targets


class Shares(NamedTuple):
    after: pd.DataFrame    # date x sleeve: shares in force after each close
    resets: pd.DataFrame   # the new shares c, dated d-1, months with a reset only
    targets: pd.DataFrame  # c of every month, dated d-1


def net_table(returns: Mapping[str, pd.Series], dates: pd.DatetimeIndex) -> pd.DataFrame:
    """The sleeves' daily net returns on the book's ``dates``, NaN before a sleeve starts.

    Refuses returns on other dates (compound them onto ``dates`` first) and holes: a date without
    a return after the sleeve's first one, so also a series that stops early.
    """
    out = {}
    for name, series in returns.items():
        other = series.index.difference(dates)
        if len(other):
            raise ValueError(f"{name}: returns on {len(other)} date(s) not in the calendar, "
                             f"first {other[0]}")
        column = series.reindex(dates).astype(float)
        hole = column.isna() & column.notna().cummax()
        if hole.any():
            raise ValueError(f"{name}: no return on {hole.idxmax().date()} after its start")
        out[name] = column
    return pd.DataFrame(out, index=dates)


def _month_ends(dates: pd.DatetimeIndex) -> np.ndarray:
    """Mask of the last session of each month. After the last date the next weekday stands in
    for the next session, so that nothing depends on data that is not there yet."""
    following = dates[1:].append(pd.DatetimeIndex([dates[-1] + pd.offsets.BDay(1)]))
    return np.asarray(following.to_period("M") != dates.to_period("M"))


def _targets(history: np.ndarray, budget: np.ndarray, cap: np.ndarray, remainder: int,
             window: int, min_obs: int, vol_floor: float, ppy: int) -> np.ndarray:
    """c of one decision date from the returns known then (date x sleeve)."""
    raw = np.zeros(history.shape[1])
    for k in range(history.shape[1]):
        x = history[:, k]
        x = x[~np.isnan(x)][-window:]
        if len(x) >= min_obs:
            raw[k] = budget[k] / max(vol_floor, np.sqrt(ppy) * x.std(ddof=1))
    if not raw.any():
        return raw
    c = raw / raw.sum()
    over = np.maximum(c - cap, 0.0)
    c = c - over
    if raw[remainder] > 0:  # an absent remainder sleeve takes nothing: that part stays in cash
        c[remainder] += over.sum()
    return c


def sleeve_shares(net: pd.DataFrame, budgets: Mapping[str, float], caps: Mapping[str, float],
                  remainder: str, window: int, min_obs: int = 252, vol_floor: float = 0.06,
                  band: float = 0.02, ppy: int = 252) -> Shares:
    """Inverse-volatility shares with monthly resets.

    ``net``: date x sleeve, NaN before a sleeve exists. sigma = max(vol_floor, sqrt(ppy) x sample
    sd of the last ``window`` returns); a sleeve with fewer than ``min_obs`` returns is absent.
    raw = budget / sigma, c = raw / sum; what exceeds a cap goes to ``remainder`` (cash if that
    sleeve is itself absent). Between resets a share drifts with (1 + r_k) / (1 + sum share r).
    All shares are reset to c when any |c - share| > ``band``.

    A NaN after a sleeve's start is skipped in sigma and counts as 0 in the drift. Only the
    look-ahead probe should produce one: build ``net`` with :func:`net_table`, which refuses it.
    """
    index = net.index
    if not (isinstance(index, pd.DatetimeIndex) and len(index) and index.is_unique
            and index.is_monotonic_increasing):
        raise ValueError("net needs sorted, unique dates")
    names = list(net.columns)
    if set(budgets) != set(names) or not all(budgets[n] > 0 for n in names):
        raise ValueError(f"budgets: one number > 0 for each of {names}")
    if remainder not in names or remainder in caps or set(caps) - set(names):
        raise ValueError("remainder is a sleeve without a cap; caps name sleeves")
    if not 2 <= min_obs <= window:
        raise ValueError("need 2 <= min_obs <= window")
    values = net.to_numpy(dtype=float)
    moves = np.nan_to_num(values)
    decide = _month_ends(index)
    budget = np.array([float(budgets[n]) for n in names])
    cap = np.array([float(caps.get(n, np.inf)) for n in names])
    share, pending = np.zeros(len(names)), None
    after = np.zeros_like(values)
    rows, targets, is_reset = [], [], []
    for i in range(len(index)):
        if i:
            growth = 1.0 + share @ moves[i]
            share = share * (1.0 + moves[i]) / growth if growth > 0 else share * np.nan
        if pending is not None:  # the reset decided yesterday fills at this close
            share, pending = pending, None
        after[i] = share
        if decide[i]:
            c = _targets(values[: i + 1], budget, cap, names.index(remainder), window, min_obs,
                         vol_floor, ppy)
            reset = not (np.abs(c - share) <= band).all()
            pending = c if reset else None
            rows.append(i)
            targets.append(c)
            is_reset.append(reset)
    every = pd.DataFrame(np.reshape(targets, (len(rows), len(names))),
                         index=index[np.array(rows, dtype=int)], columns=names)
    return Shares(pd.DataFrame(after, index=index, columns=names),
                  every[np.array(is_reset, dtype=bool)], every)


def drifted(rows: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    """A rule's weights after each close, from its order rows (each filled one day later):
    w (1 + r) / (1 + sum(w r)) between orders, costs and interest ignored (prereg/README.md).

    An instrument that stopped trading stays in the weights until the next order, which the
    engine then skips: run a book with such instruments with ``missing="hold"``.
    """
    names = list(prices.columns)
    positions, values = read_targets(rows, prices.index, names, "order rows")
    filled = prices.ffill()
    ret = (filled / filled.shift(1) - 1.0).where(prices.notna()).fillna(0.0).to_numpy(float)
    fills = {p + 1: row for p, row in zip(positions, values, strict=True)}
    w = np.zeros(len(names))
    out = np.zeros_like(ret)
    for i in range(len(ret)):
        growth = 1.0 + w @ ret[i]
        w = w * (1.0 + ret[i]) / growth if growth > 0 else w * np.nan
        w = fills.get(i, w)
        out[i] = w
    return pd.DataFrame(out, index=prices.index, columns=names)


def sleeve_state(cells: pd.DataFrame | Sequence[pd.DataFrame],
                 prices: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(order rows, weights after each close) of one sleeve, the inputs of :func:`book`.

    Several cells give their grid average as equal sub-accounts: on a day when any cell orders,
    the average's order is the mean of the orders of the cells that have one and the weights
    after that close of the others.
    """
    frames = [cells] if isinstance(cells, pd.DataFrame) else list(cells)
    held = [drifted(frame, prices) for frame in frames]
    orders = [frame.dropna(how="all").reindex(columns=prices.columns, fill_value=0.0)
              for frame in frames]
    days = pd.DatetimeIndex([])
    for own in orders:
        if len(own):
            days = days.union(own.index)
    parts = []
    for own, weights in zip(orders, held, strict=True):
        part = weights.loc[days].copy()
        if len(own):
            part.loc[own.index] = own.to_numpy(dtype=float)
        parts.append(part)
    return sum(parts) / len(parts), sum(held) / len(held)


def _overlay_factor(base: np.ndarray, extra: np.ndarray, max_gross: float) -> float:
    """The largest f in [0, 1] with sum |base + f extra| <= max_gross (0 if there is none).
    The sum is convex and piecewise linear in f, with kinks where a position changes sign."""
    def gross(f):
        return np.abs(base + f * extra).sum()

    if gross(1.0) <= max_gross + 1e-12:
        return 1.0
    kinks = -base[extra != 0] / extra[extra != 0]
    points = np.unique(np.concatenate([[0.0, 1.0], kinks[(kinks > 0) & (kinks < 1)]]))
    for low, high in zip(points[-2::-1], points[:0:-1], strict=True):
        if gross(low) <= max_gross:
            return float(low + (max_gross - gross(low)) / (gross(high) - gross(low))
                         * (high - low))
    return 0.0


def book(held: Mapping[str, pd.DataFrame], shares: pd.DataFrame, resets: pd.DataFrame,
         orders: Mapping[str, pd.DataFrame], overlays: Mapping[str, float] | None = None,
         max_gross: float = 1.3) -> pd.DataFrame:
    """Order rows of the whole book, for ``engine.run_weights`` with lag 1 (timing: module text).

    Sleeves are the columns of ``shares`` (``Shares.after``; ``resets``: ``Shares.resets``); each
    enters with share x weights. ``overlays``: ``{name: multiple}``, not scaled by shares; if the
    sum of |w| after netting would exceed ``max_gross``, one factor in [0, 1] scales all of them.
    ``held`` and ``orders`` (see :func:`sleeve_state`) have an entry per sleeve and overlay.

    Weights are netted per instrument, so costs fall on the net trade. A row is written on a
    reset, on an overlay's order, and on the order of a sleeve that has a share.
    """
    overlays = dict(overlays or {})
    sleeves = list(shares.columns)
    names = sleeves + list(overlays)
    if len(set(names)) != len(names) or set(held) != set(names) or set(orders) != set(names):
        raise ValueError(f"held and orders need exactly the entries {names}")
    dates = shares.index
    instruments = list(dict.fromkeys(c for name in names for c in held[name].columns))
    weights, rows = {}, {}
    for name in names:
        if not held[name].index.equals(dates):
            raise ValueError(f"held[{name!r}] must be on the dates of shares")
        weights[name] = held[name].reindex(columns=instruments, fill_value=0.0).to_numpy(float)
        positions, values = read_targets(orders[name], dates, instruments, f"orders of {name}")
        rows[name] = dict(zip(positions, values, strict=True))
    used = shares.to_numpy(dtype=float, copy=True)
    reset_days = dates.get_indexer(resets.index)
    if (reset_days < 0).any():
        raise ValueError("resets: dates that shares does not have")
    used[reset_days] = resets[sleeves].to_numpy(dtype=float)
    days = set(reset_days)
    for k, name in enumerate(sleeves):
        days |= {p for p in rows[name] if used[p, k] != 0}
    for name in overlays:
        days |= set(rows[name])
    days = np.array(sorted(days), dtype=int)
    out = np.zeros((len(days), len(instruments)))
    for i, p in enumerate(days):
        now = {name: rows[name].get(p, weights[name][p]) for name in names}
        base, extra = np.zeros(len(instruments)), np.zeros(len(instruments))
        for k, name in enumerate(sleeves):
            base += used[p, k] * now[name]
        for name, multiple in overlays.items():
            extra += multiple * now[name]
        out[i] = base + _overlay_factor(base, extra, max_gross) * extra
    return pd.DataFrame(out, index=dates[days], columns=instruments)
