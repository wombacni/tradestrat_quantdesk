"""Weights-based backtest engine of the test bench (docs/research/next-level/bench/DESIGN.md).

Timing, in trading days of the panel's calendar
    The weights row dated t may use data through the close of t. It is filled at the close of
    t + lag and earns from t + lag + 1. lag=1 is the implementable headline, lag=0 an upper bound.
    A day without a row (or with an all-NaN row) has no trade: the weights drift.

Path of one day t (w = weights held since the close of t-1, r = returns from t-1 to t)
    long        = sum of positive w,   short = sum of |negative w|
    cash_income = max(0, 1 - long) * rf                   (cash="tbill"; 0 with cash="zero")
    financing   = max(0, long - 1) * (rf + spread / ppy)
    borrow      = sum over shorts of |w_i| * borrow_bps_i / 1e4 / ppy
    gross       = sum(w r) + cash_income
    pre         = gross - financing - borrow
    w'          = w (1 + r) / (1 + pre)                   drifted weights
    on a fill   turnover = sum |target_i - w'_i|,   cost = sum |target_i - w'_i| bps_i / 1e4
    net         = (1 + pre)(1 - cost) - 1
    net_2x      = (1 + pre)(1 - 2 cost) - 1               same trades, double trading cost
    excess      = net - rf

After a fill the filled weights equal the targets (fractions of the NAV after costs). A position
whose order could not be filled is not traded, so its weight is w' / (1 - cost).

Identities, per day and summed over the reported days (exact up to rounding, tested)
    net_t              = sum_i w_i r_i + cash_income - financing - borrow - cost (1 + pre)
    contributions_i    = sum_t [ w_i r_i - borrow_i - cost_i (1 + pre) ]
    sum_t net_t        = sum_i contributions_i + sum_t cash_income_t - sum_t financing_t
"""

from __future__ import annotations

import itertools
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .panel import Panel
from .registry import record_run

COLUMNS = ("net", "net_2x", "gross", "excess", "excess_2x", "rf", "exposure", "long", "short",
           "turnover", "cost", "borrow", "financing", "cash_income", "n_pos", "pre")
#: registry purposes each kind of real panel accepts
#: financing above 1x costs at least the T-bill rate plus this (protocol amendment A1)
FINANCING_FLOOR = 0.025
#: an excess return smaller than this is rounding noise of an account that sat in T-bills
FLAT = 1e-13
#: a series that ends within this many days of the end of the data is a gap, not a delisting,
#: unless ``delisting`` names the instrument
END_GAP_DAYS = 5
PURPOSES = {"dev": ("dev", "robustness"), "side": ("robustness",),
            "locked": ("locked",), "replication": ("replication",)}


class MissingPrice(ValueError):
    """A price is needed (position held, or order to fill) and there is none."""


class Ruin(RuntimeError):
    """The account value would be zero or negative; no result is returned."""

    def __init__(self, day: pd.Timestamp, what: str, cell: int = 0):
        super().__init__(f"account value at or below zero on {day.date()} ({what})")
        self.day, self.cell = day, cell


@dataclass(frozen=True)
class Costs:
    """``bps``: per side, basis points of traded value. ``borrow_bps``: a year, on the value of
    short positions. ``financing_spread``: a year, decimal, over T-bill on long exposure above 1.
    A mapping must cover every instrument that is traded (``borrow_bps``: every one shorted); the
    key ``"*"`` stands for all that are not named. On real data the financing spread is at least
    ``FINANCING_FLOOR`` (protocol amendment A1), whatever is given here."""

    bps: float | Mapping[str, float]
    borrow_bps: float | Mapping[str, float] = 50.0
    financing_spread: float = FINANCING_FLOOR

    def __post_init__(self):
        if not (np.isfinite(self.financing_spread) and self.financing_spread >= 0):
            raise ValueError("financing_spread must be a number >= 0")

    def array(self, what: str, names: list[str], needed: np.ndarray) -> np.ndarray:
        """``bps`` or ``borrow_bps`` as an array over ``names``; 0 if not needed and not given."""
        value = getattr(self, what)
        if isinstance(value, Mapping):
            rest = value.get("*")
            absent = [n for n, need in zip(names, needed, strict=True)
                      if need and n not in value and rest is None]
            if absent:
                raise ValueError(f"Costs.{what} has no entry for {absent}")
            out = np.array([float(value.get(n, rest or 0.0)) for n in names])
        else:
            out = np.full(len(names), float(value))
        if not (np.isfinite(out).all() and (out >= 0).all()):
            raise ValueError(f"Costs.{what} must be numbers >= 0")
        return out


