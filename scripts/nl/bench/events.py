"""Event-driven engine: dated orders, each with its own entry and exit (DESIGN.md, ``events.py``).

One order per row of ``trades``:
    id, symbol, side ("long" | "short"), weight (> 0), priority (lower = served first)
    signal_date           last day whose data the order used
    entry_date, entry_at  "open" | "close"; entry_date must be later than signal_date
    exit_at               "open" | "close"
    exit_date or hold_days  optional; hold_days counts trading days after the entry day
    entry_price, exit_price optional (stop or limit fills), must lie in that day's low-high
    setup, exit_reason      optional labels for the trade table

Size: |shares| = weight x NAV of the previous close / fill price; never rebalanced.

One day, in this order: borrow on the shorts held overnight and interest / financing on the
balances of the previous close; delistings; exits at the open; entries at the open; exits at the
close; entries at the close; mark to the close. An entry is rejected if, counting it, the gross
of the open positions (marked at the previous close; positions entered today at their fill) over
the previous NAV would exceed ``max_gross``, or their number ``max_positions``.

``net = (1 + pre)(1 - cost) - 1`` with ``pre`` the day's return before trading costs and ``cost``
the day's trading costs over the NAV before them. ``net_2x = (1 + pre)(1 - 2 cost) - 1``: the
same orders, shares and fill prices, with each day's trading cost doubled (the sizes are not
recomputed for a double-cost account).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .engine import (
    Costs,
    MissingPrice,
    Result,
    Ruin,
    RunInfo,
    check_costs_survivable,
    check_options,
    check_run,
    cost_settings,
    costs_for,
    day_text,
    delisting_table,
    diagnostics_of,
    eval_window,
    finish_columns,
    plain,
    register_run,
)
from .panel import Panel

REQUIRED = ("id", "symbol", "side", "weight", "priority", "signal_date", "entry_date",
            "entry_at", "exit_at")
OPTIONAL = ("exit_date", "hold_days", "entry_price", "exit_price", "setup", "exit_reason")
TRADE_COLUMNS = ["id", "symbol", "side", "entry_date", "exit_date", "days", "ret", "r_multiple",
                 "exit_reason", "setup"]


@dataclass
class EventResult(Result):
    """A :class:`Result` plus ``trades`` (round trips in the ``trades.csv`` format of
    docs/RESULTS.md; still open at the end: ``exit_reason`` "open", marked at the last close,
    no exit cost) and ``rejected`` (every order that was not executed, with the reason).

    ``ret`` of a trade: price result minus its trading costs and borrow, over its entry value.
    """

    trades: pd.DataFrame
    rejected: pd.DataFrame


@dataclass(frozen=True)
class _Order:
    row: int
    oid: object
    symbol: str
    j: int
    sign: int
    weight: float
    priority: float
    signal: int
    entry_date: pd.Timestamp
    entry: int              # day position; len(calendar) if after the data
    entry_open: bool
    exit: int | None        # day position; None or beyond the data: stays open
    exit_open: bool
    entry_price: float      # NaN: the open or close
    exit_price: float
    setup: str
    reason: str
    bad: str                # reason to reject it unseen, or ""


@dataclass
class _Position:
    order: _Order
    shares: float           # signed
    mark: float             # last close, or the fill price on the entry day
    entry: int
    entry_price: float
    cost_in: float
    borrow: float = 0.0
    delayed: bool = False   # its exit found no price (listed once)


def _given(value) -> bool:
    """False for an empty cell: None, NaN, NaT or pd.NA."""
    return not (pd.api.types.is_scalar(value) and pd.isna(value))


def _number(value, what: str, oid) -> float:
    """An optional price: NaN if empty, else a positive number."""
    if not _given(value):
        return np.nan
    out = float(value)
    if not (np.isfinite(out) and out > 0):
        raise ValueError(f"order {oid}: {what} must be a positive number")
    return out


def _day(value, calendar: pd.DatetimeIndex, what: str, oid) -> tuple[pd.Timestamp, int]:
    """(date, position); a date after the data has position len(calendar)."""
    date = pd.Timestamp(value)
    if pd.isna(date):
        raise ValueError(f"order {oid}: {what} is missing")
    if date > calendar[-1]:
        return date, len(calendar)
    pos = calendar.get_indexer([date])[0]
    if pos < 0:
        raise ValueError(f"order {oid}: {what} {date.date()} is not a trading day of the panel")
    return date, int(pos)


def _order(row: int, rec: dict, calendar: pd.DatetimeIndex, names: list[str]) -> _Order:
    oid = rec["id"]
    if rec["symbol"] not in names:
        raise ValueError(f"order {oid}: unknown symbol {rec['symbol']!r}")
    if rec["side"] not in ("long", "short"):
        raise ValueError(f'order {oid}: side must be "long" or "short"')
    for key in ("entry_at", "exit_at"):
        if rec[key] not in ("open", "close"):
            raise ValueError(f'order {oid}: {key} must be "open" or "close"')
    weight, priority = float(rec["weight"]), float(rec["priority"])
    if not (np.isfinite(weight) and weight > 0 and np.isfinite(priority)):
        raise ValueError(f"order {oid}: weight must be > 0 and priority a number")
    signal_date, signal = _day(rec["signal_date"], calendar, "signal_date", oid)
    entry_date, entry = _day(rec["entry_date"], calendar, "entry_date", oid)
    if signal >= len(calendar) or not entry_date > signal_date:
        raise ValueError(f"order {oid}: entry_date must be later than signal_date, which must be "
                         "a day of the data (anything else looks ahead)")
    entry_open, exit_open = rec["entry_at"] == "open", rec["exit_at"] == "open"
    same_day_ok = entry_open and not exit_open
    has_date, has_hold = _given(rec.get("exit_date")), _given(rec.get("hold_days"))
    if has_date and has_hold:
        raise ValueError(f"order {oid}: give exit_date or hold_days, not both")
    exit_pos, early = None, False
    if has_date:
        exit_date, exit_pos = _day(rec["exit_date"], calendar, "exit_date", oid)
        early = exit_date < entry_date or (exit_date == entry_date and not same_day_ok)
    elif has_hold:
        hold = float(rec["hold_days"])
        if hold != int(hold):
            raise ValueError(f"order {oid}: hold_days must be a whole number")
        exit_pos, early = entry + int(hold), hold < 0 or (hold == 0 and not same_day_ok)
    return _Order(
        row=row, oid=oid, symbol=rec["symbol"], j=names.index(rec["symbol"]),
        sign=1 if rec["side"] == "long" else -1, weight=weight, priority=priority,
        signal=signal, entry_date=entry_date, entry=entry, entry_open=entry_open, exit=exit_pos,
        exit_open=exit_open,
        entry_price=_number(rec.get("entry_price"), "entry_price", oid),
        exit_price=_number(rec.get("exit_price"), "exit_price", oid),
        setup=rec["setup"] if _given(rec.get("setup")) else "",
        reason=rec["exit_reason"] if _given(rec.get("exit_reason")) else "exit",
        bad="exit before entry" if early else "")


def _orders(trades: pd.DataFrame, calendar: pd.DatetimeIndex, names: list[str]) -> list[_Order]:
    if len(trades) == 0:
        return []
    absent = [c for c in REQUIRED if c not in trades.columns]
    unknown = [c for c in trades.columns if c not in REQUIRED + OPTIONAL]
    if absent or unknown:
        raise ValueError(f"trades: missing columns {absent}, unknown columns {unknown}")
    if not trades["id"].is_unique:
        raise ValueError("trades: ids must be unique")
    return [_order(n, rec, calendar, names) for n, rec in enumerate(trades.to_dict("records"))]


def _bars(ohlc: Mapping[str, pd.DataFrame], prices: pd.DataFrame,
          symbols: list[str]) -> dict[str, np.ndarray]:
    """Open, high, low on the panel's calendar; the close must be the panel's price, which
    proves that the bars are on the same adjustment basis."""
    out = {}
    for key in ("open", "high", "low", "close"):
        if key not in ohlc:
            raise ValueError(f"ohlc needs open, high, low and close; {key!r} is missing")
        frame = ohlc[key]
        if not (frame.index.isin(prices.index).all() and frame.index.is_unique):
            raise ValueError(f"ohlc[{key!r}]: dates that are not in the panel's calendar")
        if not set(symbols) <= set(frame.columns):
            raise ValueError(f"ohlc[{key!r}]: symbols without a column")
        out[key] = frame.reindex(index=prices.index, columns=prices.columns).to_numpy(float)
    traded = prices.columns.isin(symbols)
    a, b = out["close"][:, traded], prices.to_numpy(float)[:, traded]
    both = ~np.isnan(a) & ~np.isnan(b)
    if (np.abs(a[both] / b[both] - 1) > 1e-6).any():
        raise ValueError("ohlc close differs from the panel's prices: open, high and low must be "
                         "on the same adjustment basis as the prices")
    return out


class _Book:
    """The open positions and everything that happened to orders."""

    def __init__(self, calendar, names, close, bars, bps, missing, start):
        self.calendar, self.names, self.close, self.bars = calendar, names, close, bars
        self.bps, self.missing, self.start = bps, missing, start
        self.positions: list[_Position] = []
        self.trades: list[dict] = []
        self.rejected: list[dict] = []
        self.logs = {"delayed_exits": [], "missing_prices": [], "delistings": []}

    def new_day(self, i: int, nav: float) -> None:
        self.i, self.nav_start = i, nav
        n = len(self.names)
        self.pnl, self.cost, self.borrow = np.zeros(n), np.zeros(n), np.zeros(n)
        self.traded = 0.0

    def reject(self, order: _Order, reason: str) -> None:
        self.rejected.append({"id": order.oid, "symbol": order.symbol,
                              "entry_date": day_text(order.entry_date), "reason": reason})

    def _price(self, order: _Order, at_open: bool, given: float, what: str) -> float:
        """The fill price today (NaN: none). A given price must lie inside low-high."""
        i, j = self.i, order.j
        if np.isnan(given):
            return float(self.bars["open"][i, j] if at_open else self.close[i, j])
        low, high = self.bars["low"][i, j], self.bars["high"][i, j]
        if not low * (1 - 1e-9) <= given <= high * (1 + 1e-9):
            raise ValueError(f"order {order.oid}: {what} {given} is not inside the day's low-high "
                             f"({low} to {high}) on {day_text(self.calendar[i])}")
        return given

    def _fill(self, j: int, shares: float, price: float) -> float:
        """Book the traded value and its cost; returns the cost."""
        cost = abs(shares) * price * self.bps[j] / 1e4
        self.traded += abs(shares) * price
        self.cost[j] += cost
        return cost

    def close_out(self, pos: _Position, price: float, cost_out: float, reason: str) -> None:
        """Record the round trip of ``pos``, sold (or marked) at ``price``."""
        o, value = pos.order, abs(pos.shares) * pos.entry_price
        result = pos.shares * (price - pos.entry_price) - pos.cost_in - cost_out - pos.borrow
        if self.i >= self.start:
            self.trades.append({
                "id": o.oid, "symbol": o.symbol, "side": "long" if o.sign > 0 else "short",
                "entry_date": day_text(self.calendar[pos.entry]),
                "exit_date": day_text(self.calendar[self.i]), "days": self.i - pos.entry,
                "ret": result / value, "r_multiple": np.nan, "exit_reason": reason,
                "setup": o.setup})

    def delist(self, delist_day: np.ndarray, delist_ret: np.ndarray) -> None:
        for pos in [p for p in self.positions if delist_day[p.order.j] == self.i]:
            j = pos.order.j
            day = day_text(self.calendar[self.i])
            if np.isnan(delist_ret[j]):
                raise MissingPrice(f"{self.names[j]} has no price from {day} while held and no "
                                   "delisting return")
            value = pos.shares * pos.mark
            self.pnl[j] += value * delist_ret[j]
            self.logs["delistings"].append({"date": day, "instrument": self.names[j],
                                            "weight": value / self.nav_start,
                                            "return": float(delist_ret[j])})
            self.close_out(pos, pos.mark * (1 + delist_ret[j]), 0.0, "delisted")
            self.positions.remove(pos)

    def exits(self, at_open: bool) -> None:
        due = [p for p in self.positions if p.order.exit is not None
               and p.order.exit <= self.i and p.order.exit_open == at_open]
        for pos in due:
            o = pos.order
            given = o.exit_price if o.exit == self.i else np.nan  # a delayed exit: the market
            price = self._price(o, at_open, given, "exit_price")
            if np.isnan(price):
                if self.missing == "error":
                    raise MissingPrice(f"{o.symbol} has no price for the exit of order {o.oid} "
                                       f"on {day_text(self.calendar[self.i])}")
                if not pos.delayed:
                    pos.delayed = True
                    self.logs["delayed_exits"].append({
                        "id": o.oid, "symbol": o.symbol,
                        "date": day_text(self.calendar[self.i]), "reason": "no price at exit"})
                continue
            cost = self._fill(o.j, pos.shares, price)
            self.pnl[o.j] += pos.shares * (price - pos.mark)
            self.close_out(pos, price, cost, o.reason)
            self.positions.remove(pos)

    def entries(self, orders: list[_Order], at_open: bool, max_gross: float,
                max_positions: int | None) -> None:
        due = sorted((o for o in orders if o.entry_open == at_open),
                     key=lambda o: (o.priority, o.signal, o.row))
        for o in due:
            price = self._price(o, at_open, o.entry_price, "entry_price")
            if np.isnan(price):
                if self.missing == "error":
                    raise MissingPrice(f"{o.symbol} has no price for the entry of order {o.oid} "
                                       f"on {day_text(self.calendar[self.i])}")
                self.reject(o, "no price at entry")
                continue
            if max_positions is not None and len(self.positions) >= max_positions:
                self.reject(o, "max_positions")
                continue
            gross = sum(abs(p.shares * p.mark) for p in self.positions) / self.nav_start
            if gross + o.weight > max_gross + 1e-12:
                self.reject(o, "max_gross")
                continue
            shares = o.sign * o.weight * self.nav_start / price
            cost = self._fill(o.j, shares, price)
            self.positions.append(_Position(o, shares, price, self.i, price, cost))

    def mark(self) -> None:
        """Mark what is open to today's close; without one, keep the last price."""
        for pos in self.positions:
            j = pos.order.j
            price = self.close[self.i, j]
            if np.isnan(price):
                day = day_text(self.calendar[self.i])
                if self.missing == "error":
                    raise MissingPrice(f"{self.names[j]} has no price on {day} while held")
                self.logs["missing_prices"].append({
                    "date": day, "instrument": self.names[j],
                    "weight": pos.shares * pos.mark / self.nav_start})
                continue
            self.pnl[j] += pos.shares * (price - pos.mark)
            pos.mark = price


