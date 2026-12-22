"""Session calendar and orders of the frozen rule (prereg/tsy_eom.md "Exact rule", C8).

tau(m) and tau-k come from the PLANNED NYSE calendar (quantdesk/feeds/calendar.py): tau(m) is the
last planned session of month m, tau-k is k planned sessions earlier. They are known long in
advance. The dates of the panel (those with a SPY price) say which sessions really took place; an
order planned for a closed day fills at the close of the next open session. Days after the end of
the panel are taken as open.

Cell (k, etf): buy at the close of tau-k, sell at the close of tau. If the buy would fill at the
same close as the sale (tau-k was closed and the next open session is tau), the cell does not
trade that month. The position earns the returns of the sessions after the buy up to the sale:
k of them unless a planned day was closed.

The bench fills a weights row one session after its date (lag 1), so a row is dated one panel
session before its fill. No other day has a row. Only dates are used, never a price: there is no
signal and so no look-ahead through data.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from bench.panel import Panel

from quantdesk.feeds import calendar as exchange
from tests_tsy_eom import PARAMS

# IEF cells 1.00 of NAV, TLT cells 0.50 of NAV during the window
WEIGHT = {etf: float(weight) for etf, weight in PARAMS["weights"].items()}


def planned_sessions(after: pd.Timestamp, until: pd.Timestamp) -> pd.DatetimeIndex:
    """NYSE sessions of the standing holiday rules, after ``after`` up to ``until`` inclusive."""
    days = pd.date_range(after + pd.Timedelta(days=1), until)
    return days[[exchange.is_session("XNYS", day.date()) for day in days]]


def _horizon(days: pd.DatetimeIndex) -> pd.Timestamp:
    """Last day of the calendar month after the one in which ``days`` end."""
    return days[-1] + pd.offsets.MonthEnd(0) + pd.offsets.MonthEnd(1)


def planned_calendar(days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The planned sessions from the month of the first day of ``days`` to :func:`_horizon`."""
    return planned_sessions(days[0].replace(day=1) - pd.Timedelta(days=1), _horizon(days))


def open_sessions(days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The sessions that take place: ``days``, then the planned ones after their end."""
    return days.append(planned_sessions(days[-1], _horizon(days)))


def month_ends(sessions: pd.DatetimeIndex) -> np.ndarray:
    """Positions in ``sessions`` of the last session of each month."""
    month = sessions.year * 12 + sessions.month
    return np.flatnonzero(np.append(month[1:] != month[:-1], True))


def order_positions(tau: int, k: int) -> tuple[int, int]:
    """Positions in the planned calendar of the closes at which cell k of the month that ends at
    position ``tau`` means to buy and to sell: (tau-k, tau)."""
    return tau - k, tau


def fills(days: pd.DatetimeIndex, k: int) -> list[tuple[str, int, int]]:
    """``(month, buy fill, sale fill)`` of every month in which cell k trades, the fills as
    positions in :func:`open_sessions` of ``days`` (a position >= len(days) is after the data).

    An order for a closed day fills at the next open session. No trade if buy and sale would
    fill at the same close. A month whose buy is planned on or before the first day of ``days``
    is not traded (its order would precede the data)."""
    if k < 1:
        raise ValueError("k must be at least 1")
    planned, opened = planned_calendar(days), open_sessions(days)
    out = []
    for tau in month_ends(planned):
        buy_at, sale_at = order_positions(int(tau), k)
        if buy_at < 0 or sale_at >= len(planned) or planned[buy_at] <= days[0]:
            continue
        buy = int(opened.searchsorted(planned[buy_at]))  # that day, or the next open one
        sale = int(opened.searchsorted(planned[sale_at]))
        if buy < sale < len(opened):
            out.append((planned[sale_at].strftime("%Y-%m"), buy, sale))
    return out


def order_rows(days: pd.DatetimeIndex, k: int) -> list[tuple[int, bool]]:
    """``(position in days, is a buy)`` of the weight rows of cell k that lie inside ``days``,
    each one session before its fill.

    A month whose sale row lies after the last day keeps its buy row only: the position stays
    open at the end of the data, it is not sold there. A buy row on the very last day is emitted
    and stays unfilled (the engine lists it).
    """
    n = len(days)
    rows = []
    for _, buy, sale in fills(days, k):
        if buy - 1 >= n:
            continue
        rows.append((buy - 1, True))
        if sale - 1 < n:
            rows.append((sale - 1, False))
    return rows


def window_days(days: pd.DatetimeIndex, k: int) -> pd.Series:
    """True on the days of ``days`` whose daily return the cell earns (after the buy fill up to
    the sale fill): a window that the data only partly covers counts with its covered days."""
    inside = np.zeros(len(days), dtype=bool)
    for _, buy, sale in fills(days, k):
        inside[buy + 1 : sale + 1] = True
    return pd.Series(inside, index=days)


def window_labels(days: pd.DatetimeIndex, k: int, first: pd.Timestamp,
                  last: pd.Timestamp) -> pd.Series:
    """Month label from the buy fill to the sale fill of cell k (the buy day included, it books
    the buy cost) of every month whose window lies wholly inside ``first`` .. ``last``; NaN
    elsewhere. With the largest k this is the union of the windows of all cells: a cell of a
    smaller k never trades in a month in which the largest one does not."""
    lo, hi = days.searchsorted(first, side="left"), days.searchsorted(last, side="right") - 1
    labels = pd.Series(np.nan, index=days, dtype=object)
    for month, buy, sale in fills(days, k):
        if buy >= lo and sale <= hi:
            labels.iloc[buy : sale + 1] = month
    return labels


def check_calendar(panel: Panel) -> pd.DatetimeIndex:
    """The panel's dates, after checking that they are exactly the SPY sessions of their range."""
    days = panel.prices.index
    spy = panel.extra["spy"].index
    inside = spy[(spy >= days[0]) & (spy <= days[-1])]
    if not inside.equals(days):
        no_price, no_session = inside.difference(days), days.difference(inside)
        raise ValueError(
            f"the price dates are not the SPY sessions of their range: {len(no_price)} session(s) "
            f"without a price (first {list(no_price[:3].date)}), {len(no_session)} price date(s) "
            f"without SPY (first {list(no_session[:3].date)})")
    return days


def signal(panel: Panel, k: int, etf: str) -> pd.DataFrame:
    """Weight rows of cell (k, etf): the full target book (every instrument of the panel), the
    named ETF at its weight on a buy row and 0 on a sale row. Rows are dated one session before
    the fill (lag 1). Reads dates only."""
    days = check_calendar(panel)
    names = list(panel.prices.columns)
    if etf not in names or etf not in WEIGHT:
        raise ValueError(f"unknown ETF {etf!r}")
    rows = order_rows(days, k)
    book = pd.DataFrame(0.0, index=days[[position for position, _ in rows]], columns=names)
    buys = [i for i, (_, is_buy) in enumerate(rows) if is_buy]
    book.iloc[buys, names.index(etf)] = WEIGHT[etf]
    return book