@dataclass(frozen=True)
class RunInfo:
    """What the registry records about a run (protocol section 5)."""

    team: str
    candidate: str
    hypothesis_id: str
    purpose: str
    params: dict
    note: str = ""


@dataclass
class Result:
    """Daily path of one run, from the first evaluation day.

    ``daily``: columns :data:`COLUMNS`. ``exposure``, ``long``, ``short`` (a positive number),
    ``n_pos`` and ``held`` describe the positions at the start of the day. ``pre`` is the day's
    return before trading costs. ``contributions``: per instrument, see the module identities.
    """

    daily: pd.DataFrame
    held: pd.DataFrame
    contributions: pd.Series
    diagnostics: dict
    info: RunInfo | None
    dataset: str
    ppy: int

    def at_cost(self, mult: float) -> pd.Series:
        """Daily net returns with trading costs times ``mult`` (0 = none, 1 = ``net``), same
        trades: (1 + pre)(1 - mult cost) - 1, computed as linear in ``net`` and ``pre`` so that
        it also holds for an average over sub-accounts."""
        if not mult >= 0:
            raise ValueError("mult must be >= 0")
        net, pre = self.daily["net"], self.daily["pre"]
        out = net + (1.0 - mult) * (pre - net)
        if (out <= -1).any():
            raise Ruin(out.index[out <= -1][0], f"{mult} times the trading costs")
        return out.rename(f"net_{mult:g}x")

    def to_frame(self) -> pd.DataFrame:
        """The columns of ``returns.csv`` (docs/RESULTS.md) that come from the engine."""
        names = {"ret": "net", "exposure": "exposure", "ret_2x": "net_2x", "ret_gross": "gross",
                 "n_pos": "n_pos"}
        out = pd.DataFrame({new: self.daily[old] for new, old in names.items()})
        out.index.name = "date"
        return out


@dataclass
class GridResult:
    """All cells of a grid. ``net``, ``excess``, ``excess_2x``: date x cell (:func:`combo_key`).
    ``average``: N equal sub-accounts, one per cell (daily columns are the means over cells)."""

    cells: list[dict]
    results: list[Result]
    net: pd.DataFrame
    excess: pd.DataFrame
    excess_2x: pd.DataFrame
    average: Result


# ------------------------------------------------------------------ shared by all four engines
def day_text(day: pd.Timestamp) -> str:
    return day.strftime("%Y-%m-%d")


def check_cell(panel: Panel, info: RunInfo) -> None:
    """On locked and replication data only the frozen grid may run: one of its cells, or the
    whole grid (``params["grid"]``, for a run on the average of the cells' weights)."""
    if not panel.grid or info.params.get("grid") == dict(panel.grid):
        return
    for name, values in panel.grid.items():
        if name not in info.params or info.params[name] not in values:
            raise ValueError(f"{panel.kind} data: params must be a cell of the frozen grid "
                             f"{dict(panel.grid)} (or hold it under 'grid'), got {info.params}")


