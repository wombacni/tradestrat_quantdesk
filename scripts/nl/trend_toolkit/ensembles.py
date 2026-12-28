# ruff: noqa: E501
"""The combinations fixed before looking: several speeds, a crash override, fast against slow, two keys."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .averages import ema_cross
from .common import latch, min_hold, result
from .execution import quarters
from .momentum import turn_out
from .reversal import nearness
from .volatility import crash_on


def speeds(d, pairs=((8, 32), (16, 64), (32, 128), (64, 256)), band=0.005):
    s = sum(ema_cross(d, a, b, band)["state"] for a, b in pairs) / len(pairs)
    return result(s, s)


def speeds_crash(d, crash, **kw):
    s = speeds(d, **kw)["state"]
    return result(s.where(~crash_on(d, crash), 0.0), s)


def present_crash(d, crash, slow=252, fast=21):
    """The present filter's quarters, already at their dates, times the crash trigger.

    The quarters are moved back by the two days that `execution.daily` adds, so that both parts trade
    with exactly one day of delay.
    """
    q = quarters_state(turn_out(d, slow, fast)["state"])
    return result(q.where(~crash_on(d, crash), 0.0), q)


def quarters_state(state, anchors=(5, 10, 15, 0)) -> pd.Series:
    """The share the quarters form wants at the close of each day (its trade follows a day later).

    A decision for the close of session k uses the state of session k-1, so it is known at k-1. Whether
    tomorrow is session 5, 10, 15 or the last of the month is known from the exchange calendar; here it
    is read from the next date of the index, or a weekday calendar on the last day of the data.
    """
    held = quarters(extend(state), anchors)
    return pd.Series(held.to_numpy()[2:], state.index)


def extend(state) -> pd.Series:
    """Two more business days, so that the last real day also gets its wanted share."""
    more = pd.bdate_range(state.index[-1] + pd.Timedelta(days=1), periods=2)
    return pd.concat([state, pd.Series(state.iloc[-1], more)])


def two_key(d, crash, depth=0.10, high=252, exit=(20, 100), back=(10, 50), band=0.005, hold=10,
            steps=(0, 5)):  # fmt: skip
    """Out needs a fall beyond an ordinary setback AND a falling trend; back when the fast trend turns."""
    deep = (nearness(d, high) <= 1 - depth) | crash_on(d, crash)
    down = ema_cross(d, *exit, band)["state"] < 0.5
    up = ema_cross(d, *back, band)["state"] > 0.5
    s = min_hold(latch(up & ~(deep & down & ~up), deep & down & ~up), hold)
    parts = [s.shift(k).fillna(1.0) for k in steps]
    # the later half moves only if the signal still stands
    out = parts[0].copy()
    for p in parts[1:]:
        out = out + p.where(p == parts[0], np.nan).ffill().fillna(1.0)
    return result(out / len(parts), nearness(d, high))


def vote(states, out=0.35, back=0.65):
    s = pd.concat(states, axis=1).mean(axis=1)
    return result(latch(s >= back, s <= out), s)
