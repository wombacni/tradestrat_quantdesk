"""The frozen rule of earn_react_intraday as pure functions. Nothing here loads a file except the
constants (config/research/earn_react_intraday.yaml).

Bars are regular-session minute bars of one stock on one day: ``minute`` (minutes after midnight,
New York, stamp = start of the minute) and ``close``. The entry at time T is the close of the bar
stamped T, else of the next bar with a print. Nothing of day 1 decides whether to buy.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "earn_react_intraday.yaml").read_text())
PARENT_BP = float(CONFIG["costs_bp"]["parent"])
BASE_BP = {k: float(v) for k, v in CONFIG["costs_bp"]["base"].items()}
DOUBLE = float(CONFIG["costs_bp"]["double_factor"])
TIMES = tuple(BASE_BP)


def minutes(text: str) -> int:
    hour, minute = text.split(":")
    return 60 * int(hour) + int(minute)


def entry_minute(time: str, close_min: int) -> int:
    """The entry time of a session that closes at ``close_min``."""
    if close_min < 16 * 60:
        time = CONFIG["early_close"].get(time, time)
    return minutes(time)


def fill(minute: np.ndarray, close: np.ndarray, time: str, close_min: int) -> dict | None:
    """The entry at ``time``; None if the day has no regular bar. ``minute`` ascending, regular
    session only. ``fallback``: no print before the last regular minute, the event enters at the
    parent's fill. ``delay``: minutes from the entry time to the bar used."""
    if not len(minute):
        return None
    wanted = entry_minute(time, close_min)
    last = float(close[-1])
    i = int(np.searchsorted(minute, wanted))
    if i >= len(minute) or minute[i] >= close_min - 1:
        return {"price": last, "minute": close_min - 1, "close": last, "fallback": True,
                "delay": float("nan")}
    return {"price": float(close[i]), "minute": int(minute[i]), "close": last,
            "fallback": False, "delay": float(minute[i] - wanted)}


def near_split(k: float) -> bool:
    tol = CONFIG["identity"]["tolerance"]
    ratios = [float(r) for r in CONFIG["identity"]["split_ratios"]]
    return any(abs(k / r - 1.0) <= tol or abs(k * r - 1.0) <= tol for r in ratios)


def identity(last0: float, raw0: float, last1: float, raw1: float, split: bool) -> str:
    """"" if the bars belong to the parent's series, else why not. ``split``: a split is recorded
    in the night between day 0 and day 1."""
    if not (raw0 > 0 and raw1 > 0):
        return "no raw daily close"
    k0, k1 = last0 / raw0, last1 / raw1
    if not near_split(k0):
        return "day 0 price differs"
    if abs(k1 / k0 - 1.0) > CONFIG["identity"]["tolerance"] and not split:
        return "day 1 price differs"
    return ""


def cost_bp(time: str, double: bool = False) -> float:
    return BASE_BP[time] * (DOUBLE if double else 1.0)


def difference(close: np.ndarray, price: np.ndarray, fallback: np.ndarray, time: str,
               double: bool = False, costs: bool = True) -> np.ndarray:
    """d: return from the entry to the close of day 1, minus the extra entry cost against the
    parent's fill. Zero, costs included, where the event falls back to the parent's fill."""
    gross = np.asarray(close, float) / np.asarray(price, float) - 1.0
    parent = PARENT_BP * (DOUBLE if double else 1.0)
    extra = (cost_bp(time, double) - parent) / 1e4 if costs else 0.0
    return np.where(fallback, 0.0, gross - extra)


def break_even_bp(mean_gross: float) -> float:
    """Entry cost per side at which the mean difference is zero."""
    return PARENT_BP + mean_gross * 1e4


def week_interval(values: np.ndarray, weeks: np.ndarray) -> dict:
    """Mean of the events with a 95% interval from a bootstrap of whole weeks."""
    values = np.asarray(values, float)
    _, code = np.unique(np.asarray(weeks), return_inverse=True)
    total = np.bincount(code, weights=values)
    count = np.bincount(code).astype(float)
    rng = np.random.default_rng(CONFIG["bootstrap"]["seed"])
    pick = rng.integers(0, len(total), size=(CONFIG["bootstrap"]["draws"], len(total)))
    means = total[pick].sum(axis=1) / count[pick].sum(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    resid = total - values.mean() * count
    g = len(total)
    se = float(np.sqrt(g / max(g - 1, 1) * np.sum(resid ** 2)) / len(values))
    return {"mean": float(values.mean()), "lo": float(lo), "hi": float(hi),
            "t_week": float(values.mean() / se) if se > 0 else float("nan"),
            "events": len(values), "weeks": g, "sd": float(values.std(ddof=1))}
