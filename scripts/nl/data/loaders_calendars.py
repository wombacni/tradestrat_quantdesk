"""Loaders for the event calendars in ``data/store/ext/calendars/clean``.

Point-in-time rule for every table: the DATE of an event may be used from its ``known_since``
(the day the date was public, or a later, conservative stand-in: see ``known_basis``). The
OUTCOME or value may be used only after ``release_ts``. All stamps are New York time and tz-aware;
index dates are plain calendar dates. Build the tables with ``build_calendars.py``. No returns and
no prices are stored here.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import read_clean  # noqa: E402

DS = "calendars"


def _between(df: pd.DataFrame, start=None, end=None) -> pd.DataFrame:
    """Rows of a date-indexed frame with ``start <= date <= end``."""
    if start is not None:
        df = df[df.index >= pd.Timestamp(start)]
    if end is not None:
        df = df[df.index <= pd.Timestamp(end)]
    return df


def _dated(df: pd.DataFrame, column: str = "date") -> pd.DataFrame:
    return df.set_index(pd.DatetimeIndex(df[column], name="date")).drop(columns=column).sort_index(
        kind="stable")


def select_events(events: pd.DataFrame, kind=None, start=None, end=None, *, known_by=None,
                  include_cancelled: bool = False) -> pd.DataFrame:
    """Filter an events table (see :func:`load_events`); separate so that it can be tested."""
    x = _dated(events)
    if kind is not None:
        kinds = [kind] if isinstance(kind, str) else list(kind)
        keep = x.event.isin(kinds)
        for k in kinds:  # a family name such as "FOMC" or "GDP" selects all its members
            keep |= x.event.str.startswith(k + "_")
        x = x[keep]
    if known_by is not None:
        day = pd.Timestamp(known_by)
        x = x[x.known_since <= day]
        if not include_cancelled:  # a cancellation not yet announced is not yet known
            x = x[x.cancelled_on.isna() | (x.cancelled_on > day)]
    elif not include_cancelled:
        x = x[x.cancelled_on.isna()]
    return _between(x, start, end)


def load_events(kind=None, start=None, end=None, *, known_by=None,
                include_cancelled: bool = False) -> pd.DataFrame:
    """Events, one row each, indexed by the event date.

    ``kind``: an event name, a family (``"FOMC"``, ``"GDP"``, ``"CPI"``, ``"MSCI"``) or a list.
    ``known_by``: keep only dates that were public on that day (use this in a backtest that acts
    before an event); cancellations announced later then still appear, as they did at the time.
    Columns: event, period, release_ts, scheduled, known_since, known_basis, time_basis,
    cancelled_on, source, confidence, note. ``confidence == "low"`` marks inferred or assumed
    stamps: do not rest a result on them without saying so.

    Usable from: the date from ``known_since``; anything said by the release after
    ``release_ts``. A release at 08:30 or 14:00 is known before the 15:40 cutoff of the same day.
    """
    return select_events(read_clean(DS, "events"), kind, start, end, known_by=known_by,
                         include_cancelled=include_cancelled)


def load_nyse_calendar(start=None, end=None) -> pd.DataFrame:
    """One row per NYSE session, 1928 to 2029 (rule-based after today), indexed by date.

    ``close_time`` (New York, text) and ``close_ts``; ``early_close`` and ``early_scheduled``
    (announced in advance); ``session_of_month``, ``sessions_to_month_end`` (0 = last),
    ``month_end``, ``quarter_end``, ``year_end``; ``bond_open`` (FRED DGS10, 1962 on) and
    ``index_extension_day`` (last bond-open session of the month); ``note`` (interruptions).

    Regular holidays are known more than a year ahead. Special closings are not: see
    :func:`load_nyse_closures`. Month positions count the sessions as they turned out.
    Saturdays are sessions until May 1952.
    """
    return _between(_dated(read_clean(DS, "nyse_sessions")), start, end)


def load_nyse_closures(start=None, end=None) -> pd.DataFrame:
    """Holidays (``type == "holiday"``) and special closings, with ``known_since``."""
    return _between(_dated(read_clean(DS, "nyse_closures")), start, end)


def scheduled_closes(sessions: pd.DataFrame | None = None) -> pd.Series:
    """Session date -> closing time as it was known that morning (naive New York stamp).

    An early close counts only if it was announced in advance; a weather or emergency close
    appears as a normal day, because a rule could not have planned for it.
    """
    s = load_nyse_calendar() if sessions is None else sessions
    early = s.early_close & s.early_scheduled
    normal = pd.Series("16:00", index=s.index)
    normal[s.index < pd.Timestamp("1974-10-01")] = "15:30"
    normal[s.index < pd.Timestamp("1952-09-29")] = "15:00"
    normal[(s.index.day_of_week == 5)] = "12:00"
    clock = normal.where(~early, s.close_time)
    return pd.Series(s.index + pd.to_timedelta(clock + ":00"), index=s.index, name="close")


def turn_of_month(sessions: pd.DataFrame, before: int = 5, after: int = 5) -> pd.DataFrame:
    """Sessions around each month end: ``offset`` 0 is the last session of ``month``, -1 the one
    before, +1 the first session of the next month."""
    days = sessions.index
    ends = [i for i, flag in enumerate(sessions.month_end) if flag]
    rows = []
    for i in ends:
        for k in range(-before, after + 1):
            if 0 <= i + k < len(days):
                rows.append((days[i + k], str(days[i].to_period("M")), k, days[i].is_quarter_end
                             or days[i].month % 3 == 0))
    out = pd.DataFrame(rows, columns=["date", "month", "offset", "quarter_end_month"])
    return out.set_index("date")


def load_turn_of_month(before: int = 5, after: int = 5) -> pd.DataFrame:
    """Turn-of-month table built from :func:`load_nyse_calendar` (same point-in-time rule)."""
    return turn_of_month(load_nyse_calendar(), before, after)


def load_expiries(kind: str | None = None, start=None, end=None) -> pd.DataFrame:
    """``MONTHLY_OPTIONS`` (1973 on) and ``VIX_MONTHLY`` (April 2004 on), indexed by the last
    trading or settlement day. The VIX days come from the published rule alone and are NOT
    checked against the exchange's own list.

    ``expiration_date`` is the Saturday after for standard options before February 2015;
    ``holiday_shifted``; ``triple_witching`` (March, June, September, December). Dates follow
    published rules and are known months ahead (``known_since``).
    """
    x = _dated(read_clean(DS, "expiries"))
    if kind is not None:
        x = x[x.kind == kind]
    return _between(x, start, end)


def load_spx_weekly_introductions() -> pd.DataFrame:
    """When each weekday got a listed SPX weekly expiry; ``precision`` is day, month or year."""
    return read_clean(DS, "spx_weekly_introductions")


def load_auctions(start=None, end=None, security_type: str | None = None,
                  original_term: str | None = None) -> pd.DataFrame:
    """US Treasury auctions indexed by auction date (late 1979 on).

    Terms are the Treasury's text, e.g. ``original_term="10-Year"`` (includes reopenings).
    The auction date and size may be used from ``announcement_date``; results only after
    ``closing_ts`` (13:00 assumed where ``time_assumed``). ``issue_date`` is settlement.
    """
    x = _dated(read_clean(DS, "auctions"), "auction_date")
    if security_type is not None:
        x = x[x.security_type == security_type]
    if original_term is not None:
        x = x[x.original_term == original_term]
    return _between(x, start, end)


def load_first_release(series: str) -> pd.DataFrame:
    """First-printed values of one series, indexed by reference period (ALFRED vintages).

    Series: PAYEMS, UNRATE, CPIAUCNS, CPIAUCSL, CPILFESL, RETAIL (to 2001), RSAFS, PPIFGS,
    PPIFIS, GNPC96 (to 1991), GDPC1, PI. ``value`` and ``prev_value`` come from the same print,
    so their difference or ratio is the change as announced. Levels of index and real series are
    rebased from time to time: never difference across two prints. Use a row only from
    ``available`` (08:30 New York on the vintage date). Vintage dates before 1997 come from
    printed sources and are less exact; before 1965 they are not reliable release days.
    ``unusual_lag`` marks a first sighting far later than normal (a delay, or a gap in the
    vintages): check those rows before use.
    """
    x = read_clean(DS, "first_releases")
    x = x[x.series == series]
    if x.empty:
        raise ValueError(f"no first releases for series {series!r}")
    return x.drop(columns="series").set_index("period").sort_index()


def load_shutdowns() -> pd.DataFrame:
    """Federal funding gaps since fiscal 1977 (House historian); ``shutdown_procedures``."""
    return read_clean(DS, "shutdowns")


def load_dst_transitions() -> pd.DataFrame:
    """Days New York's clock changed, 1967 to 2029, with the new UTC offset."""
    return read_clean(DS, "dst_transitions")


def load_tax_days() -> pd.DataFrame:
    """Federal individual filing deadline by year (``known_since`` matters in 2020 and 2021)."""
    return read_clean(DS, "tax_days")


def load_elections() -> pd.DataFrame:
    """Presidential and midterm election days, 1928 to 2028 (fixed by law)."""
    return read_clean(DS, "elections")
