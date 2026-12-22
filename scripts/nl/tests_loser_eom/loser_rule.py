"""``loser_eom``: the frozen rule (prereg/loser_eom.md with clarifications C5 and C11). No tuning.

Calendar: tau(m) is the last PLANNED NYSE session of month m (``nyse_calendar``) and sessions are
counted back on that planned calendar, never on the rows that happen to follow. Window ``w9_4``
earns tau-9 .. tau-4 (from May 2024: tau-8 .. tau-3), ``w8_3`` one session later throughout.

Timing (lag 1): the entry order fills at the close of the session before the first earning
session, the exit order at the close of the last earning session. A weights row is dated the
session before its fill and uses nothing after it. Rows exist for entries and exits only; an exit
row is all zeros. If a planned decision day is not a row of the data (a closure nobody could
foresee), the row is dated the last day before it and the engine fills at the next open session.

Book: S = last session of the previous month. Eligible at S: member, raw close > 5 USD, 253
closes, closes at S-21 and S-252, 60-session median dollar volume > 20M USD. Losers: the
floor(N/10) or floor(N/5) lowest P(S-21)/P(S-252) - 1, ties by ticker. Of those, the names with a
close on the decision day F-1; weights (proportional to the median dollar volume through S, or
equal) are normalised over them and set at the entry only. Short 1.0 NAV losers, long 1.0 SPY.

Nothing is loaded from disk except ``config/research/loser_eom.yaml``. The panel needs ``prices``
(with the hedge) and ``extra`` of ``loser_data.fetch``.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MOM_DIV = ROOT / "scripts" / "nl" / "tests_mom_div"  # reused, not edited
for _p in (str(HERE), str(ROOT), str(MOM_DIV)):
    if _p not in sys.path:
        sys.path.append(_p)

import nyse_calendar  # noqa: E402

RULE = yaml.safe_load((ROOT / "config" / "research" / "loser_eom.yaml").read_text())
WINDOWS = tuple(k for k in RULE["window"] if k != "change_month")
BUCKETS = tuple(RULE["buckets"])
WEIGHTINGS = ("dollar_volume", "equal")
HEDGE = RULE["hedge"]
#: which extra of the panel holds which dollar volume (clarification C11)
VOLUME_EXTRA = {"traded": "dollar_volume_traded", "adjusted": "dollar_volume"}
DECIDING_VOLUME = RULE["dollar_volume"]["deciding"]
BESIDE_VOLUME = RULE["dollar_volume"]["beside"]


# ------------------------------------------------------------------------------- the calendar
@dataclass(frozen=True)
class Month:
    """The window of one calendar month on the planned calendar."""

    month: pd.Period
    tau: pd.Timestamp
    entry_decision: pd.Timestamp  # date of the entry row (F-1)
    entry_fill: pd.Timestamp      # F: the session before the first earning session
    earning: tuple[pd.Timestamp, ...]
    exit_decision: pd.Timestamp
    exit_fill: pd.Timestamp       # the last earning session


def offsets(month: pd.Period, window: str) -> tuple[int, int]:
    """``(k_first, k_last)``: the window earns the sessions tau-k_first .. tau-k_last."""
    if window not in WINDOWS:
        raise ValueError(f"window must be one of {WINDOWS}, got {window!r}")
    change = pd.Period(RULE["window"]["change_month"], freq="M")
    part = "from_change" if month >= change else "before"
    first, last = RULE["window"][window][part]
    return int(first), int(last)


@cache
def month_window(month: pd.Period, window: str) -> Month:
    start = month.start_time
    sessions = nyse_calendar.planned_sessions(start, start + pd.offsets.MonthEnd(0))
    tau = len(sessions) - 1
    k_first, k_last = offsets(month, window)
    first, last = tau - k_first, tau - k_last
    if first - 2 < 0 or last < first:
        raise ValueError(f"{month}: the window {window} does not fit into {len(sessions)} "
                         "sessions")
    return Month(month=month, tau=sessions[tau], entry_decision=sessions[first - 2],
                 entry_fill=sessions[first - 1], earning=tuple(sessions[first : last + 1]),
                 exit_decision=sessions[last - 1], exit_fill=sessions[last])


def row_of(days: pd.DatetimeIndex, planned: pd.Timestamp) -> int | None:
    """Position of the data row of a planned decision day; None if the data does not reach it.
    A planned day that turned out closed gives the last row before it."""
    if planned > days[-1]:
        return None
    i = int(days.searchsorted(planned, side="right")) - 1
    return i if i >= 0 else None


def formation_row(days: pd.DatetimeIndex, month: pd.Period) -> int | None:
    """Position of S: the last row before the month."""
    i = int(days.searchsorted(month.start_time, side="left")) - 1
    return i if i >= 0 else None


# ------------------------------------------------------------------------------- the market
@dataclass
class Market:
    """The panel as arrays (day x stock)."""

    days: pd.DatetimeIndex
    names: np.ndarray      # store tickers
    close: np.ndarray      # adjusted (total return)
    raw: np.ndarray        # as traded
    dollar: np.ndarray     # dollar volume of the day, the version asked for
    member: np.ndarray     # bool
    count: np.ndarray      # closes up to and including the day


def market_of(panel, volume: str = DECIDING_VOLUME) -> Market:
    if volume not in VOLUME_EXTRA:
        raise ValueError(f"volume must be one of {tuple(VOLUME_EXTRA)}, got {volume!r}")
    days = panel.prices.index
    member = panel.extra["member"]
    names = [c for c in panel.prices.columns if c in member.columns]

    def table(name: str) -> np.ndarray:
        return panel.extra[name].reindex(index=days, columns=names).to_numpy(dtype=float)

    close = panel.prices[names].to_numpy(dtype=float)
    return Market(days=days, names=np.array(names, dtype=str), close=close,
                  raw=table("close_raw"), dollar=table(VOLUME_EXTRA[volume]),
                  member=table("member") > 0.5,  # NaN (no row) is not a member
                  count=np.cumsum(np.isfinite(close), axis=0))


# ------------------------------------------------------------------------------- the book
def eligible(m: Market, i: int) -> np.ndarray:
    """Columns of the stocks eligible with data through row ``i`` (= S)."""
    u, f = RULE["universe"], RULE["formation"]
    if i < f["lookback"] or i < u["dollar_volume_days"] - 1:
        return np.zeros(0, dtype=int)
    ok = m.member[i] & (m.count[i] >= u["min_closes"])
    for back in (0, f["skip"], f["lookback"]):
        ok &= np.isfinite(m.close[i - back])
    with np.errstate(invalid="ignore"):
        ok &= m.raw[i] > u["min_close_raw"]
    cand = np.flatnonzero(ok)
    window = m.dollar[i - u["dollar_volume_days"] + 1 : i + 1][:, cand]
    full = np.isfinite(window).all(axis=0)
    cand, window = cand[full], window[:, full]
    if not len(cand):
        return cand
    return cand[np.median(window, axis=0) > u["min_dollar_volume"]]


def formation_return(m: Market, i: int, cols: np.ndarray) -> np.ndarray:
    f = RULE["formation"]
    return m.close[i - f["skip"], cols] / m.close[i - f["lookback"], cols] - 1.0


def lowest(m: Market, i: int, cols: np.ndarray, bucket: str) -> np.ndarray:
    """The floor(N/10) or floor(N/5) of ``cols`` with the lowest formation return, lowest first;
    equal returns by ticker."""
    if bucket not in RULE["buckets"]:
        raise ValueError(f"losers must be one of {BUCKETS}, got {bucket!r}")
    k = len(cols) // RULE["buckets"][bucket]
    if not k:
        return cols[:0]
    score = np.round(formation_return(m, i, cols), 12)  # equal in exact arithmetic is equal
    return cols[np.lexsort((m.names[cols], score))][:k]


def book_weights(m: Market, s: int, cols: np.ndarray, weighting: str) -> np.ndarray:
    """Positive weights over ``cols`` that add to 1."""
    if weighting not in WEIGHTINGS:
        raise ValueError(f"weight must be one of {WEIGHTINGS}, got {weighting!r}")
    if not len(cols):
        return np.zeros(0)
    if weighting == "equal":
        return np.full(len(cols), 1.0 / len(cols))
    days = RULE["universe"]["dollar_volume_days"]
    median = np.median(m.dollar[s - days + 1 : s + 1][:, cols], axis=0)
    return median / median.sum()


@dataclass(frozen=True)
class Book:
    """The loser book of one month and what led to it."""

    window: Month
    s: int                 # row of S
    d: int                 # row of the entry decision F-1
    eligible: np.ndarray   # columns eligible at S
    bucket: np.ndarray     # the lowest floor(N/k)
    held: np.ndarray       # of those, with a close at F-1
    weights: np.ndarray    # over ``held``, adding to 1


def month_books(m: Market, losers: str, weight: str, window: str, *, first: pd.Period,
                last: pd.Period | None = None) -> Iterator[Book]:
    """The books of all months from ``first`` to ``last`` whose entry decision is in the data."""
    end = m.days[-1].to_period("M") if last is None else last
    for month in pd.period_range(first, end, freq="M"):
        w = month_window(month, window)
        d, s = row_of(m.days, w.entry_decision), formation_row(m.days, month)
        if d is None or s is None:
            continue
        cols = eligible(m, s)
        bucket = lowest(m, s, cols, losers)
        held = bucket[np.isfinite(m.close[d, bucket])]
        yield Book(window=w, s=s, d=d, eligible=cols, bucket=bucket, held=held,
                   weights=book_weights(m, s, held, weight))


# ------------------------------------------------------------------------------- the signal
def weights(panel, losers: str, weight: str, window: str, *, volume: str = DECIDING_VOLUME,
            hedge: str = HEDGE) -> pd.DataFrame:
    """The weights of one grid cell: a row at each entry (hedge +1, losers -1 in all) and an
    all-zero row at each exit, from the month of ``panel.eval_start`` on."""
    m = market_of(panel, volume)
    columns = panel.prices.columns
    where = columns.get_indexer(m.names)
    hedge_column = columns.get_loc(hedge)
    rows: dict[int, np.ndarray] = {}
    for book in month_books(m, losers, weight, window,
                            first=panel.eval_start.to_period("M")):
        if not len(book.held):
            continue
        row = np.zeros(len(columns))
        row[where[book.held]] = -RULE["gross"]["short"] * book.weights
        row[hedge_column] = RULE["gross"]["long"]
        x = row_of(m.days, book.window.exit_decision)
        new = [book.d] if x is None else [book.d, x]
        if any(i in rows for i in new) or (x is not None and x <= book.d):
            raise ValueError(f"{book.window.month}: two orders would fall on one day")
        rows[book.d] = row
        if x is not None:
            rows[x] = np.zeros(len(columns))
    at = sorted(rows)
    index = panel.prices.index[at] if at else pd.DatetimeIndex([], name=panel.prices.index.name)
    values = np.vstack([rows[i] for i in at]) if at else np.zeros((0, len(columns)))
    return pd.DataFrame(values, index=index, columns=columns)
