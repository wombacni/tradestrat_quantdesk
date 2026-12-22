"""The comparison books of ``mom_div`` and the whole-share inputs.

* ``ew_weights``: all eligible stocks, equal weight, reset on the same fill days (clarification
  C5.4); run at lag 1 without costs.
* ``five_name_weights``: the live rule of ``mom_rot_sp500`` (config/paper.yaml) through
  ``momentum_rotation.rotation_weights`` with ``lag=1``: decided at the last session of a month
  on data through the session before, filled at that last session's close. A row is dated with
  that data day (F-1), so the engine run at lag 1 fills at the month end. Clean members, the same
  prices, no price or volume filter (C5.5).
* ``derive_actions``: cash dividends per share and split ratios from adjusted and as-traded
  closes (the store has no such table for stocks).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(HERE), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import mom_signal  # noqa: E402
import nyse_calendar  # noqa: E402

from quantdesk.signals import total_return  # noqa: E402
from quantdesk.strategies import momentum_rotation as mr  # noqa: E402

#: common split and stock-dividend ratios, new shares per old share
_FORWARD = [1.25, 4 / 3, 1.5, 5 / 3, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0, 15.0,
            20.0, 25.0, 30.0, 40.0, 50.0]
SPLIT_RATIOS = np.array(sorted(_FORWARD + [1 / x for x in _FORWARD] + [2 / 3, 0.75, 0.8]))
SPLIT_TOLERANCE = 0.002   # relative distance of the factor step to a ratio
NOISE = 5e-6              # float32 rounding of the store: factor steps below this are nothing


# ------------------------------------------------------------------------- equal weight
def ew_weights(panel, *, first_fill=None, volume: str = mom_signal.DECIDING) -> pd.DataFrame:
    """1/N over all eligible stocks at F-1, on the fill days of the strategy. ``volume``: the
    dollar volume of the eligibility filter (``mom_signal.eligible``)."""
    m = mom_signal.market_of(panel)
    column = panel.prices.columns.get_indexer(m.names)
    rows, at = [], []
    for i, _ in mom_signal.fill_schedule(m.days, first_fill):
        cols = mom_signal.eligible(m, i, volume)
        weights = np.zeros(panel.prices.shape[1])
        if len(cols):
            weights[column[cols]] = 1.0 / len(cols)
        rows.append(weights)
        at.append(i)
    return mom_signal.frame_of(panel, rows, at)


# ------------------------------------------------------------------------- five names
def five_name_weights(panel) -> pd.DataFrame:
    """The five-name book's orders, each dated one session before its fill (the month end)."""
    book = mom_signal.RULE["five_name_book"]
    member = panel.extra["member"]
    names = [c for c in panel.prices.columns if c in member.columns]
    index = panel.prices.index
    # the planned rest of the current month, so that a month is not taken as over where the
    # data ends; the added days have no prices and give no rows of their own
    longer = index.append(nyse_calendar.rest_of_month(index[-1]))
    close = panel.prices[names].reindex(longer)
    flags = member.reindex(index=index, columns=names).to_numpy(dtype=float) > 0.5
    flags = pd.DataFrame(flags, index=index, columns=names).reindex(longer, fill_value=False)
    definition = book["signal_def"]
    score = total_return(close, definition["lookback"], definition["skip"])
    params = {"top_n": book["top_n"], "weighting": book["weighting"],
              "rebalance": book["rebalance"], "buffer": book["buffer"], "lag": 1}
    orders = mr.rotation_weights(close, flags.astype(bool), score, params).targets
    orders = orders.dropna(how="all")
    before = longer.get_indexer(orders.index) - 1
    use = (before >= 0) & (longer[np.maximum(before, 0)] <= index[-1])
    out = orders[use].set_axis(longer[before[use]])
    out.index.name = index.name
    return out.reindex(columns=panel.prices.columns, fill_value=0.0)


# ------------------------------------------------------------------------- books of books
def average_weights(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """The average book of several cells: the mean of their rows (same decision days)."""
    first = frames[0]
    for other in frames[1:]:
        if not (other.index.equals(first.index) and other.columns.equals(first.columns)):
            raise ValueError("the cells decide on different days or instruments")
    return pd.DataFrame(sum(f.to_numpy() for f in frames) / len(frames), index=first.index,
                        columns=first.columns)


# ------------------------------------------------------------------------- shares
def derive_actions(adjusted: pd.DataFrame,
                   traded: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """``(dividends per share, split ratios)`` on the dates of the two frames.

    With g the adjusted and h the as-traded price ratio from the last day with both, the factor
    adjusted / traded steps by k = g / h. A step within ``NOISE`` of 1 is rounding. A step at a
    common split ratio s is that split. The cash dividend per old share is what is left of the
    total return, D = P(prev) g - s P, so that (s P + D) / P(prev) = g exactly. Where that is
    negative (a reverse split hidden inside a spin-off, or an odd adjustment) there is no
    dividend and s = g P(prev) / P instead: the total return is kept either way.
    """
    if not (adjusted.index.equals(traded.index) and adjusted.columns.equals(traded.columns)):
        raise ValueError("adjusted and traded prices need the same dates and names")
    dividends = np.zeros(adjusted.shape)
    splits = np.ones(adjusted.shape)
    a, p = adjusted.to_numpy(dtype=float), traded.to_numpy(dtype=float)
    for j in range(a.shape[1]):
        rows = np.flatnonzero(np.isfinite(a[:, j]) & np.isfinite(p[:, j]))
        if len(rows) < 2:
            continue
        now, before = rows[1:], rows[:-1]
        g = a[now, j] / a[before, j]
        k = g / (p[now, j] / p[before, j])
        event = np.abs(k - 1.0) > NOISE
        near = SPLIT_RATIOS[np.argmin(np.abs(k[:, None] / SPLIT_RATIOS - 1.0), axis=1)]
        ratio = np.where(event & (np.abs(k / near - 1.0) <= SPLIT_TOLERANCE), near, 1.0)
        cash = p[before, j] * g - ratio * p[now, j]
        cash = np.where(np.abs(cash) <= NOISE * p[before, j], 0.0, cash)
        cash = np.where(event, cash, 0.0)
        negative = cash < 0
        ratio = np.where(negative, g * p[before, j] / p[now, j], ratio)
        dividends[now, j] = np.where(negative, 0.0, cash)
        splits[now, j] = ratio
    frame = dict(index=adjusted.index, columns=adjusted.columns)
    return pd.DataFrame(dividends, **frame), pd.DataFrame(splits, **frame)