def _walk(book: _Book, orders: list[_Order], rf: np.ndarray, borrow_day: np.ndarray,
          spread_day: float, tbill: bool, delist_day: np.ndarray, delist_ret: np.ndarray,
          max_gross: float, max_positions: int | None, end: int):
    """The day loop. NAV starts at 1. Returns (columns, held, contributions), days 0..end."""
    n_days, n = end + 1, len(book.names)
    cols = {c: np.zeros(n_days) for c in ("pre", "gross", "rf", "exposure", "long", "short",
                                          "turnover", "cost", "borrow", "financing",
                                          "cash_income", "n_pos")}
    held, contrib = np.zeros((n_days, n)), np.zeros(n)
    due: dict[int, list[_Order]] = {}
    for o in orders:
        if o.bad:
            book.reject(o, o.bad)
        elif o.entry > end:
            book.reject(o, "entry after the last day")
        else:
            due.setdefault(o.entry, []).append(o)
    nav = 1.0
    for i in range(n_days):
        day = book.calendar[i]
        book.new_day(i, nav)
        long = short = 0.0
        n_pos = len(book.positions)
        for pos in book.positions:
            j, value = pos.order.j, pos.shares * pos.mark
            held[i, j] += value / nav
            long, short = long + max(value, 0.0), short + max(-value, 0.0)
            if value < 0:
                book.borrow[j] -= value * borrow_day[j]
                pos.borrow -= value * borrow_day[j]
        income = max(0.0, nav - long) * rf[i] if tbill else 0.0
        financing = max(0.0, long - nav) * (rf[i] + spread_day)

        book.delist(delist_day, delist_ret)
        today = due.get(i, [])
        for at_open in (True, False):
            book.exits(at_open)
            book.entries(today, at_open, max_gross, max_positions)
        book.mark()

        borrow, cost = book.borrow.sum(), book.cost.sum()
        nav_pre = nav + book.pnl.sum() + income - financing - borrow
        if not nav_pre > 0:
            raise Ruin(day, "market moves")
        check_costs_survivable(day, cost / nav_pre)
        for key, amount in (("pre", nav_pre - nav), ("gross", book.pnl.sum() + income),
                            ("long", long), ("short", short), ("exposure", long + short),
                            ("borrow", borrow), ("financing", financing),
                            ("cash_income", income)):
            cols[key][i] = amount / nav
        cols["cost"][i], cols["turnover"][i] = cost / nav_pre, book.traded / nav_pre
        cols["rf"][i], cols["n_pos"][i] = rf[i], n_pos
        if i >= book.start:
            contrib += (book.pnl - book.borrow - book.cost) / nav
        nav = nav_pre - cost
    for pos in list(book.positions):  # still open: marked at the last close, not sold
        book.close_out(pos, pos.mark, 0.0, "open")
    return cols, held, contrib


