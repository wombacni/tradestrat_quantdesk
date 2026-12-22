"""Futures account: contracts, explicit rolls, collateral (DESIGN.md, ``futures.py``).

P&L is always contracts x multiplier x price change of the same contract, never a percentage of
a price, so prices may be zero or negative.

One day, in this order
    collateral   the whole account earns rf of day t (``cash="tbill"``) or nothing ("zero").
    P&L          contracts held since the close of t-1, from their price at t-1 to their price at t.
    trade        at the close of t. ``held[t]`` is the contract to own after this close; if it
                 differs from the one owned, the old one is closed and the new one opened at the
                 same close, both sides charged. On a fill day (decision of t - lag)
                 contracts = target x NAV before today's costs / (price x multiplier), rounded
                 toward zero if ``whole``; on every other day the number of contracts stays.
The account holds ``capital`` at the close before the first reported day (positions rescaled to
that size there, without cost).

Cost per contract and side: ticks_per_side x tick_size x multiplier + fee.
``net = (1 + pre)(1 - cost) - 1``, ``net_2x = (1 + pre)(1 - 2 cost) - 1`` (same trades).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .engine import (
    MissingPrice,
    Result,
    Ruin,
    RunInfo,
    check_costs_survivable,
    check_options,
    check_run,
    day_text,
    diagnostics_of,
    eval_window,
    finish_columns,
    plain,
    read_targets,
    register_run,
    schedule,
)
from .panel import SYNTHETIC_DATASET, SYNTHETIC_PREFIX, Panel
from .shares import toward_zero


@dataclass(frozen=True)
class Spec:
    """Contract terms of one market; ``fee`` is per contract and side, in account currency."""

    multiplier: float
    tick_size: float
    ticks_per_side: float
    fee: float

    def __post_init__(self):
        values = (self.multiplier, self.tick_size, self.ticks_per_side, self.fee)
        if not (all(np.isfinite(v) and v >= 0 for v in values) and self.multiplier > 0):
            raise ValueError("Spec needs multiplier > 0 and the other terms >= 0")

    @property
    def side_cost(self) -> float:
        return self.ticks_per_side * self.tick_size * self.multiplier + self.fee


@dataclass
class FuturesResult(Result):
    """A :class:`Result` (``held``: signed notional over NAV at the start of the day) plus, after
    each close, ``nav`` (account currency), ``positions`` (contracts) and ``contract`` (which)."""

    nav: pd.Series
    positions: pd.DataFrame
    contract: pd.DataFrame


def contracts_from_multiple(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """``(contracts, held)`` of one market from a ``price / carry / forward`` frame.

    ``contracts``: date x contract prices (where columns name the same contract, ``price`` wins).
    ``held[t]`` is the ``price_contract`` of the NEXT row: the roll is made at the last close
    before the source starts to hold the new contract, which gives the same returns as
    ``roll_safe_returns``. This assumes the roll calendar was fixed in advance.
    """
    columns = ["price", "carry", "forward"]
    absent = [c for n in columns for c in (n, f"{n}_contract") if c not in df.columns]
    if absent:
        raise ValueError(f"missing columns {absent}")
    if not (df.index.is_unique and df.index.is_monotonic_increasing):
        raise ValueError("dates must be sorted and unique")
    if df["price_contract"].isna().any():
        raise ValueError("price_contract has gaps")
    parts = []
    for name in ("carry", "forward", "price"):  # the last one wins
        part = df[[name, f"{name}_contract"]].dropna()
        part.columns = ["value", "contract"]
        parts.append(part.assign(date=part.index))
    long = pd.concat(parts).drop_duplicates(["date", "contract"], keep="last")
    contracts = long.pivot(index="date", columns="contract", values="value").reindex(df.index)
    contracts.columns.name, contracts.index.name = None, df.index.name
    held = df["price_contract"].shift(-1)
    held.iloc[-1] = df["price_contract"].iloc[-1]
    return contracts, held.rename("held")


@dataclass
class _Curve:
    """One market on the account's calendar."""

    name: str
    labels: list
    price: np.ndarray    # day x contract
    held: np.ndarray     # contract column to own after each close; -1: none
    spec: Spec

    def at(self, i: int, contract: int) -> float:
        return self.price[i, contract] if contract >= 0 else np.nan


