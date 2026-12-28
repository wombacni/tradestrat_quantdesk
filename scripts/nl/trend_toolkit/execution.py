# ruff: noqa: E501
"""From the state of a day to the share held: a day of delay, a dead band, or the desk's quarters."""

from __future__ import annotations

import numpy as np
import pandas as pd


def hold_band(state, band) -> pd.Series:
    """Keep the old share until the wanted one is at least `band` away (0 and 1 are always taken)."""
    x = state.to_numpy(float)
    y, cur = np.empty(len(x)), x[0]
    for i, v in enumerate(x):
        if abs(v - cur) >= band - 1e-12 or (v != cur and v in (0.0, 1.0)):
            cur = v
        y[i] = cur
    return pd.Series(y, state.index)


def daily(state, band=0.10) -> pd.Series:
    """Known at the close of t-1, traded at the close of t, earning from t+1."""
    return hold_band(state, band).shift(2).fillna(1.0)


def quarters(state, anchors=(5, 10, 15, 0)) -> pd.Series:
    """A quarter of the book on each anchor session of the month (0 = the last), same delay."""
    ix = state.index
    m = ix.to_period("M")
    last = np.append(m[1:] != m[:-1], False)
    nth = pd.Series(1, ix).groupby(m).cumsum()
    seen = state.shift(1)
    parts = [
        seen.where(pd.Series(last, ix) if k == 0 else nth == k).ffill().shift(1).fillna(1.0)
        for k in anchors
    ]
    return sum(parts) / len(parts)