def check_run(panel: Panel, info: RunInfo | None, register: bool,
              infos: list | None = None) -> bool:
    """Refuse what must not run; True if the run has to be written to the registry. ``infos``:
    one per cell where a grid is run."""
    panel.assert_unchanged()
    if panel.kind == "probe":
        raise ValueError("probe panel (scrambled prices): it must never yield performance, "
                         "compare the signal's weights instead")
    if panel.kind == "synthetic":
        return False
    if not register:
        raise ValueError(f"register=False is allowed only for synthetic panels, not {panel.kind!r}")
    if info is None:
        raise ValueError(f"a {panel.kind!r} panel needs info (RunInfo): no register row, no result")
    if info.purpose not in PURPOSES[panel.kind]:
        raise ValueError(f"a {panel.kind!r} panel takes purpose {PURPOSES[panel.kind]}, "
                         f"not {info.purpose!r}")
    if info.candidate != panel.candidate:
        raise ValueError(f"info.candidate {info.candidate!r} differs from the panel's candidate "
                         f"{panel.candidate!r}")
    for one in [info] if infos is None else infos:
        check_cell(panel, one)
    return True


def costs_for(panel: Panel, costs: Costs) -> Costs:
    """``costs`` with the financing floor of protocol amendment A1 on real data."""
    if panel.kind == "synthetic" or costs.financing_spread >= FINANCING_FLOOR:
        return costs
    return replace(costs, financing_spread=FINANCING_FLOOR)


def check_execution(panel: Panel, execution: str | None, lag: int) -> None:
    """The one form of lag 0 that is more than an upper bound needs the pre-registration."""
    if execution is None:
        return
    if execution != "intraday_1540" or lag != 0:
        raise ValueError('execution is "intraday_1540" with lag=0, or None')
    if panel.kind != "synthetic" and panel.execution != execution:
        raise ValueError(f"{panel.candidate}: the pre-registration does not allow {execution}")


def excess_sharpe(excess: np.ndarray, ppy: int) -> float | None:
    """Annualised Sharpe of daily excess returns; None if it is not defined."""
    x = np.asarray(excess, dtype=float)
    if len(x) < 2 or np.ptp(x) == 0:
        return None
    return float(x.mean() / x.std(ddof=1) * np.sqrt(ppy))


def register_run(info: RunInfo, dataset: str, days: pd.DatetimeIndex, excess: np.ndarray | None,
                 ppy: int, note: str = "") -> None:
    """One registry row; ``excess=None`` for a run that gave no performance number."""
    period = f"{day_text(days[0])}:{day_text(days[-1])}"
    sharpe = None if excess is None else excess_sharpe(excess, ppy)
    record_run(info, dataset, period, sharpe, note)


def check_options(cash: str, lag: int, missing: str) -> None:
    if cash not in ("tbill", "zero"):
        raise ValueError(f'cash must be "tbill" or "zero", got {cash!r}')
    if isinstance(lag, bool) or not isinstance(lag, (int, np.integer)) or lag < 0:
        raise ValueError(f"lag must be an integer >= 0, got {lag!r}")
    if missing not in ("error", "hold"):
        raise ValueError(f'missing must be "error" or "hold", got {missing!r}')


def eval_window(dates: pd.DatetimeIndex, eval_start, eval_end) -> tuple[int, int]:
    """Positions of the first and the last reported day."""
    start = int(dates.searchsorted(eval_start, side="left"))
    end = int(dates.searchsorted(eval_end, side="right")) - 1
    if start > end:
        raise ValueError("no trading day between eval_start and eval_end")
    return start, end


