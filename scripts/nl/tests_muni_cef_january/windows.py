"""January windows and the statistics per January (clarification C1, falsifiers, conditions).

A window belongs to January Y and is the union over all cells: from S of the ``fifth_last`` cells
(the fill day itself, on which their entry cost is booked) to tau(January Y). Nothing here looks
at data: the window of a day follows from the calendar.
"""

from __future__ import annotations

import math

import pandas as pd
from bench import stats

from . import rule


def january_labels(days: pd.DatetimeIndex) -> pd.Series:
    """Window name ("2008", ...) of each day of a path, for the windows lying wholly in ``days``;
    days outside a window are not in the result."""
    sessions = rule.sessions_of(days)
    back = rule.RULE["sessions_before_month_end"]["fifth_last"]
    labels = {}
    for year in range(days[0].year, days[-1].year + 2):
        dec = rule.month_end_position(sessions, year - 1, 12)
        jan = rule.month_end_position(sessions, year, 1)
        if dec is None or jan is None or dec - back < 0 or jan >= len(days):
            continue
        labels.update(dict.fromkeys(sessions[dec - back : jan + 1], str(year)))
    return pd.Series(labels, dtype=object)


def january_stats(excess: pd.Series, labels: pd.Series) -> dict:
    """``stats.window_table``: per January the compounded net excess return, over Januaries the
    mean, the plain t, the share positive and the largest January's share of the total."""
    if labels.nunique() < 2:
        return {"n_windows": int(labels.nunique()), "returns": {}, "mean": math.nan,
                "t": math.nan, "reason": "fewer than two complete Januaries"}
    return stats.window_table(excess, labels)


def falsifier_development(hedged: dict) -> dict:
    """Falsified if the mean January of the hedged cells is not above zero with t of 2."""
    mean, t = hedged["mean"], hedged["t"]
    return {"mean": mean, "t": t, "n": hedged["n_windows"],
            "falsified": not (mean > 0 and t >= 2.0)}


def falsifier_locked(hedged_locked: dict, development_mean: float) -> dict:
    """Falsified if the locked mean is at or below zero or below half the development mean."""
    mean = hedged_locked["mean"]
    return {"mean": mean, "development_mean": development_mean,
            "half_of_development": 0.5 * development_mean, "t": hedged_locked["t"],
            "n": hedged_locked["n_windows"],
            "falsified": not (mean > 0 and mean >= 0.5 * development_mean)}


def falsifier_state_funds(hedged: dict) -> dict:
    """Falsified if the January-window t of the hedged cells is below 1.5."""
    mean, t = hedged["mean"], hedged["t"]
    return {"mean": mean, "t": t, "n": hedged["n_windows"], "falsified": not t >= 1.5,
            "same_sign_and_t": bool(mean > 0 and t >= 1.5)}


def mean_is_positive(january: dict) -> bool:
    """Condition of the rulings: the net mean of the ``last_session`` half is positive."""
    return bool(january["mean"] > 0)
