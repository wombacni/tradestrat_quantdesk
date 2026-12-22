"""Calendar and signal of the frozen rule muni_cef_january ("Exact rule" of the pre-registration).

Timing (bench lag 1): a weights row dated d is filled at the close of the session after d. The
rule fills at the close of F_in and of F_out, so the rows are dated F_in-1 (entry) and F_out-1
(exit, all zero). Every price or volume a row depends on is dated F_in-1 or earlier. The calendar
(which session is the last of a month) is known in advance.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quantdesk.feeds import calendar

CONFIG = Path(__file__).resolve().parents[3] / "config" / "research" / "muni_cef_january.yaml"
RULE = yaml.safe_load(CONFIG.read_text())


def sessions_of(days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """``days`` (dates with a SPY price), continued by planned NYSE sessions up to 31 January of
    the year after the last one. Dates only, no price is read."""
    last = days[-1].date()
    stop = date(last.year + 1, 1, 31)
    more, day = [], last + timedelta(days=1)
    while day <= stop:
        if calendar.is_session("XNYS", day):
            more.append(pd.Timestamp(day))
        day += timedelta(days=1)
    return days.append(pd.DatetimeIndex(more))


def month_end_position(sessions: pd.DatetimeIndex, year: int, month: int) -> int | None:
    """Position of tau(month), the last session of that month; None if it has no session here."""
    inside = np.flatnonzero((sessions.year == year) & (sessions.month == month))
    return int(inside[-1]) if len(inside) else None


@dataclass(frozen=True)
class Window:
    """One January: positions in the sessions of the two fill days."""

    year: int
    f_in: int
    f_out: int


def windows(sessions: pd.DatetimeIndex, entry: str) -> list[Window]:
    """Per January year Y: F_in = S = tau(December Y-1), or four sessions earlier for
    ``fifth_last``; F_out = tau(January Y). Known from the calendar alone."""
    back = RULE["sessions_before_month_end"][entry]
    out = []
    for year in range(sessions[0].year + 1, sessions[-1].year + 1):
        dec = month_end_position(sessions, year - 1, 12)
        jan = month_end_position(sessions, year, 1)
        if dec is None or jan is None or dec - back < 1:
            continue
        out.append(Window(year, dec - back, jan))
    return out


def data_position(fill: int) -> int:
    """Position of the last session whose data may decide an order filled at the close of
    ``fill``: the session before it (F_in-1)."""
    return fill - 1


def base_position(sessions: pd.DatetimeIndex, year: int) -> int | None:
    """Position of the last session of year Y-2 (base of the year-to-date return of Y's entry)."""
    inside = np.flatnonzero(sessions.year == year - 2)
    return int(inside[-1]) if len(inside) else None


def eligible_funds(funds: list[str], close: pd.DataFrame, close_raw: pd.DataFrame,
                   volume: pd.DataFrame, at: int) -> list[str]:
    """Funds eligible on data through position ``at`` (F_in-1), by ticker.

    A price at ``at``; at least 250 returns through it (prices seen minus one); raw close of at
    least 5 USD; median of raw close times volume over the 60 sessions ending at ``at`` of at
    least 500,000 USD. A session without a price is left out of that median, a session with zero
    volume counts as 0 USD.
    """
    n = RULE["dollar_volume_sessions"]
    returns = close[funds].iloc[: at + 1].notna().sum() - 1
    price = close_raw[funds].iloc[at]
    recent = slice(max(at - n + 1, 0), at + 1)
    dollars = (close_raw[funds].iloc[recent] * volume[funds].iloc[recent]).median()
    ok = (close[funds].iloc[at].notna() & (returns >= RULE["min_returns"])
          & (price >= RULE["min_close_raw"]) & (dollars >= RULE["min_dollar_volume"]))
    return sorted(ok.index[ok])


def year_to_date(close_raw: pd.DataFrame, funds: list[str], at: int,
                 base: int | None) -> pd.Series:
    """close_raw(F_in-1) / close_raw(last session of Y-2) - 1; NaN without a price at the base."""
    if base is None or base > at:
        return pd.Series(np.nan, index=funds)
    return close_raw[funds].iloc[at] / close_raw[funds].iloc[base] - 1.0


def choose(eligible: list[str], ratio: pd.Series, selection: str) -> list[str]:
    """``all``: every eligible fund. ``ytd_losers``: the floor(n/2) with the lowest year-to-date
    return, n = number of eligible funds; funds without a base price cannot be chosen; ties by
    ticker."""
    if selection == "all":
        return sorted(eligible)
    if selection != "ytd_losers":
        raise ValueError(f"unknown selection {selection!r}")
    ranked = sorted((t for t in eligible if pd.notna(ratio[t])), key=lambda t: (ratio[t], t))
    return ranked[: len(eligible) // 2]


@dataclass(frozen=True)
class Plan:
    """What one selection and entry do in one January: dates and names, no returns. ``row`` and
    ``exit_row`` are panel positions of the weights rows (``exit_row`` may lie past the end)."""

    year: int
    row: int
    exit_row: int
    data_day: pd.Timestamp
    f_in: pd.Timestamp
    f_out: pd.Timestamp
    eligible: tuple[str, ...]
    without_base: tuple[str, ...]
    selected: tuple[str, ...]


def plan(panel, selection: str, entry: str) -> list[Plan]:
    """One :class:`Plan` per January whose entry row lies in the panel. Funds are all panel
    columns except the hedge; names are chosen from data through F_in-1."""
    close, close_raw, volume = panel.prices, panel.extra["close_raw"], panel.extra["volume"]
    funds = [c for c in close.columns if c != RULE["hedge_symbol"]]
    days = close.index
    sessions = sessions_of(days)
    out = []
    for w in windows(sessions, entry):
        row, at = w.f_in - 1, data_position(w.f_in)
        if not (0 <= row < len(days) and 0 <= at < len(days)):
            continue
        eligible = eligible_funds(funds, close, close_raw, volume, at)
        base = base_position(sessions, w.year)
        ratio = year_to_date(close_raw, eligible, at, base)
        out.append(Plan(
            year=w.year, row=row, exit_row=w.f_out - 1, data_day=days[at],
            f_in=sessions[w.f_in], f_out=sessions[w.f_out], eligible=tuple(eligible),
            without_base=tuple(t for t in eligible if pd.isna(ratio[t])),
            selected=tuple(choose(eligible, ratio, selection))))
    return out


def target_book(columns: list[str], selected: tuple[str, ...], hedge: float) -> pd.Series:
    """Full target book at entry: 1/n in each chosen fund, short the hedge at ``hedge`` x 1.0."""
    book = pd.Series(0.0, index=columns)
    book[list(selected)] = 1.0 / len(selected)
    if hedge:
        symbol = RULE["hedge_symbol"]
        if symbol not in book.index:
            raise ValueError(f"hedge {hedge} asked for, but the panel has no {symbol}")
        book[symbol] = -float(hedge)
    return book


def weight_rows(panel, plans: list[Plan], hedge: float) -> pd.DataFrame:
    """The weights frame of the given plans: per January the entry book dated F_in-1 and an
    all-zero row dated F_out-1; nothing for a January without a chosen fund."""
    days, columns = panel.prices.index, list(panel.prices.columns)
    rows: dict[pd.Timestamp, pd.Series] = {}
    for p in plans:
        if not p.selected:
            continue
        rows[days[p.row]] = target_book(columns, p.selected, hedge)
        if p.exit_row < len(days):
            rows[days[p.exit_row]] = pd.Series(0.0, index=columns)
    if not rows:
        return pd.DataFrame(columns=columns, index=pd.DatetimeIndex([]), dtype=float)
    return pd.DataFrame.from_dict(rows, orient="index")[columns].sort_index()


def signal(panel, selection: str, entry: str, hedge: float) -> pd.DataFrame:
    """Weights rows of one grid cell (development and locked period): every January with a
    chosen fund is traded; no rebalancing between entry and exit."""
    return weight_rows(panel, plan(panel, selection, entry), hedge)


# ------------------------------------------------------- clarification C9: replication sets only
def january_counts(panel, set_name: str) -> dict[int, dict]:
    """Which Januaries of a replication set count, by year. Decided for all cells on data
    through F_in-1 of the EARLIER entry (``fifth_last``), so no cell uses later information.
    Only counts and the presence of prices are used, no price change.

    ``single_state_funds``: at least 3 eligible funds. ``national_funds_before_mub``: every cell
    of the grid can trade, i.e. ``all`` has an eligible fund and ``ytd_losers`` has
    floor(n/2) >= 1 and a fund with a base price.
    """
    c9 = RULE["c9"]
    close, close_raw, volume = panel.prices, panel.extra["close_raw"], panel.extra["volume"]
    funds = [c for c in close.columns if c != RULE["hedge_symbol"]]
    days = close.index
    sessions = sessions_of(days)
    out = {}
    for w in windows(sessions, c9["decided_at"]):
        at = data_position(w.f_in)
        if not 0 <= at < len(days):
            continue
        eligible = eligible_funds(funds, close, close_raw, volume, at)
        base = base_position(sessions, w.year)
        n, with_base = len(eligible), 0
        if base is not None:
            with_base = int(close_raw[eligible].iloc[base].notna().sum())
        if set_name == "single_state_funds":
            counts = n >= c9["state_min_eligible"]
        elif set_name == "national_funds_before_mub":
            counts = n // 2 >= 1 and with_base >= 1
        else:
            raise ValueError(f"C9 is defined for the replication sets, not for {set_name!r}")
        out[w.year] = {"data_day": days[at], "n_eligible": n, "n_with_base": with_base,
                       "counts": counts}
    return out


def replication_signal(set_name: str):
    """``signal`` for one replication set: a January that does not count (C9) is not traded."""
    def counted_signal(panel, selection: str, entry: str, hedge: float) -> pd.DataFrame:
        counts = january_counts(panel, set_name)
        plans = [p for p in plan(panel, selection, entry)
                 if p.year in counts and counts[p.year]["counts"]]
        return weight_rows(panel, plans, hedge)

    return counted_signal
