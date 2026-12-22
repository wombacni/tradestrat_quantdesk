"""The trading rule of one cell as a ledger of pair trades, and its way through the bench.

Timing (lag 1): the decision for day t uses the signal computed from the closes of t-1 and the
planned calendar, the fill is at the close of t. Three stages:

``schedule``  turns every cohort's signals into trades. It needs no price level and no money,
              only the signal and whether a leg has a close: trades can be counted without ever
              knowing a result.
``account``   books the trades: shares, costs, borrow, T-bill, the capital of the cohorts.
``orders``    hands the same trades to ``bench.events`` as dated orders. **That run is the
              official one** (guard, registry, tier); ``account`` equals it to 1e-9 a day.

The rules in words (frozen text with Q7 to Q13):

* A cohort starts on its refresh day F with one sixth of the NAV at the close before F. It opens
  from F to the session before its last one, L; on L everything closes and nothing opens.
* Entry: flat, entry < |z(t-1)| < 4, not blocked, both legs have a close on t. z > 0: short x,
  long y. A pair's gross is 1/20 of the cohort's capital at the close of t-1, split 1/(1+beta)
  in x and beta/(1+beta) in y. No resizing.
* Exit: ``zero``: z(t-1) is zero or has changed sign against the entry. ``half``: z(t-1) is back
  within 0.5 of the mean or beyond it. ``stop: four``: |z(t-1)| > 4 closes, and blocks the pair
  until a later day with |z| below the entry level. One change of state a day.
* A leg without a close: the position is held, an exit waits until both legs have one. After 5
  sessions without a close the leg is closed at its last price (-30% long, 0% short), the other
  leg at its close.
* A cohort's capital then grows by its own trading result net of cost and borrow and by the
  T-bill on its own idle cash. What the resets leave over is cash of the account: it is never
  stored, it is NAV minus the cohorts' capital.

**T-bill and financing** are what ``bench.events`` books for the whole account,
``max(0, NAV - longs) x rf`` and ``max(0, longs - NAV) x (rf + spread)``. A cohort books
``max(0, capital - its longs) x rf``; the leftover cash gets the rest, so the parts add up to the
account figure by construction, also on a day on which a cohort's longs exceed its capital (the
cohort then earns nothing and the account's smaller total comes out of the leftover's share) or
the leftover is negative. Both kinds of day are counted.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from bench import engine, events, prereg

from tests_pairs_vecm import select_pairs
from tests_pairs_vecm.rule import RULE

NEVER = np.iinfo(np.int64).max
TRADE_COLUMNS = ["trade", "cohort", "x", "y", "sector", "rank", "side", "signal_date",
                 "entry_date", "exit_date", "sessions", "z_entry", "z_exit", "reason",
                 "gross_at_entry", "price", "cost", "borrow", "contribution", "ret"]
BENCH_MAX_GROSS = 1e9          # the engine must never reject an order of the ledger
AGREEMENT = 1e-9


# ------------------------------------------------------------------ what is traded
@dataclass(frozen=True)
class Cell:
    """One cell of the grid. ``cap``: no entry at |z| >= cap. ``stop_blocks_flat``: with
    ``stop: four``, |z| > 4 blocks the pair also when no position is open (the literal reading;
    False is the other one, kept to count how often they differ)."""

    entry: float
    exit: str                  # "zero" | "half" | "half_literal"
    stop: str                  # "none" | "four"
    cap: float = np.inf
    stop_level: float = np.inf
    half_level: float = 0.5
    stop_blocks_flat: bool = True


def cell_of(params: dict, rule: dict | None = None) -> Cell:
    rule = rule or RULE
    return Cell(entry=float(params["entry"]), exit=params["exit"], stop=params["stop"],
                cap=rule["entry_cap"], stop_level=rule["stop_level"],
                half_level=rule["half_level"])


@dataclass(frozen=True)
class Pair:
    """A pair of one cohort: price columns, the signal and how the gross is split."""

    x: int                     # column of the panel's prices
    y: int
    offset: int                # row of z[0]
    z: np.ndarray              # signal from the closes of row offset, offset+1, ...; NaN: none
    weights: tuple             # share of the pair's gross in x and in y
    info: dict                 # names and selection figures, for the trade list


@dataclass(frozen=True)
class Cohort:
    first: int                 # row F (len(days): the next planned session)
    last: int | None           # row L; None: beyond the next planned session
    pairs: tuple


def spread_pair(s: select_pairs.Stocks, column: dict, f: int, last: int | None,
                chosen: dict) -> Pair:
    """A selected cointegration pair with its z(t) = (log x - beta log y - mean) / sd."""
    n = len(s.days)
    lo, hi = f - 1, n if last is None else min(last + 1, n)
    at = {name: k for k, name in enumerate(s.names)}
    i, j = at[chosen["x"]], at[chosen["y"]]
    spread = np.log(s.close[lo:hi, i]) - chosen["beta"] * np.log(s.close[lo:hi, j])
    beta = chosen["beta"]
    return Pair(x=column[chosen["x"]], y=column[chosen["y"]], offset=lo,
                z=(spread - chosen["mean"]) / chosen["sd"],
                weights=(1.0 / (1.0 + beta), beta / (1.0 + beta)), info=dict(chosen))


def spread_cohorts(s: select_pairs.Stocks, columns: pd.Index, rows: list[tuple],
                   selections: dict) -> list[Cohort]:
    column = {name: k for k, name in enumerate(columns)}
    return [Cohort(f, last, tuple(spread_pair(s, column, f, last, p) for p in selections[f][0]))
            for f, last in rows]


# ------------------------------------------------------------------ stage 1: the trades
@dataclass
class Leg:
    col: int
    sign: int                  # +1 long, -1 short
    weight: float              # share of the pair's gross
    exit: int | None = None    # fill row of the exit; None: open at the end of the data
    price: float = np.nan      # NaN: the close; else the last price after the haircut


@dataclass
class Trade:
    cohort: int
    pair: int
    entry: int                 # fill row
    side: int                  # sign of z at the signal: +1 = short x, long y
    z_entry: float
    legs: tuple
    reason: str = "open"
    exit_signal: int | None = None
    z_exit: float = np.nan


@dataclass
class Schedule:
    trades: list
    enter: dict                # row t -> [(cohort, pair, side)] decided for t, filled or not
    leave: dict                # row t -> [trade number] that should be closed on t
    missed: list               # (t, cohort, pair): entry wanted, a leg without a close
    waited: list               # (t, trade number): exit wanted, a leg without a close


def _back(z: float, side: int, cell: Cell) -> bool:
    if cell.exit == "zero":
        return side * z <= 0
    if cell.exit == "half":
        return side * z < cell.half_level
    if cell.exit == "half_literal":
        return abs(z) < cell.half_level
    raise ValueError(f"unknown exit {cell.exit!r}")


def _run_pair(out: Schedule, k: int, p: int, cohort: Cohort, cell: Cell, price: np.ndarray,
              has: np.ndarray, rule: dict) -> None:
    pair, last, n = cohort.pairs[p], cohort.last, len(price)
    z, offset = pair.z.tolist(), pair.offset
    haircut = rule["no_price_return"]
    number, trade, pending, blocked, gap = -1, None, None, False, [0, 0]
    for t in range(cohort.first, n + 1):           # row n: decisions only
        inside = last is None or t <= last
        if not inside and trade is None:
            break
        u = z[t - 1 - offset] if inside and 0 <= t - 1 - offset < len(z) else np.nan
        known = u == u
        if known and cell.stop == "four":
            if abs(u) > cell.stop_level and (cell.stop_blocks_flat or trade is not None):
                blocked = True
            elif abs(u) < cell.entry:
                blocked = False

        side = 0
        if trade is not None:
            if pending is None:
                reason = None
                if known and cell.stop == "four" and abs(u) > cell.stop_level:
                    reason = "stop"
                elif known and _back(u, trade.side, cell):
                    reason = "zero" if cell.exit == "zero" else "half"
                elif last is not None and t >= last:
                    reason = "end"
                if reason:
                    pending = (reason, t - 1, u)
            if pending:
                out.leave.setdefault(t, []).append(number)
        elif (inside and (last is None or t < last) and known and not blocked
              and cell.entry < abs(u) < cell.cap):
            side = 1 if u > 0 else -1
            out.enter.setdefault(t, []).append((k, p, side))

        if t >= n:
            break
        if side:
            if not (has[t, pair.x] and has[t, pair.y]):
                out.missed.append((t, k, p))
            else:
                number = len(out.trades)
                trade = Trade(k, p, t, side, u,
                              (Leg(pair.x, -side, pair.weights[0]),
                               Leg(pair.y, side, pair.weights[1])))
                out.trades.append(trade)
                gap = [0, 0]
        elif trade is not None and t > trade.entry:
            for i, leg in enumerate(trade.legs):
                if leg.exit is None:
                    gap[i] = 0 if has[t, leg.col] else gap[i] + 1
                    if gap[i] >= rule["no_price_sessions"]:
                        leg.exit = t
                        worth = haircut["long"] if leg.sign > 0 else haircut["short"]
                        leg.price = float(price[t - gap[i], leg.col] * (1.0 + worth))
                        pending = ("no_price", t, np.nan)
            if pending:
                rest = [leg for leg in trade.legs if leg.exit is None]
                if all(has[t, leg.col] for leg in rest):
                    for leg in rest:
                        leg.exit = t
                    trade.reason, trade.exit_signal, trade.z_exit = pending
                    trade, pending = None, None
                elif rest:
                    out.waited.append((t, number))


def schedule(cohorts: list[Cohort], cell: Cell, price: np.ndarray,
             rule: dict | None = None) -> Schedule:
    """Every trade of every cohort. ``price``: the panel's prices as an array (only whether a
    close exists and, for the 5-session rule, the last one, are read)."""
    rule = rule or RULE
    has = np.isfinite(price)
    out = Schedule([], {}, {}, [], [])
    for k, cohort in enumerate(cohorts):
        for p in range(len(cohort.pairs)):
            _run_pair(out, k, p, cohort, cell, price, has, rule)
    return out


# ------------------------------------------------------------------ stage 2: the account
@dataclass
class Ledger:
    daily: pd.DataFrame          # the engine's columns, evaluation window
    held: pd.DataFrame           # weights at the start of each day, netted per instrument
    after: pd.DataFrame          # weights after each close (its trades done): every row,
    #                              only the instruments that were ever held
    contributions: pd.Series     # per instrument, evaluation window
    trades: pd.DataFrame         # one row per pair trade
    orders: pd.DataFrame         # the same trades as orders of bench.events
    haircuts: list               # (row, column, price) of the closes after 5 sessions
    intent: pd.DataFrame | None  # row t: the book wanted for the close of t+1
    by_day: pd.Series            # sum of the trades' contributions of each day
    diagnostics: dict


def _legs(sched: Schedule) -> dict[str, np.ndarray]:
    """Two rows per trade as arrays; an open leg has ``exit`` = NEVER."""
    rows = [(i, t.cohort, leg.col, leg.sign, leg.weight, t.entry,
             NEVER if leg.exit is None else leg.exit, leg.price)
            for i, t in enumerate(sched.trades) for leg in t.legs]
    names = ("trade", "cohort", "col", "sign", "weight", "entry", "exit", "price")
    kinds = (np.int64, np.int64, np.int64, float, float, np.int64, np.int64, float)
    return {name: np.array([row[k] for row in rows], dtype=kind)
            for k, (name, kind) in enumerate(zip(names, kinds, strict=True))}


def account(cohorts: list[Cohort], sched: Schedule, prices: pd.DataFrame, rf: pd.Series,
            costs: engine.Costs, *, start: int, end: int, tbill: bool = True, ppy: int = 252,
            intent: bool = False, rule: dict | None = None) -> Ledger:
    """Book the trades of ``sched`` on the days 0..end; rows ``start..end`` are reported.
    Positions that are open at the end stay open, marked at their last price."""
    rule = rule or RULE
    days, names = prices.index, list(prices.columns)
    price, bill = prices.to_numpy(float), rf.to_numpy(float)
    n, m, n_cohorts = end + 1, len(names), len(cohorts)
    if not isinstance(costs.bps, int | float) or not isinstance(costs.borrow_bps, int | float):
        raise ValueError("one cost rate for all instruments")
    bps = costs.bps / 1e4
    borrow_day, spread_day = costs.borrow_bps / 1e4 / ppy, costs.financing_spread / ppy
    slots, per_slot = rule["cohort_months"], rule["pairs_per_cohort_slot"]

    legs = _legs(sched)
    count, n_trades = len(legs["trade"]), len(sched.trades)
    shares, mark, weight_in = np.zeros(count), np.zeros(count), np.zeros(count)
    entering: dict[int, list] = {}
    for one, t in enumerate(legs["entry"]):
        entering.setdefault(int(t), []).append(one)
    starting: dict[int, list] = {}
    for k, cohort in enumerate(cohorts):
        starting.setdefault(cohort.first, []).append(k)

    names_of = ("pre", "gross", "rf", "exposure", "long", "short", "turnover", "cost", "borrow",
                "financing", "cash_income", "n_pos")
    cols = {name: np.zeros(n) for name in names_of}
    held, after = np.zeros((n, m)), np.zeros((n, m))
    window = {key: np.zeros(n_trades) for key in ("price", "cost", "borrow")}   # NAV units
    life = {key: np.zeros(n_trades) for key in ("price", "cost", "borrow", "gross")}  # money
    by_day, per_name = np.zeros(n), np.zeros(m)
    wanted = np.full((n, m), np.nan) if intent else None
    first_intent = min((c.first for c in cohorts), default=n + 1) - 1

    capital, live = np.zeros(n_cohorts), np.zeros(n_cohorts, dtype=bool)
    ends = np.array([NEVER if c.last is None else c.last for c in cohorts], dtype=np.int64)
    open_legs = np.zeros(0, dtype=int)
    over_capital = negative_leftover = 0
    nav = 1.0
    for t in range(n):
        for k in starting.get(t, ()):
            capital[k], live[k] = nav / slots, True
        if len(open_legs):
            busy = np.bincount(legs["cohort"][open_legs], minlength=n_cohorts) > 0
        else:
            busy = np.zeros(n_cohorts, dtype=bool)
        done = live & (ends < t) & ~busy
        capital[done], live[done] = 0.0, False

        act = open_legs
        cohort, col, trade = legs["cohort"][act], legs["col"][act], legs["trade"][act]
        value = shares[act] * mark[act]
        long_value, short_value = np.maximum(value, 0.0), np.maximum(-value, 0.0)
        long, short = long_value.sum(), short_value.sum()
        borrow = short_value * borrow_day
        income = max(0.0, nav - long) * bill[t] if tbill else 0.0
        financing = max(0.0, long - nav) * (bill[t] + spread_day)
        long_of = np.bincount(cohort, long_value, minlength=n_cohorts)
        own_income = (np.where(live, np.maximum(0.0, capital - long_of), 0.0) * bill[t]
                      if tbill else np.zeros(n_cohorts))
        over_capital += bool((live & (long_of > capital + 1e-12)).any())
        negative_leftover += bool(live.any() and nav - capital[live].sum() < -1e-12)
        at_start = capital.copy()
        held[t] = np.bincount(col, value / nav, minlength=m)

        # marks and exits at the close
        out = legs["exit"][act] == t
        px = np.where(out & ~np.isnan(legs["price"][act]), legs["price"][act], price[t, col])
        seen = np.isfinite(px)
        pnl = np.where(seen, shares[act] * (np.where(seen, px, 0.0) - mark[act]), 0.0)
        mark[act] = np.where(seen, px, mark[act])
        sold = np.where(out, np.abs(shares[act]) * mark[act], 0.0)
        cost_out = sold * bps

        # entries at the close
        new = np.array(entering.get(t, ()), dtype=int)
        value_new = at_start[legs["cohort"][new]] / per_slot * legs["weight"][new]
        shares[new] = legs["sign"][new] * value_new / price[t, legs["col"][new]]
        mark[new] = price[t, legs["col"][new]]
        weight_in[new] = value_new / nav
        cost_in = value_new * bps

        cost_total = cost_out.sum() + cost_in.sum()
        nav_pre = nav + pnl.sum() + income - financing - borrow.sum()
        if not (nav_pre > 0 and nav_pre - cost_total > 0):
            raise engine.Ruin(days[t], "the pairs account")
        for key, amount in (("pre", nav_pre - nav), ("gross", pnl.sum() + income),
                            ("long", long), ("short", short), ("exposure", long + short),
                            ("borrow", borrow.sum()), ("financing", financing),
                            ("cash_income", income)):
            cols[key][t] = amount / nav
        cols["cost"][t] = cost_total / nav_pre
        cols["turnover"][t] = (sold.sum() + value_new.sum()) / nav_pre
        cols["rf"][t], cols["n_pos"][t] = bill[t], len(act)

        new_trade = legs["trade"][new]
        for key, money, which in (("price", pnl, trade), ("borrow", borrow, trade),
                                  ("cost", cost_out, trade), ("cost", cost_in, new_trade)):
            np.add.at(life[key], which, money)
            if t >= start:
                np.add.at(window[key], which, money / nav)
        np.add.at(life["gross"], new_trade, value_new)
        if t >= start:
            by_day[t] = (pnl.sum() - borrow.sum() - cost_total) / nav
            np.add.at(per_name, col, (pnl - borrow - cost_out) / nav)
            np.add.at(per_name, legs["col"][new], -cost_in / nav)

        capital += np.bincount(cohort, pnl - borrow - cost_out, minlength=n_cohorts)
        capital -= np.bincount(legs["cohort"][new], cost_in, minlength=n_cohorts)
        capital += own_income
        nav = nav_pre - cost_total
        open_legs = np.concatenate([act[~out], new])
        after[t] = np.bincount(legs["col"][open_legs], shares[open_legs] * mark[open_legs] / nav,
                               minlength=m)

        if wanted is not None and t >= first_intent:
            wanted[t] = _wanted_book(cohorts, sched, legs, shares, mark, open_legs, capital,
                                     nav, t + 1, m, slots, per_slot)

    daily = pd.DataFrame(engine.finish_columns({k: v[start:] for k, v in cols.items()}),
                         index=days[start:n])
    held_frame = pd.DataFrame(held[start:], index=days[start:n], columns=names)
    ever = np.flatnonzero((after != 0).any(axis=0))
    after_frame = pd.DataFrame(after[:, ever], index=days[:n], columns=[names[j] for j in ever])
    rows_kept = None
    if wanted is not None:
        keep = np.arange(max(first_intent, 0), n)
        rows_kept = pd.DataFrame(wanted[keep], index=days[keep], columns=names)
    trades = _trade_table(cohorts, sched, legs, days, window, life, weight_in, n)
    orders = _order_table(sched, legs, days, names, weight_in, n)
    haircuts = [(int(x), int(c), float(p)) for x, c, p in
                zip(legs["exit"], legs["col"], legs["price"], strict=True)
                if not np.isnan(p) and x < n]
    diagnostics = {
        "n_trades": int((legs["entry"] < n).sum() // 2), "n_forced_no_price": len(haircuts),
        "entries_without_a_price": sum(t < n for t, _, _ in sched.missed),
        "days_an_exit_waited": sum(t < n for t, _ in sched.waited),
        "days_a_cohort_is_long_beyond_its_capital": int(over_capital),
        "days_the_leftover_cash_is_negative": int(negative_leftover),
        "max_gross": float(daily["exposure"].max()) if len(daily) else 0.0}
    return Ledger(daily=daily, held=held_frame,
                  after=after_frame,
                  contributions=pd.Series(per_name, index=names),
                  trades=trades, orders=orders, haircuts=haircuts, intent=rows_kept,
                  by_day=pd.Series(by_day[start:], index=days[start:n]), diagnostics=diagnostics)


def _wanted_book(cohorts, sched, legs, shares, mark, open_legs, capital, nav, t, m, slots,
                 per_slot) -> np.ndarray:
    """The book wanted for the close of ``t``, from what is known at the close of t-1: the
    positions, less those to be closed, plus those to be opened (whether or not the fill day
    will have a price)."""
    value = shares[open_legs] * mark[open_legs]
    keep = ~np.isin(legs["trade"][open_legs], sched.leave.get(t, []))
    out = np.bincount(legs["col"][open_legs][keep], value[keep] / nav, minlength=m)
    for k, p, side in sched.enter.get(t, ()):
        money = nav / slots if cohorts[k].first == t else capital[k]
        pair = cohorts[k].pairs[p]
        out[pair.x] += -side * pair.weights[0] * money / per_slot / nav
        out[pair.y] += side * pair.weights[1] * money / per_slot / nav
    return out


def _trade_table(cohorts, sched, legs, days, window, life, weight_in, n) -> pd.DataFrame:
    ext = select_pairs.extended_days(days)
    rows = []
    for i, trade in enumerate(sched.trades):
        if trade.entry >= n:
            continue
        cohort = cohorts[trade.cohort]
        info = cohort.pairs[trade.pair].info
        exits = [leg.exit for leg in trade.legs]
        closed = all(x is not None and x < n for x in exits)
        last = max(exits) if closed else None
        rows.append({
            "trade": i, "cohort": ext[cohort.first], "x": info["x"], "y": info["y"],
            "sector": info.get("sector", ""), "rank": info.get("rank", 0),
            "side": "short_x" if trade.side > 0 else "long_x",
            "signal_date": days[trade.entry - 1], "entry_date": days[trade.entry],
            "exit_date": days[last] if closed else pd.NaT,
            "sessions": (last if closed else n - 1) - trade.entry,
            "z_entry": trade.z_entry, "z_exit": trade.z_exit if closed else np.nan,
            "reason": trade.reason if closed else "open", "gross_at_entry": np.nan,
            "price": window["price"][i], "cost": window["cost"][i],
            "borrow": window["borrow"][i],
            "contribution": window["price"][i] - window["cost"][i] - window["borrow"][i],
            "ret": ((life["price"][i] - life["cost"][i] - life["borrow"][i]) / life["gross"][i]
                    if life["gross"][i] > 0 else np.nan)})
    table = pd.DataFrame(rows, columns=TRADE_COLUMNS)
    if len(table):
        gross = np.bincount(legs["trade"], weight_in, minlength=len(sched.trades))
        table["gross_at_entry"] = gross[table["trade"].to_numpy()]
    return table


def _order_table(sched, legs, days, names, weight_in, n) -> pd.DataFrame:
    rows = []
    for one in range(len(legs["trade"])):
        entry, leg_exit = int(legs["entry"][one]), int(legs["exit"][one])
        if entry >= n:
            continue
        trade = sched.trades[legs["trade"][one]]
        rows.append({
            "id": one, "symbol": names[legs["col"][one]],
            "side": "long" if legs["sign"][one] > 0 else "short", "weight": weight_in[one],
            "priority": one, "signal_date": days[entry - 1], "entry_date": days[entry],
            "entry_at": "close", "exit_at": "close",
            "exit_date": days[leg_exit] if leg_exit < n else None,
            "exit_price": legs["price"][one] if leg_exit < n else np.nan,
            "exit_reason": trade.reason})
    return pd.DataFrame(rows, columns=["id", "symbol", "side", "weight", "priority",
                                       "signal_date", "entry_date", "entry_at", "exit_at",
                                       "exit_date", "exit_price", "exit_reason"])


# ------------------------------------------------------------------ stage 3: through the bench
def price_ranges(prices: pd.DataFrame, haircuts: list) -> dict[str, pd.DataFrame]:
    """The open-high-low-close frames ``bench.events`` wants: the close everywhere (the rule
    fills at closes only), and on a day of a close after 5 sessions without a price a range that
    holds that price."""
    low, high = prices.to_numpy(float).copy(), prices.to_numpy(float).copy()
    for row, col, value in haircuts:
        low[row, col] = np.fmin(low[row, col], value)
        high[row, col] = np.fmax(high[row, col], value)
    frame = dict(index=prices.index, columns=prices.columns)
    return {"open": prices, "high": pd.DataFrame(high, **frame),
            "low": pd.DataFrame(low, **frame), "close": prices}


def ended_series(prices: pd.DataFrame, ledger: Ledger) -> tuple[dict, list]:
    """The one case the bench cannot book as the rule says: a series that ends while a position
    is open. ``bench.events`` closes it the day after the last price with one return per name;
    the rule closes it after 5 sessions, -30% for a long and 0% for a short. Returns the returns
    to hand to the bench and the list of such names (date, name, sides)."""
    values = prices.to_numpy(float)
    day, _ = engine.delisting_table(values, list(prices.columns), None)
    returns, listed = {}, []
    orders = ledger.orders
    for j in np.flatnonzero(day >= 0):
        name, t = prices.columns[j], prices.index[day[j]]
        held = orders[(orders["symbol"] == name) & (orders["entry_date"] < t)
                      & (orders["exit_date"].isna() | (orders["exit_date"] >= t))]
        if not len(held):
            continue
        sides = sorted(set(held["side"]))
        returns[name] = (RULE["no_price_return"]["short"] if sides == ["short"]
                         else RULE["no_price_return"]["long"])
        listed.append({"date": str(t.date()), "instrument": name, "sides": sides,
                       "positions": int(len(held))})
    return returns, listed


def agreement(result, ledger: Ledger) -> float:
    """The largest difference between the bench's run and the ledger: daily columns, weights,
    contributions per instrument."""
    gaps = [np.abs(result.daily[c].to_numpy() - ledger.daily[c].to_numpy()).max()
            for c in engine.COLUMNS]
    gaps.append(np.abs(result.held.to_numpy() - ledger.held.to_numpy()).max())
    gaps.append(np.abs(result.contributions.to_numpy()
                       - ledger.contributions.to_numpy()).max())
    return float(max(gaps))


def through_bench(panel, ledger: Ledger, costs: engine.Costs, *, cash: str,
                  info) -> events.EventResult:
    """The official run of one cell or book: ``events.run_events`` on the ledger's orders (a
    real panel writes its registry row there). The result carries the ledger's trade figures in
    ``diagnostics["pairs"]``, with the largest difference to the ledger."""
    returns, listed = ended_series(panel.prices, ledger)
    result = events.run_events(
        panel, ledger.orders, costs, cash=cash, info=info,
        ohlc=price_ranges(panel.prices, ledger.haircuts), max_gross=BENCH_MAX_GROSS,
        missing="hold", delisting=returns or None)
    result.diagnostics["pairs"] = {
        **ledger.diagnostics, "bench_cannot_book": listed,
        "largest_difference_to_the_ledger": agreement(result, ledger),
        "rejected_by_the_bench": int(len(result.rejected))}
    return result


def rows_of(panel) -> tuple[int, int]:
    return engine.eval_window(panel.prices.index, panel.eval_start, panel.eval_end)


def book(panel, cohorts: list[Cohort], cell: Cell, costs: engine.Costs, *, cash: str = "tbill",
         intent: bool = False, rule: dict | None = None) -> Ledger:
    """Stages 1 and 2 on a panel."""
    rule = rule or RULE
    start, end = rows_of(panel)
    sched = schedule(cohorts, cell, panel.prices.to_numpy(float), rule)
    return account(cohorts, sched, panel.prices, panel.rf, engine.costs_for(panel, costs),
                   start=start, end=end, tbill=cash == "tbill", ppy=panel.ppy, intent=intent,
                   rule=rule)


def prepare(panel, rule: dict | None = None, cache=None) -> tuple:
    """``(stocks, cohort rows, selections, cohorts)`` of a panel: one selection for all cells."""
    rule = rule or RULE
    s = select_pairs.stocks_of(panel)
    rows = select_pairs.cohort_rows(s.days, panel.eval_start, rule["cohort_months"])
    selections = select_pairs.select_all(s, [f for f, _ in rows], rule, cache)
    return s, rows, selections, spread_cohorts(s, panel.prices.columns, rows, selections)


# ------------------------------------------------------------------ what others ask for
def weights(panel, entry: float, exit: str, stop: str, rule: dict | None = None
            ) -> pd.DataFrame:
    """The order intent of one cell as a weights frame: row t is the book wanted for the close
    of t+1, from data through the close of t. For the look-ahead probe; no result."""
    rule = rule or RULE
    cohorts = prepare(panel, rule)[3]
    cell = cell_of({"entry": entry, "exit": exit, "stop": stop}, rule)
    costs = engine.Costs(**prereg.load(select_pairs.CANDIDATE).costs)
    return book(panel, cohorts, cell, costs, intent=True, rule=rule).intent


def held_weights(panel, rule: dict | None = None) -> dict:
    """``{"cells": {combo_key: weights}, "average": weights, "net": date x (cells, average)}``
    from the panel's first evaluated day to its last (clarification C15).

    ``panel``: what ``data.fetch_stocks`` returns through the guard (for ``etf_pairs``:
    ``data.fetch_funds`` with ``rule=select_pairs.fund_rule()``). ``held[t]`` are the weights at
    the START of day t as fractions of the cell's NAV, netted per instrument; ``net[t]`` is the
    return of day t after costs. No statistic, no registry row. ``net`` is the ledger's, which
    equals the registered bench run to 1e-9 (column ``net`` of
    ``<store>/nl_results/pairs_vecm/{dev,locked}/daily/<path>.parquet``)."""
    pre = prereg.load(select_pairs.CANDIDATE)
    costs = engine.Costs(**pre.costs)
    cohorts = prepare(panel, rule)[3]
    cells, net = {}, {}
    for params in _grid(pre.grid):
        key = engine.combo_key(params)
        one = book(panel, cohorts, cell_of(params, rule), costs, cash=pre.cash, rule=rule)
        cells[key], net[key] = one.held, one.daily["net"]
    table = pd.DataFrame(net)
    table["average"] = table.mean(axis=1)
    return {"cells": cells, "average": sum(cells.values()) / len(cells), "net": table}


def _grid(grid: dict) -> list[dict]:
    from bench import validate

    return validate.grid_cells(grid)
