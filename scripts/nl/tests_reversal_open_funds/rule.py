"""The rule of reversal_open_funds: which orders are placed, and a fast second copy of the event
book for the random placements. Nothing here loads data.

Timing: every decision is taken at the close of session t from the official high, low and close of
t; its order is filled at the open of t+1 (row 1: at the close of t+1).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "reversal_open_funds.yaml").read_text())
FUNDS = [f for group in CONFIG["groups"].values() for f in group]
ORDER_COLUMNS = ["id", "symbol", "side", "weight", "priority", "signal_date", "entry_date",
                 "entry_at", "exit_at", "exit_date"]


def ibs(high: pd.DataFrame, low: pd.DataFrame, close: pd.DataFrame) -> pd.DataFrame:
    """(close - low) / (high - low); NaN where high = low or a value is missing."""
    span = high - low
    return (close - low) / span.where(span > 0)


def signals(panel) -> pd.DataFrame:
    """IBS of the panel's official bars, one row per session (the data of that session only)."""
    return ibs(panel.extra["raw_high"], panel.extra["raw_low"], panel.extra["raw_close"])


def runs(x: np.ndarray, entry_below: float, exit_above: float) -> list[tuple[int, int | None]]:
    """(signal session, session whose close orders the sale) of one fund's IBS values; the sale
    session is None while the fund is still held at the end. NaN changes nothing."""
    out: list[tuple[int, int | None]] = []
    since = None
    for d, v in enumerate(x):
        if since is None:
            if v < entry_below:
                since = d
        elif v >= exit_above:        # from the entry day's close on (d > since always)
            out.append((since, d))
            since = None
    if since is not None:
        out.append((since, None))
    return out


def orders(ibs_frame: pd.DataFrame, exit_above: float, *, start, slot: float, at: str = "open",
           entry_below: float | None = None, same_day_exit: bool = False,
           stale: pd.DataFrame | None = None) -> pd.DataFrame:
    """The order table of ``bench.events.run_events`` from decisions taken on or after ``start``.

    ``at``: "open" (the rule) or "close" (row 1, the parents' form). ``same_day_exit``: bought at
    the open and sold at the close of the same session (row 5; ``exit_above`` is then unused).
    ``stale``: True where a fund's open equals its previous close; such a fill moves to that
    day's close (row 6, a diagnostic that reads the open before choosing the fill). The priority
    of an order is its IBS (lowest served first).
    """
    entry_below = CONFIG["entry_below"] if entry_below is None else entry_below
    days = ibs_frame.index
    first = int(days.searchsorted(pd.Timestamp(start)))
    last = len(days) - 1
    rows = []
    for symbol in ibs_frame.columns:
        x = ibs_frame[symbol].to_numpy(float)[first:]
        if same_day_exit:
            found = [(t, None) for t in np.flatnonzero(x < entry_below)]
        else:
            found = runs(x, entry_below, exit_above)
        for s, d in found:
            t = first + int(s)
            if t + 1 > last:
                continue
            entry_at, exit_at = at, at
            exit_day = None
            if same_day_exit:
                exit_day, exit_at = t + 1, "close"
            elif d is not None and first + d + 1 <= last:
                exit_day = first + d + 1
            if stale is not None:
                if stale[symbol].iat[t + 1]:
                    entry_at = "close"
                if exit_day is not None and stale[symbol].iat[exit_day]:
                    exit_at = "close"
            rows.append({"id": f"{symbol}-{days[t]:%Y%m%d}", "symbol": symbol, "side": "long",
                         "weight": slot, "priority": float(x[s]), "signal_date": days[t],
                         "entry_date": days[t + 1], "entry_at": entry_at, "exit_at": exit_at,
                         "exit_date": pd.NaT if exit_day is None else days[exit_day]})
    return pd.DataFrame(rows, columns=ORDER_COLUMNS)


def decisions(panel, exit_above: float) -> pd.DataFrame:
    """What is ordered at each close, for the look-ahead probe: 1 + (1 - IBS) buy, -1 sell, 0
    nothing. One row per session."""
    x = signals(panel)
    out = pd.DataFrame(0.0, index=x.index, columns=x.columns)
    for j, symbol in enumerate(x.columns):
        values = x[symbol].to_numpy(float)
        for s, d in runs(values, CONFIG["entry_below"], exit_above):
            out.iat[s, j] = 2.0 - values[s]
            if d is not None:
                out.iat[d, j] = -1.0
    return out