def _curve(name: str, contracts: pd.DataFrame, held: pd.Series, spec,
           calendar: pd.DatetimeIndex) -> _Curve:
    for frame, what in ((contracts, "contracts"), (held, "held")):
        if not (frame.index.is_unique and frame.index.isin(calendar).all()):
            raise ValueError(f"{what}[{name!r}]: dates must be unique days of the calendar")
    if not contracts.columns.is_unique:
        raise ValueError(f"contracts[{name!r}]: duplicate contracts")
    price = contracts.reindex(calendar).to_numpy(dtype=float)
    if np.isinf(price).any():
        raise ValueError(f"contracts[{name!r}]: infinite price")
    wanted = held.reindex(calendar)
    index = contracts.columns.get_indexer(wanted)
    unknown = wanted[(index < 0) & wanted.notna().to_numpy()]
    if len(unknown):
        raise ValueError(f"held[{name!r}]: contract without prices {unknown.iloc[0]!r}")
    terms = spec if isinstance(spec, Spec) else Spec(**spec)
    return _Curve(name, list(contracts.columns), price, index, terms)


@dataclass
class _State:
    n: float = 0.0          # contracts, signed
    contract: int = -1
    mark: float = np.nan    # last price of the contract owned


class _Account:
    """Positions of all markets and what happened to them."""

    def __init__(self, curves: list[_Curve], calendar, missing: str, whole: bool, lag: int):
        self.curves, self.calendar, self.missing = curves, calendar, missing
        self.whole, self.lag = whole, lag
        self.states = [_State() for _ in curves]
        self.logs = {k: [] for k in ("rolls", "postponed_rolls", "skipped_orders",
                                     "missing_prices", "rounded_to_zero")}

    def _absent(self, m: int, i: int, what: str, log: str, **more) -> None:
        """A needed price is not there: raise, or note it."""
        name, day = self.curves[m].name, day_text(self.calendar[i])
        if self.missing == "error":
            raise MissingPrice(f"{name}: no price on {day} ({what})")
        self.logs[log].append({"date": day, "instrument": name, "reason": what, **more})

    def settle(self, m: int, i: int) -> float:
        """P&L of day i on what is held since the last close; updates the mark."""
        curve, s = self.curves[m], self.states[m]
        price = curve.at(i, s.contract)
        if np.isnan(price):
            if s.n:
                self._absent(m, i, "contract held", "missing_prices")
            return 0.0
        pnl = s.n * curve.spec.multiplier * (price - s.mark) if s.n else 0.0
        s.mark = price
        return pnl

    def _size(self, m: int, i: int, contract: int, target: float, nav: float) -> float | None:
        """Contracts for ``target`` at today's close; None if there is no price to trade at."""
        curve, s = self.curves[m], self.states[m]
        if target == 0:  # closing needs a price of the contract owned only
            return None if s.n and np.isnan(curve.at(i, s.contract)) else 0.0
        price = curve.at(i, contract)
        if np.isnan(price):
            return None
        if price <= 0:
            raise ValueError(f"{curve.name}: price {price} on {day_text(self.calendar[i])}; a "
                             "notional target cannot be turned into contracts")
        exact = target * nav / (price * curve.spec.multiplier)
        if not self.whole:
            return exact
        out = float(toward_zero(exact))
        if out == 0:
            self.logs["rounded_to_zero"].append({
                "date": day_text(self.calendar[i]), "instrument": curve.name, "target": target})
        return out

    def trade(self, m: int, i: int, target: float | None, nav: float) -> tuple[float, float]:
        """The trades of day i at the close (``target`` None: no order). Returns (cost, traded
        notional), both in account currency."""
        curve, s = self.curves[m], self.states[m]
        new = int(curve.held[i]) if curve.held[i] >= 0 else s.contract
        if not s.n and target is None:
            s.contract, s.mark = new, curve.at(i, new)
            return 0.0, 0.0
        wanted = None
        if target is not None:
            wanted = self._size(m, i, new, target, nav)
            if wanted is None:
                self._absent(m, i, f"order decided {day_text(self.calendar[i - self.lag])} "
                             "refused", "skipped_orders", target=target)
        if wanted is None:
            wanted = s.n
        if new != s.contract and wanted and np.isnan(curve.at(i, new)):
            self._absent(m, i, "contract to roll into", "postponed_rolls")
            new = s.contract
        price, mult = curve.at(i, new), curve.spec.multiplier
        if s.n and new != s.contract:  # a roll: both sides
            traded = abs(s.n) + abs(wanted)
            notional = abs(s.n * s.mark) * mult + (abs(wanted * price) * mult if wanted else 0.0)
            self.logs["rolls"].append({
                "date": day_text(self.calendar[i]), "instrument": curve.name,
                "from": curve.labels[s.contract], "to": curve.labels[new], "closed": s.n,
                "opened": wanted, "stale_close": bool(np.isnan(curve.at(i, s.contract)))})
        else:
            traded = abs(wanted - s.n)
            notional = traded * abs(price) * mult if traded else 0.0
        s.n, s.contract = wanted, new
        if not np.isnan(price):
            s.mark = price
        return traded * curve.spec.side_cost, notional