def read_targets(frame: pd.DataFrame, dates: pd.DatetimeIndex, names: list[str],
                 what: str = "weights") -> tuple[np.ndarray, np.ndarray]:
    """Check a decision-date x instrument frame. Returns (date positions, rows x all ``names``)
    of the rows that are orders (all-NaN rows are not). Instruments without a column are 0."""
    if not isinstance(frame, pd.DataFrame):
        raise TypeError(f"{what} must be a DataFrame")
    if len(frame) == 0:
        return np.zeros(0, dtype=int), np.zeros((0, len(names)))
    index = frame.index
    if not isinstance(index, pd.DatetimeIndex):
        raise ValueError(f"{what} needs a DatetimeIndex")
    if not (index.is_unique and index.is_monotonic_increasing):
        raise ValueError(f"{what} dates must be sorted and unique")
    rows = dates.get_indexer(index)
    if (rows < 0).any():
        raise ValueError(f"{what}: dates not in the calendar, e.g. {index[rows < 0][0]}")
    if not frame.columns.is_unique:
        raise ValueError(f"{what}: duplicate columns")
    unknown = [c for c in frame.columns if c not in names]
    if unknown:
        raise ValueError(f"{what}: unknown instruments {unknown}")
    values = frame.to_numpy(dtype=float)
    if np.isinf(values).any():
        raise ValueError(f"{what}: infinite values")
    nan = np.isnan(values)
    partial = nan.any(axis=1) & ~nan.all(axis=1)
    if partial.any():
        raise ValueError(f"{what}: row {day_text(index[partial][0])} has NaN and numbers; "
                         'write 0 for "none", or NaN in the whole row for "no trade"')
    keep = ~nan.all(axis=1)
    full = np.zeros((int(keep.sum()), len(names)))
    full[:, [names.index(c) for c in frame.columns]] = values[keep]
    return rows[keep], full


