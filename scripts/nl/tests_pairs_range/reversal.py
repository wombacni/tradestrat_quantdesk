"""Plain short-term reversal of the same stocks: what a pairs rule may be no more than.

Every fifth session the stocks that could be a leg of an industry pair are ranked on their return
over the last 5 (21) sessions minus that of their industry's other stocks. The lowest fifth is
bought, the highest fifth sold short (only stocks above the short floor), equal weights, one dollar
a side, held 5 (21) sessions in overlapping slices. Signal at the close of t, fill at t+1.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from bench import engine

from .data import Panel
from .formation import cost_bps, usable
from .rule import delisting
from .settings import CONFIG

C = CONFIG["reversal"]


def picks(panel: Panel, t: int, window: int) -> tuple[np.ndarray, np.ndarray]:
    """(bought, sold) columns on the closes to t."""
    ok = usable(panel, t, max(window + 1, 63)) & (panel.fine[t] >= 0)
    cols = np.flatnonzero(ok)
    if not len(cols):
        return cols, cols
    move = panel.close[t, cols] / panel.close[t - window, cols] - 1
    g = pd.Series(move).groupby(panel.fine[t, cols])
    size, total = g.transform("size").to_numpy(), g.transform("sum").to_numpy()
    keep = size >= C["names"]
    cols, rel = cols[keep], (move - (total - move) / np.maximum(size - 1, 1))[keep]
    k = int(len(cols) * C["share"])
    order = np.lexsort((cols, rel))
    high = cols[order[len(cols) - k:]]
    return cols[order[:k]], high[panel.short_ok[t, high]]


def targets(panel: Panel, window: int) -> tuple[np.ndarray, np.ndarray]:
    """(decision rows, row x instrument weights)."""
    first = int(panel.days.searchsorted(pd.Timestamp(CONFIG["first_signal"]))) - 1
    rows = np.arange(first, len(panel.days), C["step"])
    slices = max(1, round(window / C["step"]))
    each = np.zeros((len(rows), len(panel.names)))
    for i, t in enumerate(rows):
        low, high = picks(panel, t, window)
        if len(low) and len(high):
            each[i, low], each[i, high] = 1.0 / len(low), -1.0 / len(high)
    out = np.zeros_like(each)
    for i, t in enumerate(rows):
        live = each[max(0, i - slices + 1): i + 1]
        out[i] = np.where(panel.end_row >= t, live.sum(axis=0) / slices, 0.0)
    return rows, out


def run(panel: Panel, window: int, info=None, register: bool = False):
    rows, w = targets(panel, window)
    bps = np.full(len(panel.names), float(CONFIG["costs"]["fund"]))
    size = np.abs(w[:, : panel.n])
    paid = (size * cost_bps(panel.dv[rows])).sum(axis=0)
    bps[: panel.n] = np.divide(paid, size.sum(axis=0), out=np.full(panel.n, 5.0),
                               where=size.sum(axis=0) > 0)
    c = engine.Costs(bps=dict(zip(panel.names, bps.tolist(), strict=True)),
                     borrow_bps=CONFIG["costs"]["borrow_bps"],
                     financing_spread=CONFIG["costs"]["financing_spread"])
    frame = pd.DataFrame(w, index=panel.days[rows], columns=panel.names)
    return engine.run_weights(panel.bench, frame, c, cash="tbill", info=info, lag=1,
                              missing="hold", delisting=delisting(panel), register=register)