def _walk(account: _Account, target: np.ndarray, ordered: np.ndarray, rf: np.ndarray,
          tbill: bool, start: int, capital: float):
    """The day loop. Returns (columns, held, contributions, nav, positions, contract, errors)."""
    curves, states = account.curves, account.states
    n_days, n = len(target), len(curves)
    cols = {c: np.zeros(n_days) for c in ("pre", "gross", "rf", "exposure", "long", "short",
                                          "turnover", "cost", "borrow", "financing",
                                          "cash_income", "n_pos")}
    held, contrib = np.zeros((n_days, n)), np.zeros(n)
    nav_path, positions = np.zeros(n_days), np.zeros((n_days, n))
    contract = np.full((n_days, n), None, dtype=object)
    errors: list[float] = []
    nav = float(capital)
    for i in range(n_days):
        day = account.calendar[i]
        if i == start and start > 0:  # the reported account starts with `capital`
            for s in states:
                exact = s.n * capital / nav
                s.n = float(toward_zero(exact)) if account.whole else exact
            nav = float(capital)
        value = np.array([s.n * c.spec.multiplier * s.mark if s.n else 0.0
                          for s, c in zip(states, curves, strict=True)])
        long = sum(abs(v) for v, s in zip(value, states, strict=True) if s.n > 0)
        short = sum(abs(v) for v, s in zip(value, states, strict=True) if s.n < 0)
        n_pos = sum(s.n != 0 for s in states)
        income = nav * rf[i] if tbill else 0.0
        pnl = np.array([account.settle(m, i) for m in range(n)])
        nav_pre = nav + pnl.sum() + income
        if not nav_pre > 0:
            raise Ruin(day, "market moves")
        cost, notional = np.zeros(n), np.zeros(n)
        for m in range(n):
            goal = float(target[i, m]) if ordered[i] else None
            cost[m], notional[m] = account.trade(m, i, goal, nav_pre)
        check_costs_survivable(day, cost.sum() / nav_pre)
        nav_after = nav_pre - cost.sum()
        if ordered[i] and i >= start:
            got = [s.n * c.spec.multiplier * s.mark / nav_after if s.n else 0.0
                   for s, c in zip(states, curves, strict=True)]
            errors.append(float(np.abs(np.array(got) - target[i]).sum()))
        for key, amount in (("pre", nav_pre - nav), ("gross", pnl.sum() + income),
                            ("long", long), ("short", short), ("exposure", long + short),
                            ("cash_income", income)):
            cols[key][i] = amount / nav
        cols["cost"][i], cols["turnover"][i] = cost.sum() / nav_pre, notional.sum() / nav_pre
        cols["rf"][i], cols["n_pos"][i] = rf[i], n_pos
        held[i] = value / nav
        if i >= start:
            contrib += (pnl - cost) / nav
        nav = nav_after
        nav_path[i] = nav
        positions[i] = [s.n for s in states]
        contract[i] = [c.labels[s.contract] if s.contract >= 0 else None
                       for s, c in zip(states, curves, strict=True)]
    return ({k: v[start:] for k, v in cols.items()}, held[start:], contrib, nav_path[start:],
            positions[start:], contract[start:], errors)


