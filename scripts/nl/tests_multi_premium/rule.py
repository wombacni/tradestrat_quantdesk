"""The frozen book of multi_premium (prereg/multi_premium.md, C17) as a bench signal.

Timing. Everything is dated by the close at which it is known. A row of the returned frame is
decided at the close of t and filled by the engine at the close of t+1 (lag 1); d is the first
session of a month, so the shares for d are decided in the row dated d-1.

``panel.extra`` (made by ``inputs.assemble``; one "input" per sleeve or overlay run):

    net[t]        net return of each input from the close of t-1 to the close of t, NaN before
    orders|x|i    order rows of cell i of input x, dated t
    held|x|i      weights of cell i of input x AFTER the close of t, a fill of that day included

``panel.prices`` is only read for its dates. The first order is decided at the close of the last
session before ``first_fill``; nothing exists before it.

Row dated t: share x weights, summed over the sleeves, plus multiple x weights of the overlays,
netted per instrument. A sleeve or overlay with an order at t enters with its order row, the
others with their weights after the close of t. The share is c if a reset is decided at t, else
the share after the close of t. A row is written on a reset, on an overlay's order and on the order
of a sleeve that has a share.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import timedelta

import numpy as np
import pandas as pd
from bench import sleeves
from bench.sleeves import _targets  # sigma, floor, budgets, caps and remainder of one decision

from quantdesk.feeds import calendar as exchange
from tests_multi_premium import PARAMS


# ------------------------------------------------------------------------------------ roster
@dataclass(frozen=True)
class Slot:
    """One sleeve of the roster.

    ``holds``: the input whose positions fill the slot (None: the slot stays in T-bills).
    ``sized_by``: the input whose net returns give its sigma (None: the sleeve is absent)."""

    budget: float
    cap: float | None
    holds: str | None
    sized_by: str | None


@dataclass(frozen=True)
class Roster:
    """``slots``: the sleeves; ``remainder``: the one that takes what exceeds a cap;
    ``overlays``: name to (input, multiple); ``zeroed``: input to instruments that are held in
    T-bills instead."""

    slots: Mapping[str, Slot]
    remainder: str
    overlays: Mapping[str, tuple[str, float]]
    zeroed: Mapping[str, tuple[str, ...]] = field(default_factory=dict)


def all_in() -> Roster:
    """The pre-registered roster: every sleeve and both overlays, whatever their tests say."""
    slots = {name: Slot(float(one["budget"]), one.get("cap"), name, name)
             for name, one in PARAMS["sleeves"].items()}
    overlays = {name: (name, float(multiple)) for name, multiple in PARAMS["overlays"].items()}
    return Roster(slots, PARAMS["remainder"], overlays)


# ---------------------------------------------------------------------------------- calendar
def next_session(day: pd.Timestamp) -> pd.Timestamp:
    """The first NYSE session after ``day`` by the standing holiday rules (known in advance)."""
    out = day.date() + timedelta(days=1)
    while not exchange.is_session("XNYS", out):
        out += timedelta(days=1)
    return pd.Timestamp(out)


def month_end_mask(dates: pd.DatetimeIndex) -> np.ndarray:
    """True on the last session of each month. Inside the data the next date of the data says so;
    after its last date the exchange calendar does, so a data set cut there decides the same."""
    following = dates[1:].append(pd.DatetimeIndex([next_session(dates[-1])]))
    return np.asarray(following.to_period("M") != dates.to_period("M"))


def first_decision(dates: pd.DatetimeIndex, first_fill) -> int | None:
    """Position of the session whose close decides the first order (the one before
    ``first_fill``); None if the data ends before it."""
    first = pd.Timestamp(first_fill)
    at = int(dates.searchsorted(first)) - 1
    if at < 0:
        raise ValueError(f"the data starts on or after the first fill {first.date()}")
    following = dates[at + 1] if at + 1 < len(dates) else next_session(dates[at])
    if at + 1 == len(dates) and following < first:
        return None
    if following != first:
        raise ValueError(f"the first fill {first.date()} is not the next session of the data")
    if dates[at].to_period("M") == first.to_period("M"):
        raise ValueError(f"the first fill {first.date()} is not the first session of its month")
    return at


# ------------------------------------------------------------------------------------ shares
@dataclass(frozen=True)
class SharePath:
    after: pd.DataFrame    # date x sleeve: shares in force after each close
    targets: pd.DataFrame  # c of every decision, dated d-1
    resets: pd.DataFrame   # c where the shares are reset, dated d-1
    traded: pd.DataFrame   # c minus the drifted share, dated the fill day d


def share_path(net: pd.DataFrame, moves: pd.DataFrame, budgets: Mapping[str, float],
               caps: Mapping[str, float], remainder: str, window: int,
               start: int | None) -> SharePath:
    """Shares from the first decision ``start`` on (a position in ``net``; None: never).

    ``net``: returns that give sigma, NaN before a sleeve exists. ``moves``: returns that make the
    shares drift (the same frame for the book itself). c is computed by the bench's ``_targets``
    at the close of ``start`` and of every month end after it, from returns through that day; it
    is compared with the share after that close and filled one session later. At ``start`` the
    shares are set whatever the band says. Between fills share (1 + r) / (1 + sum(share r)).

    Not ``bench.sleeves.sleeve_shares``: that one starts as soon as any sleeve has enough returns.
    """
    names = list(net.columns)
    if list(moves.columns) != names or not moves.index.equals(net.index):
        raise ValueError("moves needs the dates and columns of net")
    values = net.to_numpy(dtype=float)
    drift = np.nan_to_num(moves.to_numpy(dtype=float))
    budget = np.array([float(budgets[n]) for n in names])
    cap = np.array([float(np.inf if caps.get(n) is None else caps[n]) for n in names])
    core = names.index(remainder)
    ends = month_end_mask(net.index)
    after = np.zeros_like(values)
    share, pending = np.zeros(len(names)), None
    decided, targets, resets, filled, traded = [], [], [], [], []
    for i in range(len(values) if start is None else start, len(values)):
        if i > start:
            growth = 1.0 + share @ drift[i]
            share = share * (1.0 + drift[i]) / growth if growth > 0 else share * np.nan
        if pending is not None:  # decided at the last close, filled at this one
            filled.append(i)
            traded.append(pending - share)
            share, pending = pending, None
        after[i] = share
        if i != start and not ends[i]:
            continue
        c = _targets(values[: i + 1], budget, cap, core, window, int(PARAMS["min_returns"]),
                     float(PARAMS["vol_floor"]), int(PARAMS["days_per_year"]))
        reset = i == start or not (np.abs(c - share) <= float(PARAMS["band"])).all()
        pending = c if reset else None
        decided.append(i)
        targets.append(c)
        resets.append(reset)

    def frame(rows, at) -> pd.DataFrame:
        return pd.DataFrame(np.reshape(rows, (len(at), len(names))),
                            index=net.index[np.array(at, dtype=int)], columns=names)

    every = frame(targets, decided)
    return SharePath(pd.DataFrame(after, index=net.index, columns=names), every,
                     every[np.array(resets, dtype=bool)], frame(traded, filled))


def shares_of(panel, roster: Roster, vol: str) -> SharePath:
    """The share path of the book. A slot held in T-bills is sized by its ``sized_by`` returns and
    drifts with the T-bill return."""
    dates = panel.prices.index
    net = panel.extra["net"]
    if not net.index.equals(dates):
        raise ValueError("extra['net'] must be on the dates of the prices")
    sigma, moves = {}, {}
    for name, slot in roster.slots.items():
        sigma[name] = net[slot.sized_by] if slot.sized_by else pd.Series(np.nan, index=dates)
        if slot.holds:
            moves[name] = net[slot.holds]
        else:
            moves[name] = panel.rf if slot.sized_by else pd.Series(0.0, index=dates)
    return share_path(
        pd.DataFrame(sigma, index=dates), pd.DataFrame(moves, index=dates),
        {n: s.budget for n, s in roster.slots.items()},
        {n: s.cap for n, s in roster.slots.items()}, roster.remainder,
        int(PARAMS["vol_windows"][vol]), first_decision(dates, PARAMS["first_fill"]))


# ------------------------------------------------------------------------------ sleeve state
def cells_of(extra: Mapping, name: str) -> list[tuple[pd.DataFrame, pd.DataFrame]]:
    """(order rows, weights after each close) of every cell of input ``name``."""
    out = []
    while f"held|{name}|{len(out)}" in extra:
        out.append((extra[f"orders|{name}|{len(out)}"], extra[f"held|{name}|{len(out)}"]))
    if not out:
        raise KeyError(f"the panel has no input {name!r}")
    return out


def average_state(cells: list[tuple[pd.DataFrame, pd.DataFrame]],
                  zeroed: tuple[str, ...] = ()) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(order rows, weights after each close) of a grid average (C17.3).

    On a day on which any cell orders, the order row is the mean over all cells of: the order row
    where the cell orders, else its weights after that close. ``zeroed`` instruments are 0 in both.
    """
    orders = [own.dropna(how="all") for own, _ in cells]
    days = pd.DatetimeIndex([])
    for own in orders:
        if len(own):
            days = days.union(own.index)
    parts = []
    for own, (_, held) in zip(orders, cells, strict=True):
        part = held.loc[days].copy()
        if len(own):
            part.loc[own.index] = own.reindex(columns=held.columns, fill_value=0.0).to_numpy()
        parts.append(part)
    out = sum(parts) / len(parts), sum(held for _, held in cells) / len(cells)
    for frame in out:
        for name in frame.columns.intersection(list(zeroed)):
            frame[name] = frame[name] * 0.0  # keeps a missing value missing
    return out


