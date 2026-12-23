"""Look-ahead probe: change every price after an order's cut-off; no order sent up to then may
change. ``reacts``: changing the last price known at the cut-off changes an order (without that a
pass shows nothing). Cut-offs: a closing order (15:49 of day t) and an opening order (before the
open of day t, on data of the day before)."""

from __future__ import annotations

import copy

import numpy as np
import pandas as pd

from . import data, rule

KINDS = ("scale", "shuffle", "drop")


def _change(values: np.ndarray, rows: slice, kind: str, rng) -> np.ndarray:
    out = np.array(values, dtype=float, copy=True)
    part = out[rows]
    if kind == "drop":
        part = np.full_like(part, np.nan)
    elif kind == "shuffle":
        part = part[:, rng.permutation(part.shape[1])]
    else:
        part = part * rng.uniform(0.2, 5.0, part.shape)
    out[rows] = part
    return out


def disturbed(m: rule.Market, t: int, when: str, kind: str, rng) -> rule.Market:
    """``m`` with everything that is unknown at the cut-off changed."""
    new = copy.copy(m)
    today = slice(t, None)
    later = slice(t + 1, None)
    for field in ("close", "raw", "c_in", "c_out"):
        setattr(new, field, _change(getattr(m, field), today, kind, rng))
    for field in ("o_in", "o_out", "kc"):
        setattr(new, field, _change(getattr(m, field), later if when == "close" else today, kind,
                                    rng))
    new.__post_init__()
    return new


def orders_of(m: rule.Market, start, form: str, t: int, when: str, names: int, run) -> list:
    fills = rule.fill_days(m.days)
    first = m.days.searchsorted(pd.Timestamp(start))
    first_fill = fills[fills < first][-1]
    lists = {int(f): rule.ranked(m, int(f)) for f in fills if first_fill <= f <= t}
    _, orders = run(m, rule.top(lists, names), form, stop=t)
    return [o for o in orders if o[0] < t or o[1] == "open" or when == "close"]


def probe(m: rule.Market, start, end, cuts: int = 10, names: int = 10, seed: int = 0,
          run=rule.simulate) -> dict:
    """``run`` is the simulator under test (tests pass a cheat)."""
    rng = np.random.default_rng(seed)
    lo = m.days.searchsorted(pd.Timestamp(start))
    hi = m.days.searchsorted(pd.Timestamp(end))
    fills = [f for f in rule.fill_days(m.days) if lo <= f < hi]
    chosen = set(rng.choice(fills, min(len(fills), cuts // 2), replace=False).tolist())
    chosen |= {f + 1 for f in list(chosen)[:2] if f + 1 < hi}
    chosen |= set(rng.integers(lo, hi, cuts - len(chosen)).tolist())
    differences, reacts = [], {}
    for form, when in (("night", "close"), ("session", "open")):
        reacts[form] = False
        for t in sorted(chosen):
            base = orders_of(m, start, form, t, when, names, run)
            for kind in KINDS:
                other = orders_of(disturbed(m, t, when, kind, rng), start, form, t, when, names,
                                  run)
                if other != base:
                    differences.append({"form": form, "date": str(m.days[t].date()),
                                        "kind": kind})
            if not reacts[form]:
                near = copy.copy(m)
                if when == "close":
                    near.kc = _change(m.kc, slice(t, t + 1), "scale", rng)
                else:
                    near.c_out = _change(m.c_out, slice(t - 1, t), "scale", rng)
                near.__post_init__()
                reacts[form] = orders_of(near, start, form, t, when, names, run) != base
    ok = not differences and all(reacts.values())
    return {"ok": ok, "passed": not differences, "reacts": reacts,
            "days": [str(m.days[t].date()) for t in sorted(chosen)],
            "month_ends_probed": len(set(chosen) & set(fills)), "differences": differences[:10]}


def bar_probe(bars: pd.DataFrame, early: pd.Series, days, seed: int = 0) -> dict:
    """The price known at the closing order must not depend on bars from 15:49 (12:49) on."""
    rng = np.random.default_rng(seed)
    base = data.day_fills(bars, early)["known"]
    stamp = np.asarray(bars.index.hour * 60 + bars.index.minute)
    date = bars.index.normalize()
    bad, reacts = [], False
    for day in days:
        limit = 12 * 60 + 49 if early[day] else 15 * 60 + 49
        later = np.asarray(date > day) | (np.asarray(date == day) & (stamp >= limit))
        new = bars.copy()
        new.loc[later, ["open", "high", "low", "close"]] *= rng.uniform(2.0, 5.0)
        if not data.day_fills(new, early)["known"].loc[:day].equals(base.loc[:day]):
            bad.append(str(day.date()))
        seen = np.flatnonzero(np.asarray(date == day) & (stamp < limit))
        if len(seen):
            new = bars.copy()
            new.iloc[seen[-1], new.columns.get_loc("close")] *= 2.0
            reacts |= data.day_fills(new, early)["known"][day] != base[day]
    return {"ok": bool(not bad and reacts), "differences": bad, "reacts": bool(reacts)}