def month_weights(prices: pd.DataFrame, level: float, names: list[str], start) -> pd.DataFrame:
    """``level`` split equally over those of ``names`` that have a price, set at the close of the
    last session before ``start`` (or of ``start``) and of every month's last session."""
    days = prices.index
    month = days.to_period("M")
    ends = np.r_[month[1:] != month[:-1], False]
    first = max(int(days.searchsorted(pd.Timestamp(start))) - 1, 0)
    pick = [first, *[i for i in np.flatnonzero(ends) if i > first]]
    out = pd.DataFrame(0.0, index=days[pick], columns=prices.columns)
    for day in out.index:
        have = [n for n in names if not np.isnan(prices.at[day, n])]
        out.loc[day, have] = level / len(have)
    return out


# ------------------------------------------------------------------------------ random books
def random_runs(lengths: np.ndarray, n: int, draws: int,
                rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """``draws`` random placements of runs with these ``lengths`` (sessions held) on ``n``
    decision sessions without overlap (one free session between two runs, as the rule needs):
    (signal sessions, lengths), both draws x runs."""
    k = len(lengths)
    if k == 0:
        return np.zeros((draws, 0), int), np.zeros((draws, 0), int)
    order = rng.permuted(np.tile(lengths, (draws, 1)), axis=1)
    free = n - int(lengths.sum()) - k        # each run takes its length plus one session
    if free < 0:
        raise ValueError("the runs do not fit into the window")
    cuts = np.sort(rng.integers(0, free + 1, (draws, k)), axis=1)
    before = np.concatenate([np.zeros((draws, 1), int),
                             np.cumsum(order + 1, axis=1)[:, :-1]], axis=1)
    return cuts + before, order


def fast_book(open_: np.ndarray, close: np.ndarray, rf: np.ndarray, bps: np.ndarray,
              entry: np.ndarray, leave: np.ndarray, priority: np.ndarray, *, slot: float,
              max_positions: int, max_gross: float, spread_day: float) -> np.ndarray:
    """Daily net return of many event books at once, with open fills, as ``events.run_events``.

    ``entry``, ``leave`` (books x days x funds, bool): a buy or a sale at that day's open.
    ``priority`` (same shape): lowest served first. Returns days x books.
    """
    books, days, n = entry.shape
    shares, mark = np.zeros((books, n)), np.zeros((books, n))
    nav = np.ones(books)
    out = np.zeros((days, books))
    rows = np.arange(books)[:, None]
    for i in range(days):
        value = shares * mark
        long = value.sum(axis=1)
        income = np.maximum(0.0, nav - long) * rf[i]
        financing = np.maximum(0.0, long - nav) * (rf[i] + spread_day)
        o, c = np.nan_to_num(open_[i]), close[i]
        sold = np.where(leave[:, i], shares, 0.0)
        pnl = (sold * (o - mark)).sum(axis=1)
        cost = (sold * o * bps).sum(axis=1) / 1e4
        shares = shares - sold
        want = entry[:, i] & (shares == 0)
        if want.any():
            held = (shares * mark).sum(axis=1) / nav
            room_n = max_positions - (shares != 0).sum(axis=1)
            room_g = np.floor((max_gross + 1e-12 - held) / slot + 1e-9)
            room = np.minimum(room_n, room_g)
            order = np.argsort(np.where(want, priority[:, i], np.inf), axis=1, kind="stable")
            rank = np.empty_like(order)
            rank[rows, order] = np.arange(n)
            take = want & (rank < room[:, None])
            new = np.where(take, slot * nav[:, None] / np.where(o > 0, o, 1.0), 0.0)
            cost += (new * o * bps).sum(axis=1) / 1e4
            shares = shares + new
            mark = np.where(take, o, mark)
        seen = np.where(np.isnan(c), mark, c)
        pnl += (shares * (seen - mark)).sum(axis=1)
        mark = seen
        pre = nav + pnl + income - financing
        out[i] = (pre - cost) / nav - 1.0
        nav = pre - cost
    return out
