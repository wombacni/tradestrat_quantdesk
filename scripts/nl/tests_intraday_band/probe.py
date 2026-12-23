"""Look-ahead probe of the fill simulator: change every bar from a check time on (that day and
later) and the daily closes from that day on; no decision or size up to that check, no fill
before it and no earlier day may change. ``reacts``: changing the last bar before the check
changes a decision somewhere (without that a pass shows nothing)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import rule

KINDS = ("up", "down", "shuffle", "drop")


def _change(bars: pd.DataFrame, mask: np.ndarray, kind: str, rng) -> pd.DataFrame:
    if kind == "drop":
        return bars[~mask]
    values = bars.to_numpy(dtype=float, copy=True)
    rows = np.flatnonzero(mask)
    if kind == "shuffle":
        values[rows] = values[rows[rng.permutation(len(rows))]]
    else:
        factor = rng.uniform(3.0, 10.0, len(rows))
        values[rows] *= (factor if kind == "up" else 1.0 / factor)[:, None]
    return pd.DataFrame(values, index=bars.index, columns=bars.columns)


def _known(decisions: pd.DataFrame, day, t) -> tuple[pd.DataFrame, pd.DataFrame]:
    past = decisions["date"] < day
    orders = decisions[past | ((decisions["date"] == day) & (decisions["check"] <= t))]
    fills = decisions[past | ((decisions["date"] == day) & (decisions["check"] < t))]
    return (orders[["date", "check", "target", "size"]].reset_index(drop=True),
            fills[["date", "check", "position", "fill"]].reset_index(drop=True))


def _same(a: tuple, b: tuple) -> bool:
    return all(x.shape == y.shape and x.equals(y) for x, y in zip(a, b, strict=True))


def probe(bars: pd.DataFrame, closes: pd.Series, daily_close: pd.Series, spec: rule.Spec,
          start, cuts: int = 12, seed: int = 0, run=rule.simulate) -> dict:
    """``bars`` of one instrument. ``run`` is the simulator under test (tests pass a cheat)."""
    rng = np.random.default_rng(seed)
    days, decisions = run(bars, closes, daily_close, spec)
    ready = days.index[days["ready"] & (days.index >= pd.Timestamp(start))]
    if not len(ready):
        raise ValueError("no ready session to probe")
    early = [d for d in ready if closes[d] - d < (closes[ready] - ready).max()]
    traded = sorted(set(decisions.loc[decisions["target"] != 0, "date"]) & set(ready))
    chosen = set()
    for pool, n in ((early, 3), (traded, cuts), (list(ready), cuts)):
        take = min(n, len(pool), cuts - len(chosen))
        if take > 0:
            chosen |= {pool[i] for i in rng.choice(len(pool), take, replace=False)}
    time = bars.index
    date = time.normalize()
    stamp = np.asarray(time.hour * 60 + time.minute)
    differences, reacts = [], False
    for day in sorted(chosen):
        rows = decisions[decisions["date"] == day]
        held = rows[rows["target"] != 0]["check"]
        picks = {int(rows["check"].iloc[rng.integers(len(rows))])}
        if len(held):
            picks.add(int(held.iloc[rng.integers(len(held))]))
        for t in sorted(picks):
            later = np.asarray(date > day) | (np.asarray(date == day) & (stamp >= t))
            base = _known(decisions, day, t)
            for kind in KINDS:
                daily = daily_close.copy()
                at = daily.index >= day
                daily[at] *= rng.uniform(3.0, 10.0, int(at.sum()))
                new_days, new = run(_change(bars, later, kind, rng), closes, daily, spec)
                earlier = days.index < day
                if not (_same(base, _known(new, day, t))
                        and new_days[new_days.index < day].equals(days[earlier])):
                    differences.append({"date": str(day.date()), "check": t, "kind": kind})
            if not reacts:
                seen = np.asarray(date == day) & (stamp < t)
                if seen.any():
                    last = np.zeros(len(bars), dtype=bool)
                    last[np.flatnonzero(seen)[-1]] = True
                    for kind in ("up", "down"):
                        _, new = run(_change(bars, last, kind, rng), closes, daily_close, spec)
                        if not _same(base, _known(new, day, t)):
                            reacts = True
    return {"ok": not differences and reacts, "passed": not differences, "reacts": reacts,
            "sessions": [str(d.date()) for d in sorted(chosen)],
            "early_closes_probed": int(len(set(early) & chosen)),
            "differences": differences[:10]}
