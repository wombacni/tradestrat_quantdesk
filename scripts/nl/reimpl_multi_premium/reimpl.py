"""Blind re-implementation of ``multi_premium`` (worker 3), written from the frozen text alone.

Sources: prereg/multi_premium.md and the six sleeve files, prereg/README.md, PROTOCOL.md (A1,
A11), CLARIFICATIONS.md C17. pandas and numpy only; own simulation, no bench code.

Input (the only thing shared with the developer, as a format):
  prices     session x instrument total-return levels, NaN before listing and after delisting
  rf         daily T-bill return per session (decimal)
  sleeves    name -> {"net": Series, "cells": {key: {"orders": DataFrame, "held": DataFrame}}}
             names are the pre-registration ids; crypto_trend has "net" only, on calendar days
  delisting  instrument -> return booked on the session after its last price
  costs      instrument -> basis points per side, "*" for all others

``run`` returns the four grid cells and their average; ``replication`` the futures combination.

READING n fills a gap with a reading handed to me (C17 confirms them);
CHOICE n is my own literal reading where the text leaves room. Each lives in one place.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- frozen numbers
BUDGETS = {"rb_core": 1.0, "xa_trend": 1.0, "mom_div": 0.5, "crypto_trend": 0.25}
CAPS = {"mom_div": 0.20, "crypto_trend": 0.05}
SURPLUS_TO = "rb_core"
OVERLAYS = {"tsy_eom": 0.5, "muni_cef_january": 0.3}
CRYPTO = "crypto_trend"
CRYPTO_ASSET = "CRYPTO_SLEEVE"  # the synthetic instrument of C17.5
ROSTER = (*BUDGETS, *OVERLAYS)
WINDOWS = {"sd_252": 252, "sd_756": 756}
OVERLAY_SETTINGS = ("with", "without")
MIN_RETURNS = 252
SIGMA_FLOOR = 0.06
BAND = 0.02
GROSS_CAP = 1.3
YEAR = 252
SHORT_BORROW = 0.005
FINANCING_SPREAD = 0.025  # amendment A1
TOL = 1e-12
START = "2009-01-02"  # READING 1: first order decided at the close before, filled this day
REPLICATION_START = "1985-07-01"


# ---------------------------------------------------------------- the share rule
def compound_onto(daily: pd.Series, sessions: pd.DatetimeIndex) -> pd.Series:
    """READING 2: a day counts to the next session on or after it.

    NaN before the first and after the last covered session. Days after the last session of
    ``sessions`` are not used.
    """
    daily = daily.dropna()
    out = pd.Series(np.nan, index=sessions)
    if daily.empty:
        return out
    if daily.index[0] < sessions[0] - pd.Timedelta(days=7):
        raise ValueError("daily series starts long before the session calendar")
    pos = sessions.searchsorted(daily.index, side="left")
    inside = pos < len(sessions)
    grown = pd.Series(1.0 + daily.to_numpy()[inside]).groupby(pos[inside]).prod() - 1.0
    if len(grown):
        out.iloc[grown.index[0] : grown.index[-1] + 1] = 0.0
        out.iloc[grown.index.to_numpy()] = grown.to_numpy()
    return out


def sleeve_sigma(returns: np.ndarray, window: int) -> float | None:
    """Floored yearly volatility; None means the sleeve is absent.

    CHOICE 1: "last 756 sessions, at least 252" = the last min(756, available).
    CHOICE 2: crypto_trend comes here already compounded onto sessions, so also sqrt(252).
    """
    if len(returns) < MIN_RETURNS:
        return None
    return max(SIGMA_FLOOR, float(np.std(returns[-window:], ddof=1)) * np.sqrt(YEAR))


def target_shares(sigma: dict, budgets: dict, caps: dict, surplus_to: str | None) -> dict:
    """c_k: budget over volatility, then the caps; the surplus goes to K1."""
    raw = {k: 0.0 if sigma[k] is None else budgets[k] / sigma[k] for k in budgets}
    total = sum(raw.values())
    c = {k: (v / total if total else 0.0) for k, v in raw.items()}
    surplus = 0.0
    for k, cap in caps.items():
        if k in c and c[k] > cap:
            surplus += c[k] - cap
            c[k] = cap
    if surplus_to in c and sigma[surplus_to] is not None:  # else it stays in cash (A11)
        c[surplus_to] += surplus
    return c


def needs_reset(target, share) -> bool:
    """CHOICE 3: strictly more than 2 points (TOL only absorbs float noise)."""
    return bool(np.any(np.abs(np.asarray(target) - np.asarray(share)) > BAND + TOL))


def share_path(history, budgets, caps, surplus_to, sessions, calendar, start, window) -> dict:
    """Shares over the data sessions from t0, the first decision day.

    history: name -> the sleeve's own returns by session (CHOICE 4: the whole input series,
    also dates before the price panel). Returns frames indexed by session:
      row     shares used by a book row dated t (the new ones if a reset is decided at t)
      after   shares after the close of t
      reset   True where a reset is decided at t
      traded  sum |new - drifted| of a reset filled at the close of t
    and ``monthly``, one line per monthly decision, indexed by the fill day d.
    """
    names = list(budgets)
    first = calendar.searchsorted(pd.Timestamp(start))
    if first == 0 or first >= len(calendar):
        raise ValueError("need a session before the start and one on or after it")
    month = calendar.to_period("M")
    fill_days = {calendar[first]} | {
        calendar[i] for i in range(first + 1, len(calendar)) if month[i] != month[i - 1]
    }
    t0 = calendar[first - 1]
    if t0 not in sessions:
        raise ValueError("the price panel lacks the session before the start")
    days = sessions[sessions >= t0]
    rets = np.column_stack([history[k].reindex(days).fillna(0.0).to_numpy() for k in names])
    own = {k: history[k].dropna() for k in names}

    share = np.zeros(len(names))
    pending = None
    row = np.zeros((len(days), len(names)))
    after = np.zeros((len(days), len(names)))
    reset = np.zeros(len(days), dtype=bool)
    traded = np.zeros(len(days))
    monthly: list[dict] = []
    for i, t in enumerate(days):
        # CHOICE 5: the denominator is 1 + sum(share x r), literally (no bill on unused share)
        share = share * (1.0 + rets[i]) / (1.0 + share @ rets[i])
        if pending is not None:
            traded[i] = np.abs(pending - share).sum()
            share, pending = pending, None
        after[i] = share
        if monthly and monthly[-1]["fill_day"] == t:
            monthly[-1].update({f"share_{k}": share[j] for j, k in enumerate(names)})

        p = calendar.get_loc(t)
        nxt = calendar[p + 1] if p + 1 < len(calendar) else None
        if nxt in fill_days:
            # READING 3: c and share as known after the close of d-1; the reset fills at d
            sigma = {k: sleeve_sigma(own[k].loc[:t].to_numpy(), window) for k in names}
            target = target_shares(sigma, budgets, caps, surplus_to)
            new = np.array([target[k] for k in names])
            hit = needs_reset(new, share)
            line = {"fill_day": nxt, "decided": t, "reset": hit}
            for j, k in enumerate(names):
                line[f"sigma_{k}"] = np.nan if sigma[k] is None else sigma[k]
                line[f"target_{k}"] = new[j]
                line[f"before_{k}"] = share[j]
            monthly.append(line)
            if hit:
                pending, reset[i] = new, True
        row[i] = share if pending is None else pending

    table = pd.DataFrame(monthly)
    return {
        "row": pd.DataFrame(row, index=days, columns=names),
        "after": pd.DataFrame(after, index=days, columns=names),
        "reset": pd.Series(reset, index=days),
        "traded": pd.Series(traded, index=days),
        "monthly": table.set_index("fill_day") if len(table) else table,
    }


# ---------------------------------------------------------------- account and market
def instrument_returns(prices: pd.DataFrame, delisting: dict):
    """Returns, has-a-price mask and delisted-today mask (all arrays, session x instrument).

    A missing price is return 0 and the whole move is booked when the price is back.
    CHOICE 6: only instruments named in ``delisting`` are delisted; any other series that
    stops keeps its value.
    """
    has = prices.notna().to_numpy()
    filled = prices.ffill()
    ret = np.array(filled / filled.shift(1) - 1.0, dtype=float)
    ret[~has | np.isnan(ret)] = 0.0
    gone = np.zeros_like(has)
    for name, last_return in delisting.items():
        if name not in prices.columns:
            continue
        j = prices.columns.get_loc(name)
        seen = np.flatnonzero(has[:, j])
        if seen.size and seen[-1] + 1 < len(prices):
            ret[seen[-1] + 1, j] = last_return
            gone[seen[-1] + 1, j] = True
    return ret, has, gone


def account_day(w: np.ndarray, r: np.ndarray, rf: float, gone: np.ndarray | None = None):
    """READING 4: one day of the account. Returns (return before trading costs, drifted w)."""
    long = w[w > 0].sum()
    short = -w[w < 0].sum()
    gross = (
        float(w @ r)
        + max(0.0, 1.0 - long) * rf
        - max(0.0, long - 1.0) * (rf + FINANCING_SPREAD / YEAR)
        - short * SHORT_BORROW / YEAR
    )
    drifted = w * (1.0 + r) / (1.0 + gross)
    if gone is not None:
        drifted[gone] = 0.0  # proceeds are cash
    return gross, drifted


def fill(drifted: np.ndarray, target: np.ndarray, has: np.ndarray, rate: np.ndarray):
    """Trade to the target; an instrument without a price is left alone. Returns (w, cost)."""
    new = np.where(has, target, drifted)
    return new, float(rate @ np.abs(new - drifted))


class Market:
    """Prices, T-bill and costs as arrays, with the synthetic crypto instrument last."""

    def __init__(self, prices, rf, delisting, costs, crypto: pd.Series):
        if CRYPTO_ASSET in prices.columns:
            raise ValueError(f"{CRYPTO_ASSET} is reserved")
        self.dates = prices.index
        self.instruments = prices.columns.append(pd.Index([CRYPTO_ASSET]))
        ret, has, gone = instrument_returns(prices, delisting)
        coin = crypto.reindex(self.dates)
        self.ret = np.column_stack([ret, coin.fillna(0.0).to_numpy()])
        self.has = np.column_stack([has, coin.notna().to_numpy()])
        self.gone = np.column_stack([gone, np.zeros(len(self.dates), dtype=bool)])
        self.rf = rf.reindex(self.dates).to_numpy(dtype=float)
        bps = [costs[c] if c in costs else costs["*"] for c in prices.columns]
        bps.append(costs.get(CRYPTO_ASSET, 0.0))  # its share changes cost nothing
        self.rate = np.array(bps, dtype=float) / 1e4

    def step(self, w: np.ndarray, i: int, target: np.ndarray | None = None):
        """Day i from start-of-day weights w, then the fill. Returns (net return, new w)."""
        gross, drifted = account_day(w, self.ret[i], self.rf[i], self.gone[i])
        if target is None:
            return gross, drifted
        new, cost = fill(drifted, target, self.has[i], self.rate)
        return (1.0 + gross) * (1.0 - cost) - 1.0, new


# ---------------------------------------------------------------- sleeves and order rows
class Cell:
    """One grid cell of a sleeve, aligned to the market's instruments."""

    def __init__(self, data: dict, market: Market, calendar: pd.DatetimeIndex):
        self.n = len(market.instruments)
        orders, pos = _align(data["orders"], market)
        if orders.index.has_duplicates:
            raise ValueError("two order rows on one day")
        _on_calendar(orders.index, calendar, "order")
        rows = orders.to_numpy(float)
        self.orders = {d: self._full(pos, v) for d, v in zip(orders.index, rows, strict=True)}
        held, self.held_pos = _align(data["held"], market)
        self.held_index = held.index
        self.held_values = held.to_numpy(float)

    def _full(self, pos, values) -> np.ndarray:
        out = np.zeros(self.n)
        out[pos] = values
        return out

    def held(self, day) -> np.ndarray | None:
        if day is None or day not in self.held_index:
            return None
        return self._full(self.held_pos, self.held_values[self.held_index.get_loc(day)])


