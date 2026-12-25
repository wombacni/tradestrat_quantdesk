"""Is it a range? Two definitions for the market, one for the pair's industry, fixed in the plan.

Row t uses closes up to t only. ``quiet``: the market's move over 63 sessions is smaller than its
median of the last five years, and its volatility of 21 sessions is not in the top fifth of those
years. ``trendless``: the move is smaller than the median move of a random walk of the same
volatility (0.6745 deviations). ``industry``: the same trend measure on the equal weight of the
pair's industry, with its volatility outside the top fifth of its last year.

A range is a phase, not a day: each state is on at t when its raw condition held on at least 15 of
the last 21 sessions to t. The raw conditions are kept beside (``quiet_raw`` ...), described only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .data import Panel
from .settings import CONFIG

R = CONFIG["range"]


def trend_strength(level: pd.DataFrame | pd.Series, window: int):
    """|log return over the window| over its daily volatility times the root of the window."""
    logs = np.log(level)
    vol = logs.diff().rolling(window, min_periods=window).std()
    return logs.diff(window).abs() / (vol * np.sqrt(window))


def lasting(raw):
    """The raw condition held on at least ``held`` of the ``last`` sessions, today included."""
    c = R["lasting"]
    return raw.astype(float).rolling(c["last"], min_periods=c["last"]).sum() >= c["held"]


def market(level: pd.Series, days: pd.DatetimeIndex) -> pd.DataFrame:
    """``quiet`` and ``trendless`` per day, and both raw, from the index fund's own long series."""
    m, logs = R["market"], np.log(level)
    move = logs.diff(m["window"]).abs()
    vol = logs.diff().rolling(m["vol"], min_periods=m["vol"]).std()
    past = dict(window=m["history"], min_periods=m["least"])
    usual, high = (move.rolling(**past).quantile(m["move_quantile"]),
                   vol.rolling(**past).quantile(m["vol_quantile"]))
    raw = pd.DataFrame({
        "quiet": (move < usual) & (vol <= high),
        "trendless": trend_strength(level, R["trend"]["window"]) < R["trend"]["limit"]})
    raw[usual.isna() | high.isna()] = False
    out = pd.concat([lasting(raw), raw.add_suffix("_raw")], axis=1)
    return out.reindex(days, fill_value=False)


def industry(panel: Panel, raw: bool = False) -> dict[int, np.ndarray]:
    """Narrow industry -> bool per day. The equal weight of its listed stocks (of the day before);
    a day with fewer than ``names`` of them has no state and counts as no range."""
    c, n = R["industry"], panel.n
    close = panel.close[:, :n]
    step = np.full(close.shape, np.nan)
    with np.errstate(invalid="ignore"):
        step[1:] = close[1:] / close[:-1] - 1
    on = np.zeros(close.shape, dtype=bool)
    on[1:] = panel.member[:-1]
    # before the first list a stock has no code: its first code stands in, for the look-back only
    fine = panel.fine
    out = {}
    for code in np.unique(fine[fine >= 0]):
        mine = on & (np.vstack([fine[:1], fine[:-1]]) == code) & np.isfinite(step)
        count = mine.sum(axis=1)
        mean = np.where(mine, step, 0.0).sum(axis=1) / np.maximum(count, 1)
        level = pd.Series(np.cumprod(1 + mean))
        vol = np.log(level).diff().rolling(c["vol"], min_periods=c["vol"]).std()
        high = vol.rolling(c["history"], min_periods=c["least"]).quantile(c["vol_quantile"])
        calm = (trend_strength(level, c["window"]) < c["limit"]) & (vol <= high)
        full = pd.Series(count >= c["names"]).rolling(c["window"], min_periods=1).min() > 0
        state = calm & full
        out[int(code)] = (state if raw else lasting(state)).to_numpy()
    return out


def share(flags: np.ndarray, rows: slice) -> dict:
    """Share of the days, number of separate spells and their median length in sessions."""
    f = np.asarray(flags[rows], dtype=bool)
    edge = np.flatnonzero(np.diff(np.r_[False, f, False].astype(int)))
    spells = edge[1::2] - edge[::2]
    return {"days": int(len(f)), "share": float(f.mean()), "spells": int(len(spells)),
            "median_spell": float(np.median(spells)) if len(spells) else 0.0}
