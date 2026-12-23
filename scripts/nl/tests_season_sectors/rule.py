"""season_sectors, the frozen rule and its comparison books as pure functions
(docs/research/next-level/prereg/season_sectors.md).

Every book is a weights frame for the bench engine: one row per decision date, as fractions of
NAV. Without a row the weights drift.

Timing. The rule needs the calendar only. A switch fills at the close of the last session of a
month (the order is a closing order entered on that session), so that the position earns from the
first session of the next month.

* daily data, lag 1: the row is dated the session BEFORE the fill day;
* monthly data (ppy 12), lag 0: the row is dated the month end itself.

Which session is the next one and which is the last of its month comes from the dates of the
panel; at the end of the panel, where there is no later date, from the NYSE holiday rules plus
the known special closures. A panel that simply ends earlier therefore gives the same rows.

Half-years. ``start`` is the first calendar month of the six-month winter (11: November to April,
the paper's). The winter list is filled at the end of month ``start - 1``, the summer list at the
end of month ``start + 5``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quantdesk.feeds import calendar as exchange

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "season_sectors.yaml")
    .read_text())
STARTS = {str(k): int(v) for k, v in CONFIG["winter_start"].items()}
ALL_MONTHS = tuple(range(1, 13))
#: NYSE closures that the holiday rules do not hold (11 September 2001, days of mourning,
#: hurricane Sandy), from the exchange's history; only used where the panel has no later date
SPECIAL_CLOSURES = ("2001-09-11", "2001-09-12", "2001-09-13", "2001-09-14", "2004-06-11",
                    "2007-01-02", "2012-10-29", "2012-10-30", "2018-12-05", "2025-01-09")


# ------------------------------------------------------------------------------- half-years
def start_month(value) -> int:
    """The first month of the winter: a grid name ("november") or a month number."""
    month = STARTS.get(str(value), value)
    if isinstance(month, bool) or not isinstance(month, (int, np.integer)) \
            or month not in ALL_MONTHS:
        raise ValueError(f"winter_start must be one of {sorted(STARTS)} or a month 1 to 12, "
                         f"got {value!r}")
    return int(month)


def fill_months(start: int) -> tuple[int, int]:
    """(month at whose end the winter list is filled, month at whose end the summer list is)."""
    return (start - 2) % 12 + 1, (start + 4) % 12 + 1


def in_winter(months, start: int) -> np.ndarray:
    """True where a calendar month belongs to the winter that begins in month ``start``."""
    return (np.asarray(months) - start) % 12 < 6


# --------------------------------------------------------------------------------- calendar
def nyse_following(day: pd.Timestamp) -> pd.Timestamp:
    """The first NYSE session after ``day``, by the holiday rules and the special closures."""
    holidays = {d for year in (day.year, day.year + 1) for d in exchange.holidays("XNYS", year)}
    holidays |= {pd.Timestamp(d).date() for d in SPECIAL_CLOSURES}
    following = np.busday_offset(np.datetime64(day.date()), 1, roll="backward",
                                 holidays=np.array(sorted(holidays), dtype="datetime64[D]"))
    return pd.Timestamp(following)


def two_ahead(dates: pd.DatetimeIndex, ppy: int = 252) -> pd.DatetimeIndex:
    """``dates`` followed by the next two sessions (monthly data: month ends) after the last."""
    if ppy == 12:
        more = [dates[-1] + pd.offsets.MonthEnd(1), dates[-1] + pd.offsets.MonthEnd(2)]
    else:
        first = nyse_following(dates[-1])
        more = [first, nyse_following(first)]
    return dates.append(pd.DatetimeIndex(more))


def decision_rows(dates: pd.DatetimeIndex, months: Sequence[int], ppy: int = 252
                  ) -> pd.DatetimeIndex:
    """The decision dates of the fills at the last session of each month in ``months``.

    Daily data: the session before that last session. Monthly data: the month end itself."""
    if not len(dates):
        return dates
    wanted = np.isin(dates.month, list(months))
    if ppy == 12:
        return dates[wanted]
    ahead = two_ahead(dates, ppy)
    fill, after = ahead[1:-1], ahead[2:]
    last_of_month = np.asarray(fill.to_period("M") != after.to_period("M"))
    return dates[last_of_month & np.isin(fill.month, list(months))]


def first_earning_month(days: pd.DatetimeIndex, ppy: int = 252) -> int:
    """The calendar month of the first period a row dated ``days[0]`` earns (daily: the session
    after the fill; monthly: the next month)."""
    ahead = two_ahead(days, ppy)
    return int(ahead[1].month if ppy == 12 else ahead[2].month)


# ------------------------------------------------------------------------------------ books
def first_day(prices: pd.DataFrame, names: Sequence[str]) -> pd.Timestamp:
    """The first date on which every one of ``names`` has a price."""
    has = prices[list(names)].notna().all(axis=1)
    if not has.any():
        raise ValueError(f"no date on which all of {list(names)} have a price")
    return has.idxmax()


def equal(names: Sequence[str], share: float = 1.0) -> dict[str, float]:
    """``share`` of NAV in equal parts over ``names``."""
    if not names or len(set(names)) != len(names):
        raise ValueError(f"a list needs different names, got {list(names)}")
    return {name: share / len(names) for name in names}


def _full(target: Mapping[str, float], names: Sequence[str]) -> dict[str, float]:
    return {name: float(target.get(name, 0.0)) for name in names}


def season_book(prices: pd.DataFrame, winter: Mapping[str, float], summer: Mapping[str, float],
                start, ppy: int = 252) -> pd.DataFrame:
    """``winter`` (weights) held in the winter half-year, ``summer`` in the other.

    Rows: the first date on which all named instruments have a price (target: the half-year of
    the first period it earns) and the decision date of every switch."""
    start = start_month(start)
    names = list(dict.fromkeys([*winter, *summer]))
    days = prices.index[prices.index >= first_day(prices, names)]
    to_winter, to_summer = fill_months(start)
    cold, warm = _full(winter, names), _full(summer, names)
    rows = {days[0]: cold if in_winter(first_earning_month(days, ppy), start) else warm}
    rows |= dict.fromkeys(decision_rows(days, [to_winter], ppy), cold)
    rows |= dict.fromkeys(decision_rows(days, [to_summer], ppy), warm)
    return pd.DataFrame.from_dict(rows, orient="index", columns=names, dtype=float).sort_index()


def signal(panel, winter_start, winter: Sequence[str], summer: Sequence[str]) -> pd.DataFrame:
    """The rule: the winter list in equal weights in winter, the summer list in summer."""
    return season_book(panel.prices, equal(winter), equal(summer), winter_start, panel.ppy)


def reverse(panel, winter_start, winter: Sequence[str], summer: Sequence[str]) -> pd.DataFrame:
    """Comparison 3, the placebo: the summer list in winter, the winter list in summer."""
    return season_book(panel.prices, equal(summer), equal(winter), winter_start, panel.ppy)


def mix(panel, winter_start, winter: Sequence[str], summer: Sequence[str]) -> pd.DataFrame:
    """Comparison 2: half in each list all year, equal weights inside, reset on the switch
    days of the cell."""
    both = equal(winter, 0.5) | equal(summer, 0.5)
    if len(both) != len(winter) + len(summer):
        raise ValueError("the two lists share a name")
    return season_book(panel.prices, both, both, winter_start, panel.ppy)


def halloween(panel, winter_start, name: str) -> pd.DataFrame:
    """Comparison 5: ``name`` from the winter fill to the summer fill, T-bills otherwise."""
    return season_book(panel.prices, {name: 1.0}, {name: 0.0}, winter_start, panel.ppy)


def hold(panel, name: str) -> pd.DataFrame:
    """One instrument bought on its first day and held."""
    return pd.DataFrame({name: 1.0}, index=[first_day(panel.prices, [name])])


def monthly_rows(days: pd.DatetimeIndex, ppy: int = 252) -> pd.DatetimeIndex:
    """The first day and the decision date of every month-end fill."""
    return days[:1].union(decision_rows(days, ALL_MONTHS, ppy))


def equal_monthly(panel, names: Sequence[str]) -> pd.DataFrame:
    """All of ``names`` in equal weights, reset at every month end."""
    days = panel.prices.index[panel.prices.index >= first_day(panel.prices, names)]
    return pd.DataFrame(equal(names), index=monthly_rows(days, panel.ppy))


# ---------------------------------------------------------------- same-month rotation (C6)
def target_month(row: pd.Timestamp, days: pd.DatetimeIndex, ppy: int = 252) -> pd.Period:
    """The month a row dated ``row`` is held for: the month of the first period it earns."""
    ahead = two_ahead(days[days >= row][:3], ppy)
    return (ahead[1] if ppy == 12 else ahead[2]).to_period("M")


def same_month_mean(table: pd.DataFrame, month: pd.Period, years: int, known: pd.Timestamp,
                    names: Sequence[str]) -> pd.Series | None:
    """Mean return of each of ``names`` in the calendar month of ``month`` over the ``years``
    years before it, from a monthly table with an ``available`` column. None unless all those
    months are there and were published by ``known``."""
    periods = table.index.to_period("M")
    wanted = [month - 12 * k for k in range(1, years + 1)]
    rows = table[periods.isin(wanted) & (table["available"] <= known).to_numpy()]
    if len(rows) != years or rows[list(names)].isna().to_numpy().any():
        return None
    return rows[list(names)].mean()


def top_names(scores: pd.Series, top: int) -> list[str]:
    """The ``top`` highest scores; equal scores in the order of the names (the ticker)."""
    ordered = scores.rename_axis("name").reset_index(name="score").sort_values(
        ["score", "name"], ascending=[False, True], kind="mergesort")
    return list(ordered["name"].iloc[:top])


def rotation(panel, mapping: Mapping[str, str], table: str = "french12", years: int | None = None,
             top: int | None = None) -> pd.DataFrame:
    """Comparison 6: at every month-end fill the ``top`` funds whose industry (``mapping``: fund
    to column of the extra ``table``) had the highest mean return in the coming calendar month
    over the past ``years`` years, in equal weights; all else is sold. No row (the weights
    drift, or T-bills before the first choice) where the history is not complete."""
    years = int(CONFIG["rotation"]["years"] if years is None else years)
    top = int(CONFIG["rotation"]["top"] if top is None else top)
    funds = list(mapping)
    history = panel.extra[table]
    days = panel.prices.index[panel.prices.index >= first_day(panel.prices, funds)]
    rows = {}
    for day in monthly_rows(days, panel.ppy):
        month = target_month(day, days, panel.ppy)
        means = same_month_mean(history, month, years, day, [mapping[f] for f in funds])
        if means is None:
            continue
        scores = pd.Series(means.to_numpy(), index=funds)
        rows[day] = dict.fromkeys(funds, 0.0) | equal(top_names(scores, top))
    return pd.DataFrame.from_dict(rows, orient="index", columns=funds, dtype=float)


def chosen(weights: pd.DataFrame) -> dict[str, int]:
    """How many months each fund was chosen in a :func:`rotation` frame."""
    return {name: int(n) for name, n in (weights > 0).sum().items()}


# ------------------------------------------------- monthly return series (the French 49 set)
def list_return(returns: pd.DataFrame, names: Sequence[str]) -> pd.Series:
    """Mean of the monthly returns of ``names``: equal weights, reset every month."""
    part = returns[list(names)]
    if part.isna().to_numpy().any():
        raise ValueError(f"missing monthly returns among {list(names)}")
    return part.mean(axis=1)


def season_series(winter: pd.Series, summer: pd.Series, start) -> pd.Series:
    """``winter`` in the months of the winter half-year, ``summer`` in the others."""
    start = start_month(start)
    cold = in_winter(winter.index.month, start)
    return pd.Series(np.where(cold, winter.to_numpy(), summer.to_numpy()), index=winter.index)


def switch_cost(index: pd.DatetimeIndex, start, cost: float) -> pd.Series:
    """``cost`` in the first month after each switch (the first month of each half-year); the
    first month of the data follows no switch and costs nothing."""
    start = start_month(start)
    first = np.isin(index.month, [start, (start + 5) % 12 + 1])
    first[0] = False
    return pd.Series(np.where(first, float(cost), 0.0), index=index)