def _align(frame: pd.DataFrame, market: Market):
    frame = frame.fillna(0.0)
    unknown = [c for c in frame.columns if c not in market.instruments]
    if unknown and (frame[unknown] != 0).to_numpy().any():
        raise KeyError(f"sleeve holds instruments without prices: {unknown[:5]}")
    frame = frame.drop(columns=unknown)
    return frame, market.instruments.get_indexer(frame.columns)


def _on_calendar(dates: pd.DatetimeIndex, calendar: pd.DatetimeIndex, what: str) -> None:
    inside = dates[(dates >= calendar[0]) & (dates <= calendar[-1])]
    if not inside.isin(calendar).all():
        raise ValueError(f"{what} dated on a day that is no session")


def after_close(cell: Cell, t, market: Market, calendar: pd.DatetimeIndex) -> np.ndarray:
    """READING 5: a sleeve's weights after the close of t, from its own engine.

    That is its held row of the next session. Only where the data end at t is that row
    missing; then it is rebuilt from held[t], the returns of t and the order filled at t.
    """
    p = calendar.get_loc(t)
    nxt = calendar[p + 1] if p + 1 < len(calendar) else None
    following = cell.held(nxt)
    if following is not None:
        return following
    today = cell.held(t)
    if today is None:
        if len(cell.held_index) == 0 or t < cell.held_index[0]:
            return np.zeros(cell.n)  # the sleeve has not started
        raise ValueError(f"held weights of a sleeve are missing around {t.date()}")
    i = market.dates.get_loc(t)
    _, weights = market.step(today, i)
    order = cell.orders.get(calendar[p - 1]) if p else None
    if order is not None:
        weights, _ = fill(weights, order, market.has[i], market.rate)
    return weights