def schedule(rows: np.ndarray, values: np.ndarray, lag: int, end: int,
             dates: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    """Targets by fill day 0..end: (target[day, instrument], ordered[day], unfilled decisions)."""
    fill = rows + lag
    inside = fill <= end
    target = np.zeros((end + 1, values.shape[1]))
    ordered = np.zeros(end + 1, dtype=bool)
    target[fill[inside]] = values[inside]
    ordered[fill[inside]] = True
    unfilled = [{"decision_date": day_text(dates[r]), "reason": "fill after the last day"}
                for r in rows[~inside]]
    return target, ordered, unfilled


def delisting_table(prices: np.ndarray, names: list[str],
                    delisting: Mapping[str, float] | None) -> tuple[np.ndarray, np.ndarray]:
    """Per instrument the day its delisting return applies (the day after its last price, if
    that lies before the end of the data; else -1) and that return (NaN: no entry). A series
    that stops within the last END_GAP_DAYS days counts as delisted only if it has an entry of
    its own: otherwise the price is missing, and ``missing`` decides."""
    table = dict(delisting or {})
    unknown = [k for k in table if k != "*" and k not in names]
    if unknown:
        raise ValueError(f"delisting: unknown instruments {unknown}")
    if not all(np.isfinite(v) and v >= -1 for v in table.values()):
        raise ValueError("delisting returns must be numbers >= -1")
    has = ~np.isnan(prices)
    n_days = len(prices)
    last = np.where(has.any(axis=0), n_days - 1 - np.argmax(has[::-1], axis=0), -1)
    named = np.array([n in table for n in names])
    ended = (last >= 0) & (last < n_days - 1) & (named | (last < n_days - 1 - END_GAP_DAYS))
    day = np.where(ended, last + 1, -1)
    ret = np.array([table.get(n, table.get("*", np.nan)) for n in names], dtype=float)
    return day, ret


def finish_columns(c: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Add the columns that follow from ``pre``, ``cost`` and ``rf``."""
    c["net"] = (1 + c["pre"]) * (1 - c["cost"]) - 1
    c["net_2x"] = (1 + c["pre"]) * (1 - 2 * c["cost"]) - 1
    for excess, net in (("excess", "net"), ("excess_2x", "net_2x")):
        diff = c[net] - c["rf"]
        c[excess] = np.where(np.abs(diff) < FLAT, 0.0, diff)
    return {name: c[name] for name in COLUMNS}


def check_costs_survivable(day: pd.Timestamp, cost: float, cell: int = 0) -> None:
    """Raise if trading costs eat the whole account, at the base cost or at double cost."""
    if not 1 - 2 * cost > 0:
        what = "trading costs" if not 1 - cost > 0 else "trading costs, double-cost path"
        raise Ruin(day, what, cell)


def diagnostics_of(settings: dict, **lists: list) -> dict:
    """Settings that changed the result, every list and its count."""
    out: dict = {"settings": settings}
    for name, items in lists.items():
        out[name] = items
        out[f"n_{name}"] = len(items)
    return out


# -------------------------------------------------------------------------- the weights engine
@dataclass(frozen=True)
class _Market:
    """Arrays of the panel up to the last evaluation day (day x instrument)."""

    dates: pd.DatetimeIndex
    names: list[str]
    rf: np.ndarray
    has: np.ndarray        # there is a price that day
    ret: np.ndarray        # return since the last price; 0 without a price
    delist_day: np.ndarray
    delist_ret: np.ndarray


def _market(prices: pd.DataFrame, rf: np.ndarray, end: int, delisting) -> _Market:
    names = list(prices.columns)
    values = prices.to_numpy(dtype=float)
    delist_day, delist_ret = delisting_table(values, names, delisting)
    filled = prices.ffill().to_numpy(dtype=float)
    ret = np.zeros_like(values)
    ret[1:] = filled[1:] / filled[:-1] - 1
    has = ~np.isnan(values)
    ret[~has | np.isnan(ret)] = 0.0
    return _Market(prices.index[: end + 1], names, rf[: end + 1], has[: end + 1], ret[: end + 1],
                   delist_day, delist_ret)


def _first(mask: np.ndarray) -> tuple[int, int]:
    cell, inst = np.argwhere(mask)[0]
    return int(cell), int(inst)


def _delist(m: _Market, i: int, w: np.ndarray, logs: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    """Day after an instrument's last price: (who is delisted today, returns of the day)."""
    gone = m.delist_day == i
    if not gone.any():
        return gone, m.ret[i]
    held = (w != 0) & gone
    unknown = held & np.isnan(m.delist_ret)
    if unknown.any():
        _, j = _first(unknown)
        raise MissingPrice(f"{m.names[j]} has no price from {day_text(m.dates[i])} while held "
                           "and no delisting return")
    for k, j in np.argwhere(held):
        logs[k]["delistings"].append({"date": day_text(m.dates[i]), "instrument": m.names[j],
                                      "weight": float(w[k, j]),
                                      "return": float(m.delist_ret[j])})
    return gone, np.where(gone, np.nan_to_num(m.delist_ret), m.ret[i])


def _check_held(m: _Market, i: int, w: np.ndarray, gone: np.ndarray, missing: str,
                logs: list[dict]) -> None:
    """A position without a price that is not a delisting: raise, or carry and list it."""
    stuck = (w != 0) & ~m.has[i] & ~gone
    if not stuck.any():
        return
    if missing == "error":
        _, j = _first(stuck)
        raise MissingPrice(f"{m.names[j]} has no price on {day_text(m.dates[i])} while held "
                           "(a delisting in the last days of the data needs its own entry)")
    for k, j in np.argwhere(stuck):
        logs[k]["missing_prices"].append({"date": day_text(m.dates[i]), "instrument": m.names[j],
                                          "weight": float(w[k, j])})


def _blocked(m: _Market, i: int, target: np.ndarray, ordered: np.ndarray, drift: np.ndarray,
             lag: int, missing: str, logs: list[dict]) -> np.ndarray:
    """Orders of today that cannot be filled (no price): raise, or skip and list them."""
    blocked = ordered[:, None] & ~m.has[i]
    if not blocked.any():
        return blocked
    wanted = blocked & (target != 0)
    if missing == "error" and wanted.any():
        _, j = _first(wanted)
        raise MissingPrice(f"{m.names[j]} has no price on {day_text(m.dates[i])}, the fill day of "
                           f"a target (decided {day_text(m.dates[i - lag])})")
    for k, j in np.argwhere(blocked & (target != drift)):
        logs[k]["skipped_orders"].append({
            "date": day_text(m.dates[i]), "decision_date": day_text(m.dates[i - lag]),
            "instrument": m.names[j], "target": float(target[k, j]),
            "weight": float(drift[k, j])})
    return blocked


def _simulate(m: _Market, target: np.ndarray, ordered: np.ndarray, bps: np.ndarray,
              borrow_day: np.ndarray, spread_day: float, tbill: bool, missing: str, lag: int,
              start: int):
    """The day loop for all cells at once. ``target[day, cell, inst]``, ``ordered[day, cell]``.
    Returns (columns[day, cell], held[day, cell, inst], contributions[cell, inst], logs), the
    first two from day ``start``."""
    n_days, (n_cells, n_inst) = len(m.dates), target.shape[1:]
    names = ("pre", "gross", "rf", "exposure", "long", "short", "turnover", "cost", "borrow",
             "financing", "cash_income", "n_pos")
    cols = {name: np.zeros((n_days, n_cells)) for name in names}
    held = np.zeros((n_days - start, n_cells, n_inst))
    contrib = np.zeros((n_cells, n_inst))
    logs = [{"missing_prices": [], "skipped_orders": [], "delistings": []} for _ in range(n_cells)]
    w = np.zeros((n_cells, n_inst))  # weights held at the start of the day
    for i in range(n_days):
        gone, r = _delist(m, i, w, logs)
        _check_held(m, i, w, gone, missing, logs)
        longs, shorts = np.where(w > 0, w, 0.0), np.where(w < 0, -w, 0.0)
        long, short = longs.sum(axis=1), shorts.sum(axis=1)
        cash_income = np.maximum(0.0, 1 - long) * m.rf[i] if tbill else np.zeros(n_cells)
        financing = np.maximum(0.0, long - 1) * (m.rf[i] + spread_day)
        borrow = shorts * borrow_day
        pnl = w * r
        gross = pnl.sum(axis=1) + cash_income
        pre = gross - financing - borrow.sum(axis=1)
        if not (1 + pre > 0).all():
            raise Ruin(m.dates[i], "market moves", int(np.argmin(pre)))
        drift = w * (1 + r) / (1 + pre)[:, None]
        drift[:, gone] = 0.0  # delisting proceeds go to cash, without cost
        turn, new = np.zeros_like(w), drift
        today = ordered[i]
        if today.any():
            blocked = _blocked(m, i, target[i], today, drift, lag, missing, logs)
            fill = today[:, None] & ~blocked
            turn = np.where(fill, np.abs(target[i] - drift), 0.0)
        cost_each = turn * bps / 1e4
        cost = cost_each.sum(axis=1)
        check_costs_survivable(m.dates[i], cost.max(), int(np.argmax(cost)))
        if today.any():
            untraded = np.where(blocked, drift / (1 - cost)[:, None], drift)
            new = np.where(fill, target[i], untraded)
        if i >= start:
            held[i - start] = w
            contrib += pnl - borrow - cost_each * (1 + pre)[:, None]
        for name, value in (("pre", pre), ("gross", gross), ("rf", m.rf[i]), ("long", long),
                            ("short", short), ("exposure", long + short), ("cost", cost),
                            ("turnover", turn.sum(axis=1)), ("borrow", borrow.sum(axis=1)),
                            ("financing", financing), ("cash_income", cash_income),
                            ("n_pos", np.count_nonzero(w, axis=1))):
            cols[name][i] = value
        w = new
    return {name: a[start:] for name, a in cols.items()}, held, contrib, logs


def simulate_cells(prices: pd.DataFrame, rf: np.ndarray, frames: list[pd.DataFrame], costs: Costs,
                   *, cash: str, lag: int, missing: str, delisting, start: int, end: int,
                   ppy: int):
    """The engine without panel and registry: one weights frame per cell on ``prices``.

    Days ``0..end`` of ``prices`` are simulated, ``start..end`` returned. Gives back (days, names,
    columns[day, cell], held[day, cell, inst], contributions[cell, inst], logs per cell).
    """
    market = _market(prices, rf, end, delisting)
    names, n_cells = market.names, len(frames)
    target = np.zeros((end + 1, n_cells, len(names)))
    ordered = np.zeros((end + 1, n_cells), dtype=bool)
    unfilled = []
    for k, frame in enumerate(frames):
        rows, values = read_targets(frame, prices.index, names)
        target[:, k], ordered[:, k], late = schedule(rows, values, lag, end, prices.index)
        unfilled.append(late)
    bps = costs.array("bps", names, (target != 0).any(axis=(0, 1)))
    borrow_bps = costs.array("borrow_bps", names, (target < 0).any(axis=(0, 1)))
    cols, held, contrib, logs = _simulate(
        market, target, ordered, bps, borrow_bps / 1e4 / ppy, costs.financing_spread / ppy,
        cash == "tbill", missing, lag, start)
    for log, late in zip(logs, unfilled, strict=True):
        log["unfilled"] = late
    return market.dates[start:], names, cols, held, contrib, logs


def plain(value) -> float | dict[str, float]:
    """A number or ``{instrument: number}`` as JSON types (settings end up in meta.json)."""
    if isinstance(value, Mapping):
        return {k: float(v) for k, v in value.items()}
    return float(value)


def cost_settings(costs: Costs) -> dict:
    return {"bps": plain(costs.bps), "borrow_bps": plain(costs.borrow_bps),
            "financing_spread": float(costs.financing_spread)}


def _run_cells(panel: Panel, frames: list[pd.DataFrame], costs: Costs, infos: list, *, cash: str,
               lag: int, missing: str, delisting, register: bool,
               execution: str | None = None) -> list[Result]:
    """Simulate all cells together, build the results, write the registry rows."""
    check_options(cash, lag, missing)
    check_execution(panel, execution, lag)
    costs = costs_for(panel, costs)
    start, end = eval_window(panel.prices.index, panel.eval_start, panel.eval_end)
    try:
        days, names, cols, held, contrib, logs = simulate_cells(
            panel.prices, panel.rf.to_numpy(float), frames, costs, cash=cash, lag=lag,
            missing=missing, delisting=delisting, start=start, end=end, ppy=panel.ppy)
    except Ruin as ruin:
        if register:
            window = panel.prices.index[start : end + 1]
            register_run(infos[ruin.cell], panel.dataset, window, None, panel.ppy, f"ruin: {ruin}")
        raise
    settings = {"lag": int(lag), "cash": cash, "missing": missing, "ppy": int(panel.ppy),
                "delisting": plain(delisting or {}), **cost_settings(costs), "kind": panel.kind,
                "execution": execution, "eval_start": day_text(days[0]),
                "eval_end": day_text(days[-1])}
    results = []
    for k, info in enumerate(infos):
        daily = pd.DataFrame(finish_columns({n: a[:, k] for n, a in cols.items()}), index=days)
        results.append(Result(
            daily=daily, held=pd.DataFrame(held[:, k], index=days, columns=names),
            contributions=pd.Series(contrib[k], index=names),
            diagnostics=diagnostics_of(settings, **logs[k]),
            info=info, dataset=panel.dataset, ppy=panel.ppy))
    if register:
        for result in results:
            register_run(result.info, panel.dataset, days, result.daily["excess"].to_numpy(),
                         panel.ppy)
    return results


def run_weights(panel: Panel, weights: pd.DataFrame, costs: Costs, *, cash: str,
                info: RunInfo | None, lag: int = 1, missing: str = "error",
                delisting: Mapping[str, float] | None = None, register: bool = True,
                execution: str | None = None) -> Result:
    """Simulate ``weights`` (decision date x instrument, fractions of NAV) on ``panel``.

    Warm-up days before ``panel.eval_start`` are simulated but not reported. A real panel writes
    one registry row before the result is returned. See the module text for timing and formulas.
    ``execution="intraday_1540"`` (lag 0): the signal saw prices up to 20 minutes before the close
    only; needs the pre-registration's leave and a passed ``intraday.probe``.
    """
    register = check_run(panel, info, register)
    return _run_cells(panel, [weights], costs, [info], cash=cash, lag=lag, missing=missing,
                      delisting=delisting, register=register, execution=execution)[0]


# ---------------------------------------------------------------------------------------- grid
def combo_key(combo: dict) -> str:
    """Column name of a grid cell (same text as ``quantdesk.validation.combo_key``)."""
    return json.dumps(combo, sort_keys=True)


def _cells(grid: Mapping[str, list]) -> list[dict]:
    values = [[v.item() if hasattr(v, "item") else v for v in grid[k]] for k in grid]
    cells = [dict(zip(grid, combo, strict=True)) for combo in itertools.product(*values)]
    if not cells or len({combo_key(c) for c in cells}) != len(cells):
        raise ValueError("the grid is empty or repeats a value")
    return cells


def _average(results: list[Result], keys: list[str], info: RunInfo | None) -> Result:
    """Mean over cells of every daily column: N equal sub-accounts, re-equalised daily for free."""
    first = results[0]
    daily = sum(r.daily for r in results) / len(results)
    daily["rf"] = first.daily["rf"]
    lists = {name: [{"cell": key, **item} for key, r in zip(keys, results, strict=True)
                    for item in r.diagnostics.get(name, [])]
             for name, value in first.diagnostics.items() if isinstance(value, list)}
    return Result(
        daily=daily, held=sum(r.held for r in results) / len(results),
        contributions=sum(r.contributions for r in results) / len(results),
        diagnostics=diagnostics_of({**first.diagnostics["settings"], "cells": len(results)},
                                   **lists),
        info=info, dataset=first.dataset, ppy=first.ppy)


def run_grid(panel: Panel, signal: Callable[..., pd.DataFrame], grid: Mapping[str, list],
             costs: Costs, *, cash: str, info: RunInfo | None, lag: int = 1,
             missing: str = "error",
             delisting: Mapping[str, float] | None = None,
             execution: str | None = None) -> GridResult:
    """:func:`run_weights` for every cell of ``grid`` (dict of lists), in one day loop.

    ``signal(panel, **params)`` returns the weights of a cell. A real panel writes one registry
    row per cell, with the cell's parameters merged into ``info.params``.
    """
    cells = _cells(grid)
    infos = [None if info is None else replace(info, params={**info.params, **c}) for c in cells]
    register = check_run(panel, info, True, infos)
    frames = [signal(panel, **c) for c in cells]
    panel.assert_unchanged()
    results = _run_cells(panel, frames, costs, infos, cash=cash, lag=lag, missing=missing,
                         delisting=delisting, register=register, execution=execution)
    whole = None if info is None else replace(info, params={**info.params, "grid": dict(grid)})
    return collect(cells, results, whole)


def collect(cells: list[dict], results: list[Result], info: RunInfo | None = None) -> GridResult:
    """The :class:`GridResult` of cells that were run one by one (events, futures, whole shares,
    series), in the order of ``cells``. All must cover the same days, data and timing."""
    if not cells or len(cells) != len(results):
        raise ValueError("one result per cell is needed")

    def origin(r):
        s = r.diagnostics["settings"]
        return r.dataset, r.ppy, s["lag"], s["kind"], s.get("execution")

    first = results[0]
    for r in results[1:]:
        if not r.daily.index.equals(first.daily.index) or origin(r) != origin(first):
            raise ValueError("the cells cover different days, data or timing")
    keys = [combo_key(c) for c in cells]

    def table(column: str) -> pd.DataFrame:
        return pd.DataFrame({k: r.daily[column] for k, r in zip(keys, results, strict=True)})

    return GridResult(cells=cells, results=results, net=table("net"), excess=table("excess"),
                      excess_2x=table("excess_2x"), average=_average(results, keys, info))
