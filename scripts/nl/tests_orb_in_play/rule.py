"""The opening-range rule and its fill simulator (pre-registration orb_in_play, "Exact rule").

``name_days`` turns the minute bars of ONE name into one row per session: what is known at 9:35
(relative volume, average true range, range, direction) and what a trade in that direction would
have done, for each way of filling. A name's trade does not depend on which other names are
chosen, so selection (``select``) is a later step that reads the 9:35 columns only.

Bars are stamped at their start; prices and volume are split-adjusted. ``MODES``:
``next``: a trigger seen in one bar is filled at the close of the next existing bar (headline);
``wide``: the same with the wider stop; ``rest``: resting stop orders, filled at the level or at
the bar's open if that is beyond it. Everything left is sold at the closing cross, or at the last
regular bar's close if there is none.
"""

from __future__ import annotations

from collections import deque
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "orb_in_play.yaml").read_text())
RULE = CONFIG["rule"]
GRID = CONFIG["grid"]
OPEN = 9 * 60 + 30
MODES = {"next": (RULE["stop_atr"], False), "wide": (CONFIG["rows"]["wide_stop_atr"], False),
         "rest": (RULE["stop_atr"], True)}
KNOWN = ["ready", "rel_volume", "atr", "range_high", "range_low", "side", "prev_close_raw",
         "atr_raw", "split_factor"]
TRADE = ["entry_time", "entry", "exit_time", "exit", "stopped", "stop"]


def trade(stamp, o, h, low, c, close_min: int, cross: float, side: int, level: float,
          atr: float, stop_atr: float, resting: bool) -> tuple | None:
    """One trade of one session: (entry minute, entry, exit minute, exit, stopped, stop) or None.

    Minutes are those of the bar that filled; an exit at the close carries ``close_min``."""
    n = len(stamp)
    first = OPEN + (CONFIG["rows"]["resting_first_minute"] if resting else RULE["range_minutes"])
    a = int(np.searchsorted(stamp, first))
    b = int(np.searchsorted(stamp, close_min - RULE["entry_last_before_close"], side="right"))
    beyond = h[a:b] > level if side > 0 else low[a:b] < level
    if not beyond.any():
        return None
    i = a + int(np.argmax(beyond))
    if resting:
        fill = max(level, o[i]) if side > 0 else min(level, o[i])
    else:
        i += 1
        if i >= n:
            return None
        fill = c[i]
    stop = fill - side * stop_atr * atr
    e = int(np.searchsorted(stamp, close_min - RULE["stop_last_before_close"], side="right"))
    hit = low[i + 1:e] <= stop if side > 0 else h[i + 1:e] >= stop
    if hit.any():
        k = i + 1 + int(np.argmax(hit))
        if resting:
            out = min(stop, o[k]) if side > 0 else max(stop, o[k])
            return int(stamp[i]), fill, int(stamp[k]), out, True, stop
        if k + 1 < n:
            return int(stamp[i]), fill, int(stamp[k + 1]), c[k + 1], True, stop
    last = cross if np.isfinite(cross) else c[-1]
    return int(stamp[i]), fill, close_min, last, False, stop