def run_events(panel: Panel, trades: pd.DataFrame, costs: Costs, *, cash: str,
               info: RunInfo | None, ohlc: Mapping[str, pd.DataFrame], max_gross: float = 1.0,
               max_positions: int | None = None, missing: str = "error",
               delisting: Mapping[str, float] | None = None,
               register: bool = True) -> EventResult:
    """Execute the orders in ``trades`` (see the module text) on ``panel``.

    ``ohlc``: frames "open", "high", "low", "close" (date x symbol) on the basis of
    ``panel.prices``. ``missing="error"`` raises on any price that is needed and absent;
    ``"hold"``: the entry is not made, an exit waits for the next price, a position is carried.
    A real panel writes one registry row before the result is returned.
    """
    register = check_run(panel, info, register)
    check_options(cash, 1, missing)
    costs = costs_for(panel, costs)
    if not max_gross > 0 or (max_positions is not None and max_positions < 0):
        raise ValueError("max_gross must be > 0 and max_positions >= 0 or None")
    calendar, names = panel.prices.index, list(panel.prices.columns)
    start, end = eval_window(calendar, panel.eval_start, panel.eval_end)
    orders = _orders(trades, calendar, names)
    used = np.isin(names, [o.symbol for o in orders])
    shorted = np.isin(names, [o.symbol for o in orders if o.sign < 0])
    bps = costs.array("bps", names, used)
    borrow_day = costs.array("borrow_bps", names, shorted) / 1e4 / panel.ppy
    close = panel.prices.to_numpy(float)
    delist_day, delist_ret = delisting_table(close, names, delisting)
    bars = _bars(ohlc, panel.prices, [o.symbol for o in orders])
    book = _Book(calendar, names, close, bars, bps, missing, start)
    window = calendar[start : end + 1]
    try:
        cols, held, contrib = _walk(
            book, orders, panel.rf.to_numpy(float), borrow_day,
            costs.financing_spread / panel.ppy, cash == "tbill", delist_day, delist_ret,
            max_gross, max_positions, end)
    except Ruin as ruin:
        if register:
            register_run(info, panel.dataset, window, None, panel.ppy, f"ruin: {ruin}")
        raise
    daily = pd.DataFrame(finish_columns({k: v[start:] for k, v in cols.items()}), index=window)
    settings = {"lag": min((o.entry - o.signal for o in orders), default=1),  # at least 1
                "cash": cash, "missing": missing, "ppy": int(panel.ppy),
                "max_gross": float(max_gross),
                "max_positions": None if max_positions is None else int(max_positions),
                "delisting": plain(delisting or {}), **cost_settings(costs), "kind": panel.kind,
                "eval_start": day_text(window[0]), "eval_end": day_text(window[-1])}
    table = pd.DataFrame(book.trades, columns=TRADE_COLUMNS)
    table = table.sort_values(["entry_date", "symbol"], kind="stable").reset_index(drop=True)
    result = EventResult(
        daily=daily, held=pd.DataFrame(held[start:], index=window, columns=names),
        contributions=pd.Series(contrib, index=names),
        diagnostics=diagnostics_of(settings, rejected_orders=book.rejected, **book.logs),
        info=info, dataset=panel.dataset, ppy=panel.ppy, trades=table,
        rejected=pd.DataFrame(book.rejected, columns=["id", "symbol", "entry_date", "reason"]))
    if register:
        register_run(info, panel.dataset, window, daily["excess"].to_numpy(), panel.ppy)
    return result
