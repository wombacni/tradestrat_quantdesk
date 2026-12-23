"""The noise-band rule and its fill simulator (pre-registration intraday_band, "Exact rule").

Bars are stamped at their start. A check at time T sees bars stamped before T only; its order is
filled at the open of the first bar stamped T or later; a position left at the end of the session
is closed at the close of the last bar. Shares are fixed for the day (equity x size / open), so
a day's return on equity is size x sum of (direction x price change) / open.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "intraday_band.yaml").read_text())
FIELDS = ("open", "high", "low", "close", "volume")


@dataclass(frozen=True)
class Spec:
    """One form of the rule. ``side``: "long" (long or flat) or "both". ``cap`` None: size 1."""

    side: str = "long"
    cap: float | None = CONFIG["rule"]["cap"]
    open: str = CONFIG["us"]["open"]
    vwap: str = CONFIG["us"]["vwap"]          # "volume" or "equal" (no volume weighting)
    lookback: int = CONFIG["rule"]["lookback"]
    step: int = CONFIG["rule"]["step_minutes"]
    target_vol: float = CONFIG["rule"]["target_vol"]
    vol_days: int = CONFIG["rule"]["vol_days"]


def minutes_of(clock: str) -> int:
    hours, mins = clock.split(":")
    return 60 * int(hours) + int(mins)


def check_times(open_min: int, close_min: int, step: int) -> list[int]:
    """Every ``step`` minutes from open + step to close - step (minutes after midnight)."""
    return list(range(open_min + step, close_min - step + 1, step))


def sizes(daily_close: pd.Series, spec: Spec) -> pd.Series:
    """Size of each day from the daily returns up to the day before; NaN until there are enough."""
    if spec.cap is None:
        return pd.Series(1.0, index=daily_close.index)
    vol = daily_close.pct_change(fill_method=None).rolling(spec.vol_days).std(ddof=1).shift(1)
    out = np.minimum(spec.cap, spec.target_vol / vol.replace(0.0, np.nan))
    out[(vol == 0)] = spec.cap
    return out


def sessions_of(bars: pd.DataFrame) -> list[tuple]:
    """(date, minute stamps, open, high, low, close, volume) per session of sorted bars."""
    index = pd.DatetimeIndex(bars.index)
    if not (index.is_monotonic_increasing and index.is_unique):
        raise ValueError("bars must be sorted by time without duplicates")
    day = index.normalize()
    stamp = np.asarray(index.hour * 60 + index.minute)
    values = [bars[f].to_numpy(dtype=float) for f in FIELDS]
    cuts = np.flatnonzero(np.r_[True, day[1:] != day[:-1], True])
    return [(day[a], stamp[a:b], *[v[a:b] for v in values])
            for a, b in zip(cuts[:-1], cuts[1:], strict=True)]


def simulate(bars: pd.DataFrame, closes: pd.Series, daily_close: pd.Series,
             spec: Spec) -> tuple[pd.DataFrame, pd.DataFrame]:
    """``bars`` of one instrument (index: naive local time), ``closes``: session date ->
    scheduled close, ``daily_close``: daily closes for the volatility.

    Returns (days, decisions). ``days``: gross return on equity before costs, ``traded`` (traded
    value / equity), ``units`` (size x sides / open: times dollars or points a side = cost),
    entries, long and short parts, time in the market, size, and ``ready`` (band and size exist
    at every check). ``decisions``: one row per check of a ready day."""
    size = sizes(daily_close, spec)
    history: dict[int, deque] = {}
    previous = None
    days, decisions = [], []
    opening = minutes_of(spec.open)
    for date, stamp, o, h, low, c, v in sessions_of(bars):
        close_at = closes.loc[date]
        close_min = 60 * close_at.hour + close_at.minute
        checks = check_times(opening, close_min, spec.step)
        first = o[0]
        typical = (h + low + c) / 3.0
        weight = v if spec.vwap == "volume" else np.ones_like(c)
        total, moved = np.cumsum(weight), np.cumsum(typical * weight)
        flat = np.cumsum(typical) / np.arange(1, len(c) + 1)
        length = float(size.get(date, np.nan))
        ready = previous is not None and np.isfinite(length) and all(
            len(history.get(t, ())) >= spec.lookback for t in checks)
        position, entry, since = 0, 0.0, 0
        trade = {1: [0.0, 0.0, 0.0], -1: [0.0, 0.0, 0.0]}  # pnl/open, value/open, sides/open
        entries, inside = 0, 0

        def leave(price, minute):               # called inside this session only
            nonlocal position, inside
            part = trade[position]  # noqa: B023
            part[0] += position * (price - entry) / first  # noqa: B023
            part[1] += price / first  # noqa: B023
            part[2] += 1.0 / first  # noqa: B023
            inside += minute - since  # noqa: B023
            position = 0

        for t in checks if ready else ():
            j = int(np.searchsorted(stamp, t))          # bars [0, j) are complete at t
            if j == 0:
                continue
            price = c[j - 1]
            sigma = float(np.mean(history[t]))
            upper = max(first, previous) * (1.0 + sigma)
            lower = min(first, previous) * (1.0 - sigma)
            vwap = moved[j - 1] / total[j - 1] if total[j - 1] > 0 else flat[j - 1]
            target = 1 if price > max(upper, vwap) else -1 if price < min(lower, vwap) else 0
            if spec.side == "long":
                target = max(target, 0)
            fill_time, fill = None, np.nan
            if target != position and j < len(c):
                fill_time, fill = int(stamp[j]), o[j]
                if position:
                    leave(fill, fill_time)
                if target:
                    position, entry, since = target, fill, fill_time
                    entries += 1
                    trade[target][1] += fill / first
                    trade[target][2] += 1.0 / first
            decisions.append((date, t, target, position, length, fill_time, fill))
        if position:
            leave(c[-1], close_min)

        k = length if ready else 0.0
        parts = {side: [k * x for x in trade[side]] for side in (1, -1)}
        days.append((date, ready, length, parts[1][0] + parts[-1][0],
                     parts[1][1] + parts[-1][1], parts[1][2] + parts[-1][2], entries,
                     parts[1][0], parts[-1][0], parts[1][1], parts[-1][1],
                     parts[1][2], parts[-1][2], inside / (close_min - opening)))
        for t in check_times(opening, close_min, spec.step):
            j = int(np.searchsorted(stamp, t - 1))
            if j < len(stamp) and stamp[j] == t - 1:    # only sessions that have the minute
                history.setdefault(t, deque(maxlen=spec.lookback)).append(abs(c[j] / first - 1.0))
        previous = c[-1]
    days = pd.DataFrame(days, columns=[
        "date", "ready", "size", "gross", "traded", "units", "entries", "long_gross",
        "short_gross", "long_traded", "short_traded", "long_units", "short_units",
        "time_in"]).set_index("date")
    days["exposure"] = days["size"].fillna(0.0) * days["time_in"]
    decisions = pd.DataFrame(decisions, columns=["date", "check", "target", "position", "size",
                                                 "fill_time", "fill"])
    return days, decisions
