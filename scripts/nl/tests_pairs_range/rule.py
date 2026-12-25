"""The trading rule: from watched pairs to dated trades, to the bench engine, and one own account
per trade that must agree with the engine.

Timing. Form ``lag1`` (headline): the decision for the close of day t uses closes to t-1. Form
``at_1530``: it uses the prices of 15:30 on t, filled at the close of t. A formation at the close
of f is used from the first decision on or after f. States and floors are read on the last full
day before the decision in both forms.

Entry: flat, k <= |z| < k + 2, both legs tradable, the leg to be sold above the short floor, room
under the caps (40 pairs, 2 per stock, 6 per industry; better rank first). z > 0: sell x, buy y.
Family peers only buys the cheap stock and sells the fund. Exit: z back at the mean, 2 deviations
beyond the entry, 42 sessions, or a leg's series has ended. Beta, mean and deviation of an open
trade are those of its formation. After a stop the pair waits until |z| has been under k again.

An ending leg: a leg without a further close pays its delisting return on the next day (a short
leg pays a premium to whoever took the company over). That day shows that the series ended; the
other leg is closed at the following close.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from bench import engine, events

from .data import Panel, level_1530
from .formation import Formation, cost_bps
from .settings import CONFIG

T, COSTS = CONFIG["trade"], CONFIG["costs"]
NO_LIMIT = 1e9                  # the engine must never refuse one leg of a pair
TRADES = {"x": int, "y": int, "side": int, "entry": int, "exit": int, "reason": object,
          "z_entry": float, "gross": float, "group": int, "formed": int, "half_life": float,
          "signal": int}


@dataclass
class _Open:
    f: Formation
    k: int
    side: int
    entry: int
    signal: int
    z: float
    reason: str = ""


def _z(f: Formation, k, a: np.ndarray, b: np.ndarray):
    return (a - f.beta[k] * b - f.mean[k]) / f.sd[k]


def _levels(f: Formation, k, row: int, logs: np.ndarray):
    """(log level of x, log level of what the spread is measured against) at ``row``."""
    b = logs[row, f.y[k]] if f.b is None else f.b[row - f.row0, k]
    return logs[row, f.x[k]], b


def schedule(panel: Panel, formations: list[Formation], entry: float, *, allow=None,
             timing: str = "lag1", universe: np.ndarray | None = None,
             stops: bool = True) -> pd.DataFrame:
    """Every trade as rows of the panel. ``allow(row, groups)``: bool per watched pair, may it be
    opened on the state of that row (None: always). ``universe``: bool day x stock, a further
    condition on both legs at the decision (the minute part). ``stops=False``: no stop on
    divergence (described beside, never the rule). Prices are read up to the row of
    the decision; for a fill only whether a close exists is read."""
    if timing not in ("lag1", "at_1530"):
        raise ValueError(f"unknown timing {timing!r}")
    lag = 1 if timing == "lag1" else 0
    with np.errstate(invalid="ignore", divide="ignore"):
        logs = np.log(panel.close if lag else level_1530(panel))
    if not lag and any(f.b is not None for f in formations):
        raise ValueError("the peers' index has no 15:30 level")
    has, end, days = np.isfinite(panel.close), panel.end_row, len(panel.days)
    stop = entry + T["diverge"]
    rows, live, blocked = [], [], set()
    busy_stock: dict = {}
    busy_group: dict = {}
    at, current = -1, None
    if not formations:
        return pd.DataFrame(columns=list(TRADES)).astype(TRADES)
    shared = formations[0].b is not None

    def count(o: _Open, by: int) -> None:
        legs = (o.f.x[o.k],) if shared else (o.f.x[o.k], o.f.y[o.k])
        for j in legs:
            busy_stock[j] = busy_stock.get(j, 0) + by
        g = o.f.group[o.k]
        if g >= 0:
            busy_group[g] = busy_group.get(g, 0) + by

    def write(o: _Open, t) -> None:
        rows.append((int(o.f.x[o.k]), int(o.f.y[o.k]), o.side, o.entry, t, o.reason or "open",
                     o.z, float(o.f.gross[o.k]), int(o.f.group[o.k]), o.f.row,
                     float(o.f.half_life[o.k]), o.signal))

    for t in range(formations[0].row + 1, days):
        u = t - lag                                          # the last price that is seen
        state = t - 1                                        # the last full day
        # exits
        for o in list(live):
            legs = (o.f.x[o.k], o.f.y[o.k])
            if not o.reason:
                a, b = _levels(o.f, o.k, u, logs)
                z = o.side * _z(o.f, o.k, a, b)
                if any(end[j] <= t - 2 for j in legs):
                    o.reason = "leg ended"
                elif z <= T["exit"]:
                    o.reason = "mean"
                elif stops and z > stop:
                    o.reason = "diverged"
                elif t - o.entry >= T["sessions"]:
                    o.reason = "time"
            gone = [end[j] < t for j in legs]
            if o.reason and all(g or has[t, j] for g, j in zip(gone, legs, strict=True)):
                write(o, t)
                live.remove(o)
                count(o, -1)
                if o.reason in ("diverged", "time"):
                    blocked.add((legs[0], legs[1]))
        # entries
        while at + 1 < len(formations) and formations[at + 1].row <= state:
            at += 1
            current = formations[at]
        f = current
        if f is None or not len(f.x):
            continue
        k = np.arange(len(f.x))
        a, b = _levels(f, k, u, logs)
        with np.errstate(invalid="ignore"):
            z = _z(f, k, a, b)
            calm = np.abs(z) < entry
            want = (np.abs(z) >= entry) & (np.abs(z) < stop)
        for j in np.flatnonzero(calm):
            blocked.discard((f.x[j], f.y[j]))
        if shared:
            want &= z < 0
        seller = np.where(z > 0, f.x, f.y)
        for legs in (f.x, f.y):
            want &= panel.tradable[state, legs] & ~panel.pinned[state, legs] & has[t, legs]
            if universe is not None:
                want &= universe[state, legs]
        want &= panel.short_ok[state, seller]
        if allow is not None and want.any():
            want &= allow(state, f.group)
        held = {(o.f.x[o.k], o.f.y[o.k]) for o in live}
        for j in np.flatnonzero(want):
            if len(live) >= T["open_pairs"]:
                break
            pair, g = (f.x[j], f.y[j]), f.group[j]
            if pair in held or pair in blocked:
                continue
            if any(busy_stock.get(s, 0) >= T["per_stock"] for s in pair[: 1 if shared else 2]):
                continue
            if g >= 0 and busy_group.get(g, 0) >= T["per_industry"]:
                continue
            o = _Open(f, int(j), 1 if z[j] > 0 else -1, t, state, float(z[j]))
            live.append(o)
            count(o, 1)
    for o in live:
        o.reason = ""
        write(o, days)
    out = pd.DataFrame(rows, columns=list(TRADES)).astype(TRADES)   # typed also when empty
    return out.sort_values(["entry", "formed", "x", "y"], kind="stable").reset_index(drop=True)


# ----------------------------------------------------------------------------------- each trade
def leg_costs(panel: Panel, trades: pd.DataFrame, table: str = "headline") -> np.ndarray:
    """Basis points a side per instrument. The engine takes one figure per instrument, so a stock
    that changed its liquidity class pays the average over its entries."""
    total, count = np.zeros(len(panel.names)), np.zeros(len(panel.names))
    for leg in ("x", "y"):
        j, t = trades[leg].to_numpy(), trades["signal"].to_numpy()
        stock = j < panel.n
        bps = np.full(len(j), float(COSTS["fund"]))
        bps[stock] = cost_bps(panel.dv[t[stock], j[stock]], table)
        np.add.at(total, j, bps)
        np.add.at(count, j, 1)
    return np.divide(total, count, out=np.full(len(total), float(COSTS["fund"])),
                     where=count > 0)


def results(panel: Panel, trades: pd.DataFrame, bps: np.ndarray, *, borrow: float | None = None,
            delisting: str | None = None) -> pd.DataFrame:
    """Per trade, per dollar of gross at entry: ``price`` (both legs), ``cost``, ``borrow``,
    ``net``, ``ended`` (a leg stopped trading while held), ``ends_soon`` (within 126 sessions of
    the entry, inside the data). An open trade is marked at the last close, without an exit cost."""
    pay = panel.pay[delisting or CONFIG["delisting"]["headline"]]
    rate = (COSTS["borrow_bps"] if borrow is None else borrow) / 1e4 / 252
    close = pd.DataFrame(panel.close).ffill().to_numpy()
    out = np.zeros((len(trades), 3))
    ended, soon = np.zeros(len(trades), dtype=bool), np.zeros(len(trades), dtype=bool)
    last = len(panel.days) - 1
    for i, r in enumerate(trades.itertuples()):
        for j, sign in ((r.x, -r.side), (r.y, r.side)):
            stop = min(r.exit, panel.end_row[j], last)
            path = close[r.entry: stop + 1, j] / close[r.entry, j]
            worth, gone = path[-1], panel.end_row[j] < min(r.exit, last + 1)
            if gone:
                worth *= 1 + pay[j]
                ended[i] = True
            soon[i] |= panel.end_row[j] <= min(r.entry + 126, last)
            out[i, 0] += 0.5 * sign * (worth - 1)
            sold = not gone and r.exit <= last
            out[i, 1] += 0.5 * bps[j] / 1e4 * (1 + (worth if sold else 0.0))
            if sign < 0:
                nights = len(path) - (0 if gone else 1)
                out[i, 2] += 0.5 * rate * path[:nights].sum()
    got = trades.copy()
    got["price"], got["cost"], got["borrow"] = out.T
    got["net"] = got["price"] - got["cost"] - got["borrow"]
    got["ended"], got["ends_soon"] = ended, soon
    got["sessions"] = np.minimum(got["exit"], last) - got["entry"]
    return got


# --------------------------------------------------------------------------- through the engine
def orders(panel: Panel, trades: pd.DataFrame) -> pd.DataFrame:
    days, n, rows = panel.days, len(panel.days), []
    for i, r in enumerate(trades.itertuples()):
        for leg, (j, sign) in enumerate(((r.x, -r.side), (r.y, r.side))):
            rows.append({
                "id": 2 * i + leg, "symbol": panel.names[j],
                "side": "long" if sign > 0 else "short", "weight": 0.5 * r.gross, "priority": i,
                "signal_date": days[r.signal], "entry_date": days[r.entry], "entry_at": "close",
                "exit_at": "close", "exit_date": days[r.exit] if r.exit < n else None,
                "exit_reason": r.reason})
    return pd.DataFrame(rows, columns=["id", "symbol", "side", "weight", "priority",
                                       "signal_date", "entry_date", "entry_at", "exit_at",
                                       "exit_date", "exit_reason"])


def delisting(panel: Panel, table: str | None = None) -> dict:
    pay = panel.pay[table or CONFIG["delisting"]["headline"]]
    gone = np.flatnonzero(panel.end_row < len(panel.days) - 1)
    return {panel.names[j]: float(pay[j]) for j in gone}


def book(panel: Panel, trades: pd.DataFrame, *, bps: np.ndarray, info=None, register=False,
         table: str | None = None, borrow: float | None = None):
    """The official run of one cell: ``bench.events`` on the trades (lag 1 only)."""
    prices = panel.bench.prices
    costs = engine.Costs(bps=dict(zip(panel.names, bps.tolist(), strict=True)),
                         borrow_bps=COSTS["borrow_bps"] if borrow is None else borrow,
                         financing_spread=COSTS["financing_spread"])
    frames = dict.fromkeys(("open", "high", "low", "close"), prices)
    return events.run_events(panel.bench, orders(panel, trades), costs, cash="tbill", info=info,
                             ohlc=frames, max_gross=NO_LIMIT, missing="hold",
                             delisting=delisting(panel, table), register=register)


def daily_path(panel: Panel, trades: pd.DataFrame, bps: np.ndarray) -> np.ndarray:
    """Net result per day of the trades at fixed size (share of the NAV at entry, not compounded).
    Only for the two entry times, which one function must treat alike: the engine's event book
    takes no order that was decided on the day of its fill."""
    n = len(panel.days)
    out = np.zeros(n)
    pay = panel.pay[CONFIG["delisting"]["headline"]]
    close = pd.DataFrame(panel.close).ffill().to_numpy()
    rate = COSTS["borrow_bps"] / 1e4 / 252
    for r in trades.itertuples():
        for j, sign in ((r.x, -r.side), (r.y, r.side)):
            stop = min(r.exit, panel.end_row[j], n - 1)
            size, path = 0.5 * r.gross, close[r.entry: stop + 1, j] / close[r.entry, j]
            out[r.entry + 1: stop + 1] += size * sign * np.diff(path)
            out[r.entry] -= size * bps[j] / 1e4
            gone = panel.end_row[j] < min(r.exit, n)
            if gone and stop + 1 < n:
                night = rate if sign < 0 else 0.0
                out[stop + 1] += size * path[-1] * (sign * pay[j] - night)
            elif not gone and r.exit < n:
                out[stop] -= size * bps[j] / 1e4 * path[-1]
            if sign < 0:
                out[r.entry + 1: stop + 1] -= size * rate * path[:-1]
    return out


def session_and_night(panel: Panel, trades: pd.DataFrame) -> pd.DataFrame:
    """Gross result of each trade, per dollar of gross, cut into the part from the first to the
    last price of the sessions and the part across the nights. Days on which a leg lacks minute
    bars go to ``unknown``."""
    close = panel.close
    with np.errstate(invalid="ignore", divide="ignore"):
        inside = panel.last / panel.first - 1
    out = np.zeros((len(trades), 3))
    for i, r in enumerate(trades.itertuples()):
        d = np.arange(r.entry + 1, min(r.exit, len(close) - 1) + 1)
        whole, part, known = np.zeros(len(d)), np.zeros(len(d)), np.ones(len(d), dtype=bool)
        for j, sign in ((r.x, -r.side), (r.y, r.side)):
            base = close[d - 1, j] / close[r.entry, j]
            total = np.nan_to_num(0.5 * sign * base * (close[d, j] / close[d - 1, j] - 1))
            session = 0.5 * sign * base * inside[d, j]
            known &= np.isfinite(session)
            whole += total
            part += np.nan_to_num(session)
        out[i] = part[known].sum(), (whole - part)[known].sum(), whole[~known].sum()
    return pd.DataFrame(out, columns=["session", "night", "unknown"], index=trades.index)
