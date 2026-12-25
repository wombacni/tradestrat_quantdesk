"""The two pure pieces of the R2 check: what the panel says about a day, and what a book had on."""

from __future__ import annotations

import numpy as np
import pandas as pd

RIGHT = "R2 right"
WRONG = "R2 wrong"
NO_SERIES = "panel has no such series"
UNCLEAR = "unclear"
BEFORE = "before the panel"
PANEL_FROM = pd.Timestamp("2016-01-01")


def classify(day, unadjusted: float, adjusted: float, panel: float, tolerance: float = 0.03) -> str:
    """Which of the two day returns the panel's return agrees with (log distance)."""
    if pd.Timestamp(day) < PANEL_FROM:
        return BEFORE
    if not np.isfinite(panel):
        return NO_SERIES
    far = [abs(np.log((1 + panel) / (1 + r))) for r in (unadjusted, adjusted)]
    if far[0] <= tolerance < far[1]:
        return WRONG
    if far[1] <= tolerance < far[0]:
        return RIGHT
    return UNCLEAR


def on_the_day(held: pd.Series, day, adjusted: float, true: float) -> tuple[float, float]:
    """Weight held into ``day`` and the return the book was credited too much (weight x gap)."""
    weight = float(held.get(pd.Timestamp(day), 0.0))
    return weight, weight * (adjusted - true)


def afterwards(held: pd.Series, returns: pd.Series, day) -> tuple[int, float]:
    """Sessions after ``day`` with a position in the name, and the sum of weight x return there."""
    later = held[held.index > pd.Timestamp(day)]
    later = later[later != 0]
    return len(later), float((later * returns.reindex(later.index).fillna(0.0)).sum())