def name_days(bars: pd.DataFrame, sessions: pd.DataFrame, crosses: pd.Series,
              distributions: dict | None = None) -> pd.DataFrame:
    """One row per session with bars. ``sessions``: index date, column ``close`` (timestamp), all
    exchange sessions. ``crosses``: date -> closing cross, adjusted (NaN where none).
    ``distributions``: date -> factor by which earlier prices are divided for the true range."""
    distributions = distributions or {}
    look = RULE["lookback"]
    index = pd.DatetimeIndex(bars.index)
    if not (index.is_monotonic_increasing and index.is_unique):
        raise ValueError("bars must be sorted by time without duplicates")
    day = index.normalize()
    minute = np.asarray(index.hour * 60 + index.minute)
    values = [bars[f].to_numpy(dtype=float) for f in ("open", "high", "low", "close", "volume")]
    factor, segment = bars["split_factor"].to_numpy(float), bars["segment"].to_numpy()
    cuts = np.flatnonzero(np.r_[True, day[1:] != day[:-1], True]) if len(bars) else [0]
    place = {d: n for n, d in enumerate(sessions.index)}
    ends = [60 * t.hour + t.minute for t in sessions["close"]]
    volumes, ranges = deque(maxlen=look), deque(maxlen=look)
    before = None           # (session number, segment, last close, split factor)
    out = []
    for x, y in zip(cuts[:-1], cuts[1:], strict=True):
        date = day[x]
        if date not in place:
            raise ValueError(f"bars on {date.date()}, which is no session")
        number, close_min = place[date], ends[place[date]]
        stamp = minute[x:y]
        o, h, low, c, v = (a[x:y] for a in values)
        if before is not None and (before[0] != number - 1 or before[1] != segment[x]):
            volumes.clear()     # a missing session or another company: no look-back across it
            ranges.clear()
            before = None
        m = int(np.searchsorted(stamp, OPEN + RULE["range_minutes"]))
        opened = m > 0 and stamp[0] == OPEN
        volume = float(v[:m].sum()) if m else np.nan
        full = before is not None and len(volumes) == look and np.isfinite(volumes).all()
        row = {"date": date, "ready": False, "rel_volume": np.nan, "atr": np.nan,
               "range_high": np.nan, "range_low": np.nan, "side": 0, "prev_close_raw": np.nan,
               "atr_raw": np.nan, "split_factor": factor[x], "session_minutes": close_min - OPEN}
        if full and opened and np.mean(volumes) > 0:
            atr = float(np.mean(ranges))
            row |= {"ready": True, "rel_volume": volume / float(np.mean(volumes)), "atr": atr,
                    "range_high": float(h[:m].max()), "range_low": float(low[:m].min()),
                    "side": int(np.sign(c[m - 1] - o[0])),
                    "prev_close_raw": before[2] * before[3], "atr_raw": atr * before[3]}
        cross = float(crosses.get(date, np.nan))
        row["cross_missing"] = not np.isfinite(cross)
        for mode, (width, resting) in MODES.items():
            got = None
            if row["side"] and row["atr"] > 0:
                level = row["range_high"] if row["side"] > 0 else row["range_low"]
                got = trade(stamp, o, h, low, c, close_min, cross, row["side"], level,
                            row["atr"], width, resting)
            got = got or (np.nan, np.nan, np.nan, np.nan, False, np.nan)
            row |= {f"{mode}_{k}": w for k, w in zip(TRADE, got, strict=True)}
        out.append(row)
        top, bottom = float(h.max()), float(low.min())
        if before is not None:
            last = before[2] / distributions.get(date, 1.0)
            top, bottom = max(top, last), min(bottom, last)
        ranges.append(top - bottom)
        volumes.append(volume)
        before = (number, segment[x], float(c[-1]), factor[x])
    return pd.DataFrame(out)


def eligible(table: pd.DataFrame) -> pd.Series:
    """Members ready at 9:35 that pass the price and range floors (all known at 9:35)."""
    return (table["member"] & table["ready"] & (table["prev_close_raw"] > RULE["min_price"])
            & (table["atr_raw"] > RULE["min_atr"]))


def select(table: pd.DataFrame, max_names: int, min_rel_volume: float | None,
           least: bool = False) -> pd.DataFrame:
    """The rows of ``table`` (columns date, ticker, KNOWN, member) that get a slot: per day the
    ``max_names`` highest relative volumes at or above the floor (``least``: the lowest, no
    floor); ties in ticker order."""
    x = table[eligible(table)]
    if min_rel_volume is not None and not least:
        x = x[x["rel_volume"] >= min_rel_volume]
    x = x.sort_values(["date", "rel_volume", "ticker"], ascending=[True, least, True],
                      kind="stable")
    return x[x.groupby("date").cumcount() < max_names]


def trades_of(chosen: pd.DataFrame, mode: str = "next", sides: tuple[int, ...] = (1,)
              ) -> pd.DataFrame:
    """The filled trades of the chosen names: gross return on the money in the trade, result in
    initial risks, value traded (in units of the entry value), minutes held."""
    x = chosen[chosen["side"].isin(sides) & chosen[f"{mode}_entry"].notna()]
    entry, exit_ = x[f"{mode}_entry"], x[f"{mode}_exit"]
    move = x["side"] * (exit_ - entry)
    risk = MODES[mode][0] * x["atr"]
    return pd.DataFrame({
        "date": x["date"], "ticker": x["ticker"], "side": x["side"], "gross": move / entry,
        "risks": move / risk, "traded": 1.0 + exit_ / entry,
        "minutes": x[f"{mode}_exit_time"] - x[f"{mode}_entry_time"],
        "share_of_session": (x[f"{mode}_exit_time"] - x[f"{mode}_entry_time"])
        / x["session_minutes"],
        "stopped": x[f"{mode}_stopped"].astype(bool), "entry_raw": entry * x["split_factor"],
        "exit_raw": exit_ * x["split_factor"],
        "level_raw": np.where(x["side"] > 0, x["range_high"], x["range_low"]) * x["split_factor"],
        "cross_missing": x["cross_missing"] & ~x[f"{mode}_stopped"].astype(bool)})
