# ruff: noqa: E501
"""Family 2: return signs over several horizons, their mean, and the turning-point states."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .common import excess, latch, min_hold, result


def tsmom(d, n=252):
    x = excess(d).rolling(n).sum()
    return result(latch(x >= 0, x < 0), x)


def tsmom_multi(d, horizons=(21, 63, 252)):
    parts = [tsmom(d, int(n))["state"] for n in horizons]
    s = sum(parts) / len(parts)
    return result(s, s)


def legs(d, slow, fast):
    """Slow and fast leg up? On the level itself, as the desk's filter; missing history counts as up."""
    c = d["close"]
    return ~(c / c.shift(slow) < 1), ~(c / c.shift(fast) < 1)


def cycle(d, slow=252, fast=21) -> pd.Series:
    """3 Bull, 2 Correction (slow up, fast down), 1 Rebound (slow down, fast up), 0 Bear."""
    a, b = legs(d, slow, fast)
    return 2 * a.astype(int) + b.astype(int)


def turn_out(d, slow=252, fast=21):
    """The present filter's daily state: out only when both legs point down."""
    k = cycle(d, slow, fast)
    return result((k > 0).astype(float), k / 3)


def turn_blend(d, slow=252, fast=21):
    k = cycle(d, slow, fast)
    return result(k.map({3: 1.0, 2: 0.5, 1: 0.5, 0: 0.0}), k / 3)


def turn_daily(d, slow=252, fast=21, hold=10):
    return result(min_hold(turn_out(d, slow, fast)["state"], hold), cycle(d, slow, fast) / 3)


def turn_dyn(d, slow=252, fast=21, ahead=21, need=252):
    """Each state is held only if the days after it have beaten cash so far.

    The outcome of day t is known at t + ahead: only finished outcomes enter the mean.
    """
    k = cycle(d, slow, fast)
    fwd = excess(d).rolling(ahead).sum()  # at day t: the outcome of day t - ahead
    was = k.shift(ahead)
    mean = pd.DataFrame(index=k.index)
    for s in range(4):
        hit = fwd.where(was == s)
        ok = hit.expanding().count() >= need
        mean[s] = hit.expanding().mean().where(ok)
    now = np.take_along_axis(mean.to_numpy(), k.to_numpy()[:, None], 1)[:, 0]
    state = np.where(np.isnan(now), (k > 0).astype(float), (now >= 0).astype(float))
    return result(pd.Series(state, k.index), pd.Series(now, k.index))
