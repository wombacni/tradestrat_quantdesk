"""state_switch: the frozen rule and its comparison books as pure functions on a panel.

Text: docs/research/next-level/prereg/state_switch.md. Constants: config/research/state_switch.yaml.

A book is built by FILL day t: the whole target held from the close of t, and whether t has an
order. The state at t is that from closes through t-1; the momentum list is the latest one decided
on or before t-1; the reversal states are those of the 15:40 bars of t (form "1540", rows dated t,
engine lag 0) or of the official bar of t-1 (form "next_day", rows dated t-1, engine lag 1). The
books without the reversal are rows dated t-1 at lag 1: the same fills.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from tests_dip_overlay import rule as dip
from tests_ndx_leaders import rule as ndx

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "state_switch.yaml").read_text())
WINDOW = int(CONFIG["average_window"])
FUND_SIZE = float(CONFIG["fund_size"])
FORMS = ("1540", "next_day")
BOOKS = ("switch", "filter", "qqq_switch", "momentum", "reversal", "hold", "level")
WINNERS = "WIN"          # the column of the published decile
LIST_LEAD = pd.Timedelta(days=40)  # the momentum lists start this long before the first order


@dataclass(frozen=True)
class Spec:
    """One data set: the index of the state, the reversal funds with their sizes, the first
    evaluation day, the day from which the state is walked and the winners' column (None: the
    five-name list of the members)."""

    name: str
    state: str
    funds: tuple[tuple[str, float], ...]
    start: pd.Timestamp
    walk_from: pd.Timestamp
    winners: str | None = None

    @property
    def names(self) -> list[str]:
        return [f for f, _ in self.funds]


def spec_of(name: str) -> Spec:
    one = CONFIG["sets"][name]
    return Spec(name, one["state"], tuple((f, float(s)) for f, s in one["funds"].items()),
                pd.Timestamp(one["start"]), pd.Timestamp(one["walk_from"]),
                WINNERS if "winners" in one else None)


MAIN = spec_of("main")


# ------------------------------------------------------------------------------ the state
def above_average(close: pd.Series, window: int = WINDOW) -> pd.Series:
    """True where the close exceeds the mean of the last ``window`` closes including it; NaN while
    there are fewer closes. Days without a close are left out."""
    x = close.dropna()
    mean = x.rolling(window, min_periods=window).mean()
    return (x > mean).astype(float).where(mean.notna())


def walk_state(above: pd.Series, confirm: int, walk_from) -> pd.Series:
    """ON (True) or OFF per close from ``walk_from`` on. It starts as the side of the first close
    there and takes the other value once the last ``confirm`` closes, ending at d, are all on the
    other side."""
    if confirm < 1:
        raise ValueError("confirm must be at least 1")
    values = above.to_numpy(dtype=float)
    first = int(above.index.searchsorted(pd.Timestamp(walk_from)))
    if first >= len(values):
        return pd.Series([], index=above.index[:0], dtype=bool)
    if not np.isfinite(values[first - confirm + 1 : first + 1]).all() or first - confirm + 1 < 0:
        raise ValueError("too little history for the average at the start of the state")
    state = bool(values[first])
    out = []
    for i in range(first, len(values)):
        last = values[i - confirm + 1 : i + 1]
        if (last == float(not state)).all():
            state = not state
        out.append(state)
    return pd.Series(out, index=above.index[first:], dtype=bool)


def state_of(panel, spec: Spec, confirm: int) -> pd.Series:
    """The state per session of the panel (a session without an index close keeps it)."""
    state = walk_state(above_average(panel.prices[spec.state]), confirm, spec.walk_from)
    return state.reindex(panel.prices.index).astype(float).ffill()


# ------------------------------------------------------------------------ the momentum list
def momentum_frame(panel, spec: Spec, first: pd.Timestamp) -> tuple[pd.DataFrame, np.ndarray]:
    """``(list effective at each fill day t, rebalance flag of t)`` as sessions x instruments.
    Member sets: ``tests_ndx_leaders.rule.parent_weights`` (the parent), a row dated d filled on
    the month's last session d+1. The published set: the winners' column, always the same."""
    days, columns = panel.prices.index, panel.prices.columns
    if spec.winners:
        out = pd.DataFrame(0.0, index=days, columns=columns)
        out[spec.winners] = 1.0
        return out, np.zeros(len(days), dtype=bool)
    market = ndx.market_of(panel, spec.state)
    rows = ndx.parent_weights(market, first - LIST_LEAD)
    effective = rows.reindex(days).ffill().shift(1).fillna(0.0)
    rebalance = np.r_[False, days.isin(rows.index)[:-1]]
    return effective, rebalance


# ------------------------------------------------------------------------ the reversal states
def reversal_states(panel, spec: Spec, form: str, first: pd.Timestamp) -> pd.DataFrame:
    """On/off per session and fund as known for the FILL day of that session: the 15:40 states of
    the day, or the official-bar states of the day before. Off before they start."""
    days = panel.prices.index
    if form == "1540":
        x, hole = dip.seen_1540(panel, spec.names)
        inside = days >= spec.start
        states = dip.run_states(x.loc[inside], hole.loc[inside])
        return states.reindex(days, fill_value=False).astype(bool)
    x, hole = dip.seen_daily(panel, spec.names)
    begin = max(int(days.searchsorted(first)) - 1, 0)
    states = dip.run_states(x.iloc[begin:], hole.iloc[begin:])
    return states.reindex(days, fill_value=False).shift(1, fill_value=False).astype(bool)


# ------------------------------------------------------------------------------ the books
def first_order_day(days: pd.DatetimeIndex, spec: Spec) -> int:
    """The row of the session before the first evaluation day: every book is bought at its
    close."""
    at = int(days.searchsorted(spec.start))
    if at < 2:
        raise ValueError("two sessions of history are needed before the first evaluation day")
    return at - 1


def fills(panel, spec: Spec, book: str, *, confirm: int = 1, form: str = "1540",
          level: float = 1.0) -> tuple[pd.DataFrame, pd.Series]:
    """``(target per fill day, order flag per fill day)`` of a book, from the first order day.

    switch: the list while ON, the reversal funds while OFF. filter: the list while ON, T-bills.
    qqq_switch: the state index while ON, the reversal funds while OFF. momentum: the list always,
    scaled by ``level``. reversal: the reversal funds always. hold: the state index bought once.
    level: ``level`` in the state index, reset on the first session of each month."""
    if book not in BOOKS or form not in FORMS:
        raise ValueError(f"unknown book {book!r} or form {form!r}")
    days, columns = panel.prices.index, panel.prices.columns
    t0 = first_order_day(days, spec)
    n = len(days)
    target = pd.DataFrame(0.0, index=days, columns=columns)
    order = np.zeros(n, dtype=bool)
    order[t0] = True
    if book in ("hold", "level"):
        target[spec.state] = float(level) if book == "level" else 1.0
        if book == "level":
            month = np.asarray(days.year * 12 + days.month)
            order[1:] |= month[1:] != month[:-1]
    else:
        if book in ("switch", "filter", "qqq_switch"):
            state = state_of(panel, spec, confirm).shift(1)
            if state.iloc[t0:].isna().any():
                raise ValueError("the state does not reach the first order day")
            on = state.to_numpy() > 0.5
        else:
            on = np.full(n, book == "momentum")
        if book in ("switch", "filter", "momentum"):
            held, rebalance = momentum_frame(panel, spec, days[t0])
            held = held * (float(level) if book == "momentum" else 1.0)
        else:
            held = pd.DataFrame(0.0, index=days, columns=columns)
            held[spec.state] = 1.0
            rebalance = np.zeros(n, dtype=bool)
        below = pd.DataFrame(0.0, index=days, columns=columns)
        if book in ("switch", "qqq_switch", "reversal"):
            states = reversal_states(panel, spec, form, days[t0])
            for fund, size in spec.funds:
                below[fund] = states[fund].astype(float) * size
        target = held.where(pd.Series(on, index=days), below, axis=0)
        changed = np.r_[False, (below.to_numpy()[1:] != below.to_numpy()[:-1]).any(axis=1)]
        switched = np.r_[False, on[1:] != on[:-1]]
        order |= switched | (on & rebalance) | (~on & changed)
    order[:t0] = False
    return target.iloc[t0:], pd.Series(order[t0:], index=days[t0:])


def weights(panel, spec: Spec, book: str, *, confirm: int = 1, form: str = "1540",
            level: float = 1.0, lag: int | None = None) -> pd.DataFrame:
    """The engine's weights frame: order rows only, dated by the fill day (lag 0) or the session
    before it (lag 1). ``lag`` defaults to 0 for the 15:40 books that read the bars, else 1."""
    target, order = fills(panel, spec, book, confirm=confirm, form=form, level=level)
    if lag is None:
        lag = lag_of(book, form)
    if lag == 0:
        return target.loc[order]
    days = panel.prices.index
    at = days.get_indexer(target.index[order.to_numpy()])
    out = target.loc[order]
    out.index = days[at - 1]
    return out


def lag_of(book: str, form: str) -> int:
    return 0 if form == "1540" and book in ("switch", "qqq_switch", "reversal") else 1


def signal(panel, *, book: str, confirm_closes: int = 1, form: str = "1540", level: float = 1.0,
           set_name: str = "main", spec: Spec | None = None) -> pd.DataFrame:
    """The signal for the engine and the probes."""
    return weights(panel, spec or spec_of(set_name), book, confirm=confirm_closes, form=form,
                   level=level)