def sleeve_weights(cells: list, t, market: Market, calendar: pd.DatetimeIndex) -> np.ndarray:
    """READING 6: grid average = mean over cells of the order row where the cell orders at t,
    else of its weights after the close of t."""
    total = np.zeros(len(market.instruments))
    for cell in cells:
        order = cell.orders.get(t)
        total += order if order is not None else after_close(cell, t, market, calendar)
    return total / len(cells) if cells else total


def overlay_factor(base: np.ndarray, overlay: np.ndarray, cap: float = GROSS_CAP) -> float:
    """CHOICE 7: "multiply both" = both overlays, not the capital sleeves.

    Largest f in [0, 1] with sum |base + f * overlay| <= cap (netted per instrument). The
    gross is convex and piecewise linear in f, so it is solved exactly between the kinks.
    """

    def gross(f: float) -> float:
        return float(np.abs(base + f * overlay).sum())

    if gross(1.0) <= cap + TOL:
        return 1.0
    moving = overlay != 0
    kinks = -base[moving] / overlay[moving]
    points = np.unique(np.concatenate([[0.0, 1.0], kinks[(kinks > 0) & (kinks < 1)]]))
    for lo, hi in zip(points[-2::-1], points[:0:-1], strict=True):
        low = gross(lo)
        if low <= cap + TOL:
            return float(lo + max(0.0, cap - low) * (hi - lo) / (gross(hi) - low))
    return 0.0


