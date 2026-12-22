"""Whole-share simulation: the same weights as :mod:`bench.engine`, held as whole shares in a
dollar account (DESIGN.md, ``shares.py``).

Day t, in this order
    start      positions of the close of t-1, marked at that close. Interest on free cash
               max(0, NAV - long), financing on max(0, long - NAV) at rf + spread, borrow on the
               value of shorts.
    ex-date    dividends per share go to cash for the shares held at the previous close (shorts
               pay); on a day with a split and a dividend, the dividend is per share before the
               split. Splits multiply the shares; a fraction is paid in cash at the close of t.
    close      positions are marked at close[t]; then, on a fill day, targets are filled at that
               close: shares = target x NAV after this trade's costs / price, rounded toward zero.
The account holds ``capital`` at the close before the first reported day: whatever the warm-up
made of it, positions are rescaled to that size (rounded toward zero, no cost) there.

``net = (1 + pre)(1 - cost) - 1`` and ``net_2x = (1 + pre)(1 - 2 cost) - 1`` as in the engine
(same trades, double trading cost).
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
    read_targets,
    register_run,
    schedule,
    simulate_cells,
)
from .panel import SYNTHETIC_DATASET, SYNTHETIC_PREFIX, Panel


@dataclass
class SharesResult(Result):
    """A :class:`Result` of the whole-share account, plus its comparison with fractional weights.

    ``nav`` and ``shares``: dollars and share counts after each close. ``fractional``: daily
    columns of the engine on the same data as total returns. ``comparison``: see
    :func:`run_shares`.
    """

    nav: pd.Series
    shares: pd.DataFrame
    fractional: pd.DataFrame
    comparison: dict


def toward_zero(x: np.ndarray) -> np.ndarray:
    """Whole units, rounded toward zero; a value within 1e-9 of a whole number is that number."""
    near = np.round(x)
    return np.where(np.abs(x - near) < 1e-9, near, np.trunc(x))


def total_return_prices(close: np.ndarray, dividend: np.ndarray,
                        ratio: np.ndarray) -> np.ndarray:
    """Total-return levels (day x instrument) from prices as traded, dividends per share and split
    ratios. NaN where there is no price; events during a gap count when the price returns."""
    n = close.shape[1]
    out = np.full_like(close, np.nan)
    level, last = np.ones(n), np.full(n, np.nan)
    units, paid = np.ones(n), np.zeros(n)  # per share held at the last price
    for i in range(len(close)):
        paid += units * dividend[i]
        units *= ratio[i]
        has = ~np.isnan(close[i])
        seen = has & ~np.isnan(last)
        level[seen] *= (units[seen] * close[i, seen] + paid[seen]) / last[seen]
        out[i, has] = level[has]
        last[has] = close[i, has]
        units[has], paid[has] = 1.0, 0.0
    return out


def _actions(frame: pd.DataFrame | None, close: pd.DataFrame, what: str,
             none: float) -> np.ndarray:
    """Dividends or splits on the calendar of ``close``; ``none`` where nothing happens."""
    if frame is None:
        return np.full(close.shape, none)
    if not frame.index.isin(close.index).all() or not frame.index.is_unique:
        raise ValueError(f"{what}: dates must be unique trading days of the price calendar")
    if not frame.columns.isin(close.columns).all():
        raise ValueError(f"{what}: unknown instruments")
    out = frame.reindex(index=close.index, columns=close.columns).to_numpy(dtype=float)
    out = np.where(np.isnan(out), none, out)
    if none == 1.0:
        out = np.where(out == 0, 1.0, out)  # some sources write 0 for "no split"
    if not (np.isfinite(out).all() and (out >= 0).all()):
        raise ValueError(f"{what} must be numbers >= 0")
    return out


def _check_close(close: pd.DataFrame) -> None:
    index = close.index
    if not (isinstance(index, pd.DatetimeIndex) and index.is_unique
            and index.is_monotonic_increasing and close.columns.is_unique):
        raise ValueError("close needs sorted unique dates and unique instruments")
    values = close.to_numpy(dtype=float)
    if not (np.isnan(values) | (np.isfinite(values) & (values > 0))).all():
        raise ValueError("close prices must be positive or NaN")


def _context(close: pd.DataFrame, panel: Panel | None, info: RunInfo | None, register: bool):
    """(write a registry row, dataset, ppy, first reported day, last day)."""
    if panel is None:
        if not all(str(c).startswith(SYNTHETIC_PREFIX) for c in close.columns):
            raise ValueError("real data needs the panel it was cut with: pass panel=")
        return False, SYNTHETIC_DATASET, 252, 0, len(close) - 1
    register = check_run(panel, info, register)
    if not (close.index.equals(panel.prices.index)
            and close.columns.isin(panel.prices.columns).all()):
        raise ValueError("close must have the panel's dates and only its instruments")
    start, end = eval_window(close.index, panel.eval_start, panel.eval_end)
    return register, panel.dataset, panel.ppy, start, end


def _size(target: np.ndarray, shares: np.ndarray, price: np.ndarray, tradable: np.ndarray,
          nav_pre: float, bps: np.ndarray, day: pd.Timestamp) -> tuple[np.ndarray, np.ndarray]:
    """Whole-share holdings after the trade and its cost per instrument. Sized from the NAV left
    after those costs, so that a book with gross <= 1 never needs more cash than there is."""
    safe = np.where(tradable, price, 1.0)
    nav = nav_pre
    while True:
        wanted = np.where(tradable, toward_zero(target * nav / safe), shares)
        cost = np.where(tradable, np.abs(wanted - shares) * safe * bps / 1e4, 0.0)
        left = nav_pre - cost.sum()
        if not left > 0:
            raise Ruin(day, "trading costs")
        if left >= nav - 1e-9 * nav_pre:
            return wanted, cost
        nav = left  # NAV only falls and holdings are whole, so this ends


@dataclass
class _Data:
    days: pd.DatetimeIndex
    names: list[str]
    close: np.ndarray
    dividend: np.ndarray
    ratio: np.ndarray
    rf: np.ndarray
    delist_day: np.ndarray
    delist_ret: np.ndarray


def _account(d: _Data, target: np.ndarray, ordered: np.ndarray, bps: np.ndarray,
             borrow_day: np.ndarray, spread_day: float, tbill: bool, missing: str, lag: int,
             start: int, capital: float):
    """The dollar account, day by day. Returns (columns, held, contributions, nav, shares, fills,
    logs) from day ``start``."""
    n_days, n = len(target), len(d.names)
    cols = {c: np.zeros(n_days) for c in ("pre", "gross", "rf", "exposure", "long", "short",
                                          "turnover", "cost", "borrow", "financing",
                                          "cash_income", "n_pos")}
    held, contrib = np.zeros((n_days, n)), np.zeros(n)
    nav_path, share_path = np.zeros(n_days), np.zeros((n_days, n))
    fills: list[tuple[float, int, int]] = []  # weight error, targets rounded to 0, targets
    logs = {"missing_prices": [], "skipped_orders": [], "delistings": []}
    shares, mark = np.zeros(n), np.full(n, np.nan)
    money = nav = float(capital)
    for i in range(n_days):
        day = d.days[i]
        if i == start and start > 0:  # the reported account starts with `capital`
            shares = toward_zero(shares * capital / nav)
            money = capital - np.where(shares != 0, shares * mark, 0.0).sum()
            nav = float(capital)
        value = np.where(shares != 0, shares * mark, 0.0)
        long, short = value[value > 0].sum(), -value[value < 0].sum()
        income = max(0.0, nav - long) * d.rf[i] if tbill else 0.0
        financing = max(0.0, long - nav) * (d.rf[i] + spread_day)
        borrow = np.where(value < 0, -value, 0.0) * borrow_day

        has = ~np.isnan(d.close[i])
        paid = shares * d.dividend[i]
        exact = shares * d.ratio[i]
        whole = toward_zero(exact)
        price = np.where(has, d.close[i], (mark - d.dividend[i]) / d.ratio[i])
        gone = (d.delist_day == i) & (shares != 0)
        for j in np.flatnonzero(gone):
            if np.isnan(d.delist_ret[j]):
                raise MissingPrice(f"{d.names[j]} has no price from {day_text(day)} while held "
                                   "and no delisting return")
            logs["delistings"].append({"date": day_text(day), "instrument": d.names[j],
                                       "weight": value[j] / nav, "return": d.delist_ret[j]})
        price = np.where(gone, price * (1 + d.delist_ret), price)
        for j in np.flatnonzero((shares != 0) & ~has & ~gone):
            if missing == "error":
                raise MissingPrice(f"{d.names[j]} has no price on {day_text(day)} while held")
            logs["missing_prices"].append({"date": day_text(day), "instrument": d.names[j],
                                           "weight": value[j] / nav})
        pnl = np.where(shares != 0, exact * price + paid - value, 0.0)
        in_lieu = np.where(shares != 0, (exact - whole) * price, 0.0)
        n_pos = np.count_nonzero(shares)
        money += paid.sum() + in_lieu.sum() + income - financing - borrow.sum()
        money += np.where(gone, whole * price, 0.0).sum()
        shares = np.where(gone, 0.0, whole)
        mark = price
        nav_pre = money + np.where(shares != 0, shares * mark, 0.0).sum()
        if not nav_pre > 0:
            raise Ruin(day, "market moves")

        cost, traded = np.zeros(n), 0.0
        if ordered[i]:
            blocked = ~has
            if missing == "error" and (blocked & (target[i] != 0)).any():
                j = np.flatnonzero(blocked & (target[i] != 0))[0]
                raise MissingPrice(f"{d.names[j]} has no price on {day_text(day)}, the fill day "
                                   f"of a target (decided {day_text(d.days[i - lag])})")
            for j in np.flatnonzero(blocked & ((target[i] != 0) | (shares != 0))):
                logs["skipped_orders"].append({
                    "date": day_text(day), "decision_date": day_text(d.days[i - lag]),
                    "instrument": d.names[j], "target": target[i, j],
                    "weight": shares[j] * mark[j] / nav_pre if shares[j] else 0.0})
            new, cost = _size(target[i], shares, mark, has, nav_pre, bps, day)
            change = np.where(has, (new - shares) * mark, 0.0)
            money -= change.sum() + cost.sum()
            shares, traded = new, np.abs(change).sum()
            actual = np.where(shares != 0, shares * mark, 0.0) / (nav_pre - cost.sum())
            wanted = has & (target[i] != 0)
            if i >= start:
                fills.append((np.abs(actual - target[i])[has].sum(),
                              int((wanted & (shares == 0)).sum()), int(wanted.sum())))
        check_costs_survivable(day, cost.sum() / nav_pre)

        for key, amount in (("pre", nav_pre - nav), ("gross", pnl.sum() + income),
                            ("long", long), ("short", short), ("exposure", long + short),
                            ("borrow", borrow.sum()), ("financing", financing),
                            ("cash_income", income)):
            cols[key][i] = amount / nav
        cols["cost"][i], cols["turnover"][i] = cost.sum() / nav_pre, traded / nav_pre
        cols["rf"][i], cols["n_pos"][i] = d.rf[i], n_pos
        held[i] = value / nav
        if i >= start:
            contrib += (pnl - borrow - cost) / nav
        nav = nav_pre - cost.sum()
        nav_path[i], share_path[i] = nav, shares
    return ({k: v[start:] for k, v in cols.items()}, held[start:], contrib, nav_path[start:],
            share_path[start:], fills, logs)


def _compare(daily: pd.DataFrame, fractional: pd.DataFrame, fills: list, ppy: int) -> dict:
    a, b = daily["net"].to_numpy(), fractional["net"].to_numpy()
    diff = a - b
    varies = len(a) > 1 and np.ptp(a) > 0 and np.ptp(b) > 0
    errors = [f[0] for f in fills]
    return {
        "tracking_difference": float(diff.mean() * ppy),
        "tracking_error": float(diff.std(ddof=1) * np.sqrt(ppy)) if len(a) > 1 else None,
        "correlation": float(np.corrcoef(a, b)[0, 1]) if varies else None,
        "mean_abs_weight_error": float(np.mean(errors)) if errors else None,
        "targets_rounded_to_zero": sum(f[1] for f in fills),
        "nonzero_targets": sum(f[2] for f in fills),
        "cash_drag": float((fractional["exposure"] - daily["exposure"]).mean()),
    }


def run_shares(close: pd.DataFrame, weights: pd.DataFrame, costs: Costs, *, rf: pd.Series,
               cash: str, capital: float = 100_000.0, lag: int = 1,
               dividends: pd.DataFrame | None = None, splits: pd.DataFrame | None = None,
               missing: str = "error", delisting: Mapping[str, float] | None = None,
               panel: Panel | None = None, info: RunInfo | None = None,
               register: bool = True) -> SharesResult:
    """Whole shares from ``capital`` dollars. ``close``: prices as traded; ``dividends``: cash per
    share on the ex-date; ``splits``: new shares per old share; ``rf``: daily T-bill return.

    Real data needs ``panel`` (its dates, evaluation window and registry rules) and ``info``; a run
    on it writes a registry row. Timing, missing prices and delistings as in ``run_weights``.

    ``comparison`` (against the fractional run on the same data as total returns, reported days):
    ``tracking_difference`` and ``tracking_error`` (annualised mean and std of the daily net
    difference), ``correlation``, ``mean_abs_weight_error`` (per fill: sum over instruments of
    |weight got - target|, averaged over fills), ``targets_rounded_to_zero`` of
    ``nonzero_targets``, ``cash_drag`` (mean exposure of the fractional run minus this one).
    """
    check_options(cash, lag, missing)
    _check_close(close)
    register, dataset, ppy, start, end = _context(close, panel, info, register)
    costs = costs if panel is None else costs_for(panel, costs)
    if not capital > 0:
        raise ValueError("capital must be positive")
    rates = rf.reindex(close.index).to_numpy(dtype=float)
    if np.isnan(rates).any():
        raise ValueError("rf must have a value on every price date")
    names, window = list(close.columns), close.index[start : end + 1]
    prices = close.to_numpy(dtype=float)
    dividend = _actions(dividends, close, "dividends", 0.0)
    ratio = _actions(splits, close, "splits", 1.0)
    delist_day, delist_ret = delisting_table(prices, names, delisting)
    rows, values = read_targets(weights, close.index, names)
    target, ordered, unfilled = schedule(rows, values, lag, end, close.index)
    bps = costs.array("bps", names, (target != 0).any(axis=0))
    borrow = costs.array("borrow_bps", names, (target < 0).any(axis=0))
    data = _Data(close.index[: end + 1], names, prices[: end + 1], dividend[: end + 1],
                 ratio[: end + 1], rates[: end + 1], delist_day, delist_ret)
    try:
        cols, held, contrib, nav, shares, fills, logs = _account(
            data, target, ordered, bps, borrow / 1e4 / ppy, costs.financing_spread / ppy,
            cash == "tbill", missing, lag, start, capital)
        total = pd.DataFrame(total_return_prices(prices, dividend, ratio), index=close.index,
                             columns=names)
        _, _, frac_cols, _, _, _ = simulate_cells(
            total, rates, [weights], costs, cash=cash, lag=lag, missing=missing,
            delisting=delisting, start=start, end=end, ppy=ppy)
    except Ruin as ruin:
        if register:
            register_run(info, dataset, window, None, ppy, f"whole shares; ruin: {ruin}")
        raise
    daily = pd.DataFrame(finish_columns(cols), index=window)
    fractional = pd.DataFrame(finish_columns({k: v[:, 0] for k, v in frac_cols.items()}),
                              index=window)
    comparison = _compare(daily, fractional, fills, ppy)
    settings = {"lag": int(lag), "cash": cash, "missing": missing, "ppy": int(ppy),
                "capital": float(capital), "delisting": plain(delisting or {}),
                **cost_settings(costs), "kind": "synthetic" if panel is None else panel.kind,
                "eval_start": day_text(window[0]), "eval_end": day_text(window[-1])}
    result = SharesResult(
        daily=daily, held=pd.DataFrame(held, index=window, columns=names),
        contributions=pd.Series(contrib, index=names),
        diagnostics=diagnostics_of(settings, **logs, unfilled=unfilled),
        info=info, dataset=dataset, ppy=ppy, nav=pd.Series(nav, index=window, name="nav"),
        shares=pd.DataFrame(shares, index=window, columns=names), fractional=fractional,
        comparison=comparison)
    if register:
        register_run(info, dataset, window, daily["excess"].to_numpy(), ppy,
                     f"whole shares, capital {capital:g}")
    return result
