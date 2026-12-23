"""dip_overlay: the frozen rule as pure functions on a panel.

Text: docs/research/next-level/prereg/dip_overlay.md. Constants: config/research/dip_overlay.yaml.

A signal returns a weights frame with a row only on days with an order; a row is the whole target
book. Between rows the weights drift.

15:40 form: the row dated t uses the 1-minute bars complete 20 minutes before the scheduled close
of t and is filled at the close of t (engine: lag=0, execution="intraday_1540").
Next-day form: the row dated d uses the official daily bar of d and is filled at the close of the
next session (engine: lag=1).

A data set is a list of segments (start, core, funds). The main test and the fund set have one;
the index set has two, each started afresh: the states are off at a segment's first decision and
the core changes with the segment.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from bench import intraday

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "dip_overlay.yaml").read_text())
ENTRY = float(CONFIG["signal"]["entry"])
EXIT = float(CONFIG["signal"]["exit"])
HOLE = pd.Timedelta(minutes=int(CONFIG["signal"]["hole_minutes"]))
EXTRA_CAP = float(CONFIG["book"]["extra_cap"])
PARENT_SIZES = tuple(float(x) for x in CONFIG["parent_sizes"])
CONSTANT_CAP = float(CONFIG["constant_cap"])
FORMS = ("1540", "next_day")
EVE = pd.Timedelta(days=5)   # the longest gap between two sessions that follow each other


@dataclass(frozen=True)
class Segment:
    """One stretch of a data set: its first session, the fund held always, the signal funds."""

    start: pd.Timestamp
    core: str
    funds: tuple[str, ...]


def segments_of(name: str) -> tuple[Segment, ...]:
    """The segments of a data set of the configuration ("main" or a replication set)."""
    return tuple(Segment(pd.Timestamp(s["start"]), s["core"], tuple(s["funds"]))
                 for s in CONFIG["sets"][name]["segments"])


MAIN = segments_of("main")


# ------------------------------------------------------------------------------ the state
def ibs(high: pd.DataFrame, low: pd.DataFrame, last: pd.DataFrame) -> pd.DataFrame:
    """(last - low) / (high - low); NaN where high = low or a value is missing."""
    spread = high - low
    return ((last - low) / spread).where(spread > 0)


def run_states(x: pd.DataFrame, hole: pd.DataFrame) -> pd.DataFrame:
    """The state of every fund after the decision of each row (True = on), from "off".

    On if IBS < entry, off if IBS > exit, otherwise as before (also where IBS is NaN because
    high = low). Off where ``hole`` is true (no usable value that day: the parent's rule).
    """
    if not (x.index.equals(hole.index) and x.columns.equals(hole.columns)):
        raise ValueError("x and hole need the same dates and funds")
    values, gone = x.to_numpy(dtype=float), hole.to_numpy(dtype=bool)
    out = np.zeros(values.shape, dtype=bool)
    state = np.zeros(values.shape[1], dtype=bool)
    with np.errstate(invalid="ignore"):
        for i, row in enumerate(values):
            state = np.where(row < ENTRY, True, np.where(row > EXIT, False, state)) & ~gone[i]
            out[i] = state
    return pd.DataFrame(out, index=x.index, columns=x.columns)


def seen_1540(panel, funds: Sequence[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(IBS, hole) per session and fund from the bars complete at the cutoff. A hole: no bar, or
    the last bar before the cutoff starts more than ``HOLE`` before it."""
    sessions, names = panel.prices.index, list(funds)
    closes = panel.extra["closes"]
    day = intraday.day_so_far(panel.extra["bars"], closes, stamp="start")

    def wide(field: str) -> pd.DataFrame:
        return day[field].unstack("symbol").reindex(index=sessions, columns=names)

    high, low, last = wide("high").astype(float), wide("low").astype(float), \
        wide("last").astype(float)
    stamp = wide("last_time")
    cutoff = intraday.cutoffs(closes).reindex(sessions)
    late = pd.DataFrame({f: (cutoff - pd.to_datetime(stamp[f])) > HOLE for f in names},
                        index=sessions)
    hole = high.isna() | low.isna() | last.isna() | late
    return ibs(high, low, last), hole


def seen_daily(panel, funds: Sequence[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(IBS, hole) per session and fund from the official daily bar."""
    sessions, names = panel.prices.index, list(funds)
    high, low, close = (panel.extra[k].reindex(index=sessions, columns=names).astype(float)
                        for k in ("high", "low", "close"))
    return ibs(high, low, close), high.isna() | low.isna() | close.isna()


def first_decision(sessions: pd.DatetimeIndex, seg: Segment, form: str) -> pd.Timestamp | None:
    """The day of a segment's first row. 15:40 form: its first session. Next-day form: the
    session before it where the panel has one (so that both forms hold the book from the close
    of the first session), else its first session (the book is then filled a session later).
    "The session before" is a day at most ``EVE`` before the start: a longer gap means that the
    data has not reached the segment yet or starts with it. None while it has not reached it."""
    if form not in FORMS:
        raise ValueError(f"form must be one of {FORMS}, got {form!r}")
    inside = sessions[sessions >= seg.start]
    before = sessions[sessions < seg.start]
    if form == "next_day" and len(before) and seg.start - before[-1] <= EVE:
        return before[-1]
    return inside[0] if len(inside) else None


def decision_days(panel, segments: Sequence[Segment], form: str) -> list[pd.DatetimeIndex]:
    """Per segment the days on which it decides: from its first decision to the day before the
    next segment's first decision."""
    sessions = panel.prices.index
    if any(b.start <= a.start for a, b in zip(segments, segments[1:], strict=False)):
        raise ValueError("segments must follow each other in time")
    first = [first_decision(sessions, s, form) for s in segments]
    out = []
    for a, b in zip(first, [*first[1:], None], strict=True):
        if a is None:
            out.append(sessions[:0])
        else:
            out.append(sessions[(sessions >= a) & (sessions < b if b is not None else True)])
    return out


def states(panel, segments: Sequence[Segment], form: str) -> list[pd.DataFrame]:
    """Per segment the states of its funds on its decision days, started from "off"."""
    seen = seen_1540 if form == "1540" else seen_daily
    out = []
    for seg, days in zip(segments, decision_days(panel, segments, form), strict=True):
        x, hole = seen(panel, seg.funds)
        out.append(run_states(x.loc[days], hole.loc[days]))
    return out


# ------------------------------------------------------------------------------ the book
def book(on: pd.DataFrame, overlay: float, core: str | None, names: Sequence[str]) -> pd.DataFrame:
    """Target weights per decision day: ``overlay`` of the account in each fund whose state is
    on, the extra scaled pro rata to at most ``EXTRA_CAP``; plus 100% in ``core`` (None: the
    extra alone, which is the parent beside T-bills)."""
    extra = on.astype(float) * float(overlay)
    total = extra.sum(axis=1)
    extra = extra.mul((EXTRA_CAP / total).where(total > EXTRA_CAP + 1e-12, 1.0), axis=0)
    out = pd.DataFrame(0.0, index=on.index, columns=list(names))
    for fund in on.columns:
        out[fund] += extra[fund]
    if core is not None:
        out[core] += 1.0
    return out


def order_rows(target: pd.DataFrame) -> pd.DataFrame:
    """The rows that are orders: the first one and every one that differs from the row before
    (a state changed, or the segment)."""
    return target[(target != target.shift(1)).any(axis=1)]


def targets(panel, overlay: float, segments: Sequence[Segment], form: str,
            with_core: bool = True) -> pd.DataFrame:
    """The target book on every decision day (not only on order days)."""
    names = list(panel.prices.columns)
    parts = [book(on, overlay, seg.core if with_core else None, names)
             for seg, on in zip(segments, states(panel, segments, form), strict=True)]
    return pd.concat(parts)


def signal_1540(panel, overlay: float, segments: Sequence[Segment] = MAIN) -> pd.DataFrame:
    """The overlay book, decided at the cutoff (the headline form)."""
    return order_rows(targets(panel, overlay, segments, "1540"))


def signal_next_day(panel, overlay: float, segments: Sequence[Segment] = MAIN) -> pd.DataFrame:
    """The overlay book from the official daily bar, filled a session later."""
    return order_rows(targets(panel, overlay, segments, "next_day"))


def parent_1540(panel, overlay: float, segments: Sequence[Segment] = MAIN) -> pd.DataFrame:
    """The parent beside T-bills at the cell's size: the overlay's extra exposure alone."""
    return order_rows(targets(panel, overlay, segments, "1540", with_core=False))


def parent_next_day(panel, overlay: float, segments: Sequence[Segment] = MAIN) -> pd.DataFrame:
    return order_rows(targets(panel, overlay, segments, "next_day", with_core=False))


# ------------------------------------------------------------------------------ comparisons
def constant(panel, levels, segments: Sequence[Segment] = MAIN, form: str = "1540"
             ) -> pd.DataFrame:
    """The core set to a constant level on every decision day (a number, or one per segment)."""
    level = [float(levels)] * len(segments) if np.ndim(levels) == 0 else [float(x) for x in levels]
    if len(level) != len(segments):
        raise ValueError("one level per segment is needed")
    names = list(panel.prices.columns)
    parts = []
    for seg, days, value in zip(segments, decision_days(panel, segments, form), level,
                                strict=True):
        part = pd.DataFrame(0.0, index=days, columns=names)
        part[seg.core] = value
        parts.append(part)
    return pd.concat(parts)


def hold(panel, segments: Sequence[Segment] = MAIN, form: str = "1540") -> pd.DataFrame:
    """The core bought at 100% at each segment's first decision and then left alone."""
    return order_rows(constant(panel, 1.0, segments, form))


# ------------------------------------------------------------------------------ random runs
def runs_of(on: np.ndarray) -> list[int]:
    """Lengths of the runs of True, in order."""
    flags = np.r_[False, np.asarray(on, dtype=bool), False]
    edges = np.flatnonzero(flags[1:] != flags[:-1])
    return [int(b - a) for a, b in zip(edges[::2], edges[1::2], strict=True)]


def place_runs(on: np.ndarray, draws: int, rng: np.random.Generator) -> np.ndarray:
    """``draws`` random placements of the runs of ``on`` (same number, same lengths, in random
    order, at least one day off between two runs), as an array draws x days."""
    lengths, days = runs_of(on), len(on)
    out = np.zeros((draws, days), dtype=bool)
    k = len(lengths)
    if not k:
        return out
    free = days - sum(lengths) - (k - 1)  # days off beyond the one between neighbours
    for i in range(draws):
        bars = np.sort(rng.choice(free + k, size=k, replace=False))
        gaps = np.diff(np.r_[-1, bars, free + k]) - 1  # k + 1 numbers >= 0 that sum to free
        gaps[1:-1] += 1
        at = 0
        for gap, length in zip(gaps[:-1], rng.permutation(lengths), strict=True):
            at += int(gap)
            out[i, at:at + length] = True
            at += int(length)
    return out


def random_books(on: pd.DataFrame, window: np.ndarray, overlay: float, core: str,
                 names: Sequence[str], draws: int, seed: int) -> list[pd.DataFrame]:
    """Order rows of ``draws`` books whose states inside ``window`` (a mask over the rows of
    ``on``) are random placements of each fund's own runs there; outside they are the real ones."""
    rng = np.random.default_rng(seed)
    real = on.to_numpy(dtype=bool)
    placed = [place_runs(real[window, j], draws, rng) for j in range(real.shape[1])]
    out = []
    for i in range(draws):
        new = real.copy()
        for j, one in enumerate(placed):
            new[window, j] = one[i]
        out.append(order_rows(book(pd.DataFrame(new, index=on.index, columns=on.columns),
                                   overlay, core, names)))
    return out
