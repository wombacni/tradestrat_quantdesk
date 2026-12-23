"""Look-ahead probe of features and book together: for a few days, change every bar from a check
time on (and every closing cross from that day on) and rebuild. No decision or size up to that
check and no fill before it may change. ``reacts``: changing the last bar before the check
changes a decision somewhere (without that a pass shows nothing)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import book, features

KINDS = ("up", "down", "shuffle", "drop")
PRICES = ["open", "high", "low", "close", "volume"]


def _changed(bars: pd.DataFrame, mask: np.ndarray, kind: str, rng) -> pd.DataFrame:
    if not mask.any():
        return bars
    if kind == "drop":
        return bars[~mask]
    out = bars.copy()
    values = out[PRICES].to_numpy(dtype=float, copy=True)
    rows = np.flatnonzero(mask)
    if kind == "shuffle":
        values[rows] = values[rows[rng.permutation(len(rows))]]
    else:
        factor = rng.uniform(3.0, 10.0, len(rows))
        values[rows] *= (factor if kind == "up" else 1.0 / factor)[:, None]
    out[PRICES] = values
    return out


def _window(inputs: dict, member: pd.DataFrame, calendar: pd.DataFrame, day, builder):
    """Cube of the sessions up to ``day`` built from ``inputs``: name -> (bars, crosses,
    events)."""
    days, checks = [], []
    for name, (bars, crosses, events) in inputs.items():
        if bars.empty:
            continue
        a, b = builder(bars, crosses, calendar, events)
        days.append(a.assign(name=name))
        checks.append(b.assign(name=name))
    window = member.loc[:day, list(inputs)]
    days, checks = pd.concat(days), pd.concat(checks)
    days = days[days.index >= window.index[0]]
    checks = checks[checks.index >= window.index[0]]
    return book.make_cube(days, checks, window, calendar)


def _known(cube, slots, side, t_index: int):
    decisions: list = []
    trades = book.run_book(cube, [len(cube.dates) - 1], slots, side, decisions)
    orders = [(k, sold, bought) for _, k, sold, bought in decisions if k <= t_index]
    fills = sorted((int(r.name_), int(r.k), float(r.entry)) for r in
                   trades.rename(columns={"name": "name_"}).itertuples() if r.k < t_index)
    return orders, fills


def probe(load, member: pd.DataFrame, calendar: pd.DataFrame, days: list, slots, side="long",
          cuts: int = 2, back: int = 45, seed: int = 0, builder=features.build_name) -> dict:
    """``load(day, first)`` -> name -> (bars, closing crosses, events) from ``first`` to ``day``.
    ``days``: the sessions to probe."""
    rng = np.random.default_rng(seed)
    differences, reacts, probed = [], False, 0
    for day in days:
        first = pd.Timestamp(day) - pd.Timedelta(days=back)
        inputs = load(day, first)
        sessions = member.loc[first:day].index
        part = member.loc[sessions]
        base_cube = _window(inputs, part, calendar, day, builder)
        n_k = int(base_cube.checks_in_day[-1])
        busy: list = []
        book.run_book(base_cube, [len(base_cube.dates) - 1], slots, side, busy)
        acting = [k for _, k, sold, bought in busy if sold or bought]
        picks = {int(rng.integers(n_k))}
        if acting:
            picks |= {int(k) for k in rng.choice(acting, min(cuts, len(acting)), replace=False)}
        for t in sorted(picks):
            probed += 1
            minute = int(features.CHECKS[t])
            base = _known(base_cube, slots, side, t)

            def altered(mask_of, kind, cross: bool, inputs=inputs, day=day):
                out = {}
                for name, (bars, crosses, events) in inputs.items():
                    index = pd.DatetimeIndex(bars.index)
                    new = _changed(bars, mask_of(index), kind, rng)
                    if cross:
                        crosses = crosses.copy()
                        at = crosses.index >= pd.Timestamp(day)
                        crosses[at] = crosses[at] * rng.uniform(3.0, 10.0)
                    out[name] = (new, crosses, events)
                return out

            def later(index, day=day, minute=minute):
                date = index.normalize()
                stamp = np.asarray(index.hour * 60 + index.minute)
                return np.asarray(date > day) | (np.asarray(date == day) & (stamp >= minute))

            def last_seen(index, day=day, minute=minute):
                date = index.normalize()
                stamp = np.asarray(index.hour * 60 + index.minute)
                out = np.zeros(len(index), bool)
                rows = np.flatnonzero(np.asarray(date == day) & (stamp < minute))
                if len(rows):
                    out[rows[-1]] = True
                return out

            for kind in KINDS:
                cube = _window(altered(later, kind, True), part, calendar, day, builder)
                if _known(cube, slots, side, t) != base:
                    differences.append({"date": str(pd.Timestamp(day).date()), "check": minute,
                                        "kind": kind})
            if not reacts:
                for kind in ("up", "down"):
                    cube = _window(altered(last_seen, kind, False), part, calendar, day, builder)
                    if _known(cube, slots, side, t)[0] != base[0]:
                        reacts = True
    return {"ok": not differences and reacts, "passed": not differences, "reacts": reacts,
            "cuts": probed, "sessions": [str(pd.Timestamp(d).date()) for d in days],
            "differences": differences[:10]}