def book_rows(path: dict, cells: dict, overlays: dict, market, calendar, cache: dict) -> dict:
    """READING 7: a row is written when a sleeve or overlay cell orders or the shares reset.

    CHOICE 8: also the order of a sleeve whose share is zero writes a row. The cap is applied
    to rows only, never on drift days.
    """

    def weights(name, t):
        if (name, t) not in cache:
            cache[name, t] = sleeve_weights(cells[name], t, market, calendar)
        return cache[name, t]

    watched = [k for k in BUDGETS if k != CRYPTO] + list(overlays)
    order_days = {d for k in watched for cell in cells[k] for d in cell.orders}
    shares = path["row"].to_numpy()
    rows = {}
    for i, t in enumerate(path["row"].index):
        if not (path["reset"].iat[i] or t in order_days):
            continue
        book = np.zeros(len(market.instruments))
        for j, name in enumerate(path["row"].columns):
            if name == CRYPTO:
                book[-1] += shares[i, j]
            elif shares[i, j]:
                book += shares[i, j] * weights(name, t)
        if overlays:
            extra = sum(multiple * weights(k, t) for k, multiple in overlays.items())
            book = book + overlay_factor(book, extra) * extra
        rows[t] = book
    return rows


def simulate(rows: dict, market: Market, first: int):
    """Run the book from the first fill day. Returns (net, start-of-day weights)."""
    count = len(market.dates) - first
    held = np.zeros((count, len(market.instruments)))
    net = np.zeros(count)
    w = np.zeros(len(market.instruments))
    for n, i in enumerate(range(first, len(market.dates))):
        held[n] = w
        net[n], w = market.step(w, i, rows.get(market.dates[i - 1]))
    index = market.dates[first:]
    return pd.Series(net, index=index), pd.DataFrame(held, index=index, columns=market.instruments)


