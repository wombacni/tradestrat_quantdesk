"""Per-name quantities of the noise-band rule (pre-registration band_stocks, "Exact rule").

Everything here is a pure function of one ticker's bars, closing crosses and events. A check at
time T sees bars stamped before T; its order fills at the close of the bar stamped T or the next
one. The book (which names are held) is in ``book.py``.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "band_stocks.yaml").read_text())
RULE = CONFIG["rule"]


def minutes_of(clock: str) -> int:
    hours, mins = clock.split(":")
    return 60 * int(hours) + int(mins)


OPEN = minutes_of(RULE["open"])
OPEN_BEFORE = minutes_of(RULE["open_before"])
CHECKS = np.arange(OPEN + RULE["step_minutes"], 16 * 60 - RULE["step_minutes"] + 1,
                   RULE["step_minutes"])          # 10:00 .. 15:30
DAY_COLUMNS = ("open", "sf", "size", "exit", "exit_is_cross", "ready", "ret_cc", "ret_oc")
CHECK_COLUMNS = ("k", "long", "short", "strength_long", "strength_short", "fresh", "fill",
                 "fill_min")


def build_name(bars: pd.DataFrame, crosses: pd.Series, calendar: pd.DataFrame,
               events: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """``bars``: regular-session bars (index ts; open high low close volume split_factor
    segment), split-adjusted. ``crosses``: date -> closing cross (adjusted), NaN or absent =
    the last regular bar is used. ``calendar``: date -> ``close`` (timestamp). ``events``: date
    -> factor of a distribution that is not in the prices (the close before is divided by it).

    Returns (days, checks), both indexed by date."""
    n_k = len(CHECKS)
    lookback, max_age = RULE["lookback"], RULE["max_age"]
    index = pd.DatetimeIndex(bars.index)
    if not (index.is_monotonic_increasing and index.is_unique):
        raise ValueError("bars must be sorted by time without duplicates")
    date = index.normalize()
    stamp = np.asarray(index.hour * 60 + index.minute)
    o, h, low, c, v = (bars[f].to_numpy(dtype=float)
                       for f in ("open", "high", "low", "close", "volume"))
    sf = bars["split_factor"].to_numpy(dtype=float)
    segment = bars["segment"].to_numpy()
    cuts = np.flatnonzero(np.r_[True, date[1:] != date[:-1], True])
    position = {d: i for i, d in enumerate(pd.DatetimeIndex(calendar.index))}
    close_minute = {d: 60 * t.hour + t.minute for d, t in calendar["close"].items()}

    move = np.full((n_k, lookback), np.nan)       # the last `lookback` moves per check time
    when = np.full((n_k, lookback), -10**9)
    count = np.zeros(n_k, dtype=int)
    returns: list[float] = []
    previous = None                               # (calendar position, segment, close)
    current_segment = None
    days, checks, check_dates = [], [], []
    for a, b in zip(cuts[:-1], cuts[1:], strict=True):
        day = date[a]
        if day not in position:
            continue
        i, seg = position[day], segment[a]
        if seg != current_segment:                # another company: forget everything
            count[:] = 0
            returns, previous, current_segment = [], None, seg
        st, op, cl = stamp[a:b], o[a:b], c[a:b]
        first = op[0]
        ok_open = st[0] < OPEN_BEFORE
        factor = float(events.get(day, 1.0))
        adjacent = previous is not None and previous[0] == i - 1
        prev = previous[2] / factor if adjacent else np.nan
        size = np.nan
        if len(returns) >= RULE["vol_days"]:
            vol = float(np.std(returns[-RULE["vol_days"]:], ddof=1))
            size = RULE["cap"] if vol == 0 else min(RULE["cap"], RULE["target_vol"] / vol)
        close_min = close_minute[day]
        used = CHECKS <= close_min - RULE["step_minutes"]
        times = CHECKS[used]

        full = (count[used] >= lookback) & (when[used].min(axis=1) >= i - max_age)
        sigma = np.where(full, np.nan_to_num(move[used]).mean(axis=1), np.nan)
        j = np.searchsorted(st, times)            # bars [0, j) are complete at the check
        seen = j > 0
        last = np.maximum(j - 1, 0)
        price = cl[last]
        fresh = seen & (st[last] >= times - RULE["stale_minutes"])
        typical = (h[a:b] + low[a:b] + cl) / 3.0
        total, moved = np.cumsum(v[a:b]), np.cumsum(typical * v[a:b])
        flat = np.cumsum(typical) / np.arange(1, len(cl) + 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            vwap = np.where(total[last] > 0, moved[last] / total[last], flat[last])
            usable = seen & ok_open & np.isfinite(prev) & (sigma > 0)
            upper = max(first, prev) * (1.0 + sigma)
            lower = min(first, prev) * (1.0 - sigma)
            long_ = usable & (price > np.maximum(upper, vwap))
            short = usable & (price < np.minimum(lower, vwap))
            strong_long = (price / max(first, prev) - 1.0) / sigma
            strong_short = (1.0 - price / min(first, prev)) / sigma
        has_fill = j < len(st)
        at = np.minimum(j, len(st) - 1)
        fill = np.where(has_fill, cl[at], np.nan)
        fill_min = np.where(has_fill, st[at] + 1, close_min)     # known when the bar ends
        k = np.arange(n_k)[used]
        for m in np.flatnonzero(seen):
            check_dates.append(day)
            checks.append((k[m], long_[m], short[m], strong_long[m], strong_short[m], fresh[m],
                           fill[m], fill_min[m]))

        cross = float(crosses.get(day, np.nan))
        is_cross = np.isfinite(cross)
        exit_price = cross if is_cross else cl[-1]
        ready = bool(ok_open and np.isfinite(prev) and np.isfinite(size) and full.all())
        ret_cc = exit_price / prev - 1.0 if np.isfinite(prev) else np.nan
        days.append((day, first, sf[a], size, exit_price, is_cross, ready, ret_cc,
                     exit_price / first - 1.0))

        # ---- only now does today enter the history
        have = np.searchsorted(st, CHECKS - 1)
        have_c = np.minimum(have, len(st) - 1)
        has = st[have_c] == CHECKS - 1
        for m in np.flatnonzero(has):
            slot = count[m] % lookback
            move[m, slot] = abs(cl[have_c[m]] / first - 1.0)
            when[m, slot] = i
            count[m] += 1
        if previous is not None:
            returns.append(exit_price * factor / previous[2] - 1.0)
            del returns[:-RULE["vol_days"]]
        previous = (i, seg, exit_price)

    days = pd.DataFrame(days, columns=["date", *DAY_COLUMNS]).set_index("date")
    checks = pd.DataFrame(checks, columns=list(CHECK_COLUMNS),
                          index=pd.DatetimeIndex(check_dates, name="date"))
    return days, checks