# -------------------------------------------------------------------------------------- book
def book_rows(panel, roster: Roster, vol: str = "sd_252", overlays: str = "with",
              max_gross: float | None = None) -> pd.DataFrame:
    """The order rows of the book (module text), netted and capped by ``bench.sleeves.book``.
    ``max_gross``: another cap, only to see on which rows the pre-registered one binds."""
    if overlays not in ("with", "without"):
        raise ValueError(f'overlays is "with" or "without", got {overlays!r}')
    dates = panel.prices.index
    path = shares_of(panel, roster, vol)
    start = first_decision(dates, PARAMS["first_fill"])
    held, orders, multiples = {}, {}, {}
    for name, slot in roster.slots.items():
        if slot.holds is None:  # T-bills: no instrument, no order
            held[name] = pd.DataFrame(index=dates)
            orders[name] = pd.DataFrame(index=pd.DatetimeIndex([]))
            continue
        orders[name], held[name] = average_state(cells_of(panel.extra, slot.holds),
                                                 roster.zeroed.get(slot.holds, ()))
    if overlays == "with":
        for name, (source, multiple) in roster.overlays.items():
            own, weights = average_state(cells_of(panel.extra, source),
                                         roster.zeroed.get(source, ()))
            # not scaled by a share, so the start of the book has to be applied to its orders
            orders[name] = own.iloc[:0] if start is None else own.loc[dates[start] :]
            held[name], multiples[name] = weights, multiple
    return sleeves.book(held, path.after, path.resets, orders, multiples,
                        float(PARAMS["max_gross"] if max_gross is None else max_gross))


def signal(panel, roster: str = "all_in", vol: str = "sd_252",
           overlays: str = "with") -> pd.DataFrame:
    """The bench signal of the pre-registered grid: roster all_in, vol sd_252 or sd_756, overlays
    with or without. Other rosters are report extras: ``variants.signal_of``."""
    if roster != "all_in":
        raise ValueError(f"the pre-registered grid has the roster all_in only, got {roster!r}")
    return book_rows(panel, all_in(), vol, overlays)