# ---------------------------------------------------------------- the two entry points
def run(prices, rf, sleeves, delisting, costs, start=START, end=None, calendar=None) -> dict:
    """The four grid cells and their average.

    calendar: all session dates, known in advance (default: the price index before ``end``);
    needed to know that the last data day is a month end.

    Returns {"cells": {"sd_252_with": {"net", "excess", "orders", "weights"}, ...},
             "average": {"net", "excess", "weights"}, "shares": {"sd_252": table, ...}}.
    Orders are dated by the decision day; weights are those held during the day.
    """
    calendar = prices.index if calendar is None else pd.DatetimeIndex(calendar)
    if end is not None:
        prices = prices.loc[:end]
    sessions = prices.index
    for index in (sessions, calendar):
        if not (index.is_monotonic_increasing and index.is_unique):
            raise ValueError("session dates must be sorted and unique")
    if not sessions.isin(calendar).all():
        raise ValueError("price dates outside the calendar")
    missing = [k for k in ROSTER if k not in sleeves]
    if missing:
        raise KeyError(f"sleeves missing from the input: {missing}")
    for k in ROSTER:
        if k != CRYPTO:
            _on_calendar(sleeves[k]["net"].index, calendar, f"{k} return")

    crypto = compound_onto(sleeves[CRYPTO]["net"], calendar)
    history = {k: sleeves[k]["net"].dropna() for k in BUDGETS if k != CRYPTO}
    history[CRYPTO] = crypto.dropna()
    market = Market(prices, rf, delisting, costs, crypto)
    cells = {
        k: [Cell(c, market, calendar) for c in sleeves[k]["cells"].values()]
        for k in ROSTER
        if k != CRYPTO
    }
    paths = {
        vol: share_path(history, BUDGETS, CAPS, SURPLUS_TO, sessions, calendar, start, window)
        for vol, window in WINDOWS.items()
    }
    first = sessions.searchsorted(calendar[calendar.searchsorted(pd.Timestamp(start))])
    if np.isnan(market.rf[first - 1 :]).any():
        raise ValueError("rf is missing on a session that is used")

    cache: dict = {}
    out: dict = {}
    for vol, path in paths.items():
        for setting in OVERLAY_SETTINGS:
            overlays = OVERLAYS if setting == "with" else {}
            rows = book_rows(path, cells, overlays, market, calendar, cache)
            net, held = simulate(rows, market, first)
            out[f"{vol}_{setting}"] = {
                "net": net,
                "excess": net - rf.reindex(net.index),
                "orders": pd.DataFrame.from_dict(
                    rows, orient="index", columns=market.instruments, dtype=float
                ),
                "weights": held,
            }
    # READING 8: headline = the four cells as equal sub-accounts (mean of the daily returns)
    average = {
        key: sum(cell[key] for cell in out.values()) / len(out)
        for key in ("net", "excess", "weights")
    }
    return {
        "cells": out,
        "average": average,
        "shares": {vol: path["monthly"] for vol, path in paths.items()},
    }


def replication(core, trend, start=REPLICATION_START, end=None, reset_bps: float = 0.0) -> dict:
    """K1 and K2 as two daily excess-return series under the same share rule.

    Budgets 1 and 1, no caps, floor 6%, 2% band, rf = 0, no netting, no overlays; resets are
    free (``reset_bps`` = 5 gives the version C17.9 shows beside it). CHOICE 9: the trend
    series is compounded onto the dates of the core series, and the first order follows the
    same start convention as the book.
    """
    core = core.dropna() if end is None else core.dropna().loc[:end]
    dates = core.index
    history = {"core": core, "trend": compound_onto(trend, dates).dropna()}
    budgets = {"core": 1.0, "trend": 1.0}
    cells, shares = {}, {}
    for vol, window in WINDOWS.items():
        path = share_path(history, budgets, {}, None, dates, dates, start, window)
        days = path["after"].index
        rets = pd.DataFrame({k: history[k].reindex(days) for k in budgets}).fillna(0.0)
        gross = (path["after"].shift(1).fillna(0.0) * rets).sum(axis=1)
        net = (1.0 + gross) * (1.0 - reset_bps / 1e4 * path["traded"]) - 1.0
        cells[vol] = net.iloc[1:]  # from the first fill day
        shares[vol] = path["monthly"]
    return {"cells": cells, "average": sum(cells.values()) / len(cells), "shares": shares}