def _context(contracts: Mapping, panel: Panel | None, info: RunInfo | None, register: bool):
    """(write a registry row, dataset, ppy, calendar, first reported day, last day)."""
    if panel is None:
        if not all(str(m).startswith(SYNTHETIC_PREFIX) for m in contracts):
            raise ValueError("real data needs the panel it was cut with: pass panel=")
        calendar = contracts[next(iter(contracts))].index
        for frame in contracts.values():
            calendar = calendar.union(frame.index)
        return False, SYNTHETIC_DATASET, 252, calendar, 0, len(calendar) - 1
    register = check_run(panel, info, register)
    calendar = panel.prices.index
    if not set(contracts) <= set(panel.prices.columns):
        raise ValueError("every market must be an instrument of the panel")
    start, end = eval_window(calendar, panel.eval_start, panel.eval_end)
    return register, panel.dataset, panel.ppy, calendar, start, end


def run_futures(contracts: Mapping[str, pd.DataFrame], held: Mapping[str, pd.Series],
                targets: pd.DataFrame, specs: Mapping, *, rf: pd.Series, cash: str,
                capital: float, whole: bool, info: RunInfo | None, lag: int = 1,
                missing: str = "error", panel: Panel | None = None,
                register: bool = True) -> FuturesResult:
    """Trade ``targets`` (decision date x market, signed notional as a fraction of NAV).

    ``contracts[market]``: prices, date x contract. ``held[market]``: the contract to own after
    the close of each date. ``specs[market]``: a :class:`Spec` or its fields as a dict.
    ``missing="error"`` raises when a needed price of a contract is absent; ``"hold"`` carries the
    position, refuses the order, postpones the roll (and closes a contract that has no price that
    day at its last one), all listed. Real data needs ``panel`` and ``info``; such a run writes a
    registry row before the result is returned.
    """
    check_options(cash, lag, missing)
    register, dataset, ppy, calendar, start, end = _context(contracts, panel, info, register)
    if set(contracts) != set(held) or not set(contracts) <= set(specs):
        raise ValueError("contracts, held and specs must cover the same markets")
    if not capital > 0:
        raise ValueError("capital must be positive")
    names = list(contracts)
    curves = [_curve(m, contracts[m], held[m], specs[m], calendar) for m in names]
    rates = rf.reindex(calendar).to_numpy(dtype=float)[: end + 1]
    if np.isnan(rates).any():
        raise ValueError("rf must have a value on every day of the calendar")
    rows, values = read_targets(targets, calendar, names, "targets")
    target, ordered, unfilled = schedule(rows, values, lag, end, calendar)
    account = _Account(curves, calendar, missing, whole, lag)
    window = calendar[start : end + 1]
    try:
        cols, weights, contrib, nav, positions, contract, errors = _walk(
            account, target, ordered, rates, cash == "tbill", start, capital)
    except Ruin as ruin:
        if register:
            register_run(info, dataset, window, None, ppy, f"ruin: {ruin}")
        raise
    daily = pd.DataFrame(finish_columns(cols), index=window)
    settings = {"lag": int(lag), "cash": cash, "missing": missing, "ppy": int(ppy),
                "capital": float(capital), "whole": bool(whole),
                "specs": {c.name: plain(vars(c.spec)) for c in curves},
                "kind": "synthetic" if panel is None else panel.kind,
                "eval_start": day_text(window[0]), "eval_end": day_text(window[-1])}
    diagnostics = diagnostics_of(settings, **account.logs, unfilled=unfilled)
    diagnostics["mean_abs_weight_error"] = float(np.mean(errors)) if errors else None
    result = FuturesResult(
        daily=daily, held=pd.DataFrame(weights, index=window, columns=names),
        contributions=pd.Series(contrib, index=names), diagnostics=diagnostics, info=info,
        dataset=dataset, ppy=ppy, nav=pd.Series(nav, index=window, name="nav"),
        positions=pd.DataFrame(positions, index=window, columns=names),
        contract=pd.DataFrame(contract, index=window, columns=names))
    if register:
        register_run(info, dataset, window, daily["excess"].to_numpy(), ppy,
                     f"futures, capital {capital:g}, {'whole' if whole else 'fractional'}")
    return result
