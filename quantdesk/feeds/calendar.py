"""Exchange sessions without a dependency: holidays and early closes for the markets we use.

XNYS (NYSE), XETR (Xetra), XLON (LSE), XTKS (Tokyo), FX/CME (24 h, Sun 22:00 to Fri 22:00 UTC) and
TARGET2 for ECB publications. Rules are the standing ones; one-off closures (state funerals) are not
modelled. Weekday-only is the fallback for an unknown MIC.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

TZ = {"XNYS": "America/New_York", "ARCX": "America/New_York", "XNMS": "America/New_York",
      "XETR": "Europe/Berlin", "XLON": "Europe/London", "XTKS": "Asia/Tokyo",
      "FX": "UTC", "CME": "UTC", "TARGET": "Europe/Berlin"}
HOURS = {"XNYS": (time(9, 30), time(16, 0)), "ARCX": (time(9, 30), time(16, 0)),
         "XNMS": (time(9, 30), time(16, 0)), "XETR": (time(9, 0), time(17, 30)),
         "XLON": (time(8, 0), time(16, 30)), "XTKS": (time(9, 0), time(15, 0))}
US = ("XNYS", "ARCX", "XNMS")


def tz_of(mic: str) -> str:
    return TZ.get(mic, "UTC")


def easter(y: int) -> date:
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    el = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 19 * el) // 433
    n = (h + el - 7 * m + 90) // 25
    p = (h + el - 7 * m + 33 * n + 19) % 32
    return date(y, n, p)


def _nth_weekday(y: int, m: int, wd: int, n: int) -> date:
    d = date(y, m, 1)
    d += timedelta(days=(wd - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _last_weekday(y: int, m: int, wd: int) -> date:
    d = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - wd) % 7)


def _observed(d: date) -> date | None:
    """NYSE: Saturday holidays are not moved back to Friday for New Year (skipped), else Fri/Mon."""
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def holidays(mic: str, y: int) -> set[date]:
    if mic in US:
        h = {_nth_weekday(y, 1, 0, 3), _nth_weekday(y, 2, 0, 3), easter(y) - timedelta(days=2),
             _last_weekday(y, 5, 0), _nth_weekday(y, 9, 0, 1), _nth_weekday(y, 11, 3, 4)}
        fixed = [(7, 4), (12, 25)] + ([(6, 19)] if y >= 2022 else [])   # first closed 20 Jun 2022
        for md in fixed:
            o = _observed(date(y, *md))
            if o:
                h.add(o)
        ny = date(y, 1, 1)                       # a Saturday 1 Jan is not observed on 31 Dec
        if ny.weekday() != 5:
            h.add(_observed(ny))
        return h
    if mic in ("XETR", "TARGET"):
        e = easter(y)
        h = {date(y, 1, 1), e - timedelta(days=2), e + timedelta(days=1), date(y, 5, 1),
             date(y, 12, 25), date(y, 12, 26)}
        if mic == "XETR":
            h |= {date(y, 12, 24), date(y, 12, 31)}
        return h
    if mic == "XLON":
        e = easter(y)
        h = {e - timedelta(days=2), e + timedelta(days=1), _nth_weekday(y, 5, 0, 1),
             _last_weekday(y, 5, 0), _last_weekday(y, 8, 0)}
        ny = date(y, 1, 1)
        h.add(ny if ny.weekday() < 5 else ny + timedelta(days=(7 - ny.weekday())))
        xmas, box = date(y, 12, 25), date(y, 12, 26)
        if xmas.weekday() < 5:
            h.add(xmas)
            h.add(box if box.weekday() < 5 else box + timedelta(days=2))
        elif xmas.weekday() == 5:
            h |= {date(y, 12, 27), date(y, 12, 28)}
        else:
            h |= {date(y, 12, 26), date(y, 12, 27)}
        return h
    if mic == "XTKS":
        return {date(y, 1, 1), date(y, 1, 2), date(y, 1, 3), date(y, 12, 31)}
    if mic in ("FX", "CME"):
        return {date(y, 1, 1), date(y, 12, 25)}
    return set()


def _early_close(mic: str, d: date) -> time | None:
    if mic in US:
        if d == _nth_weekday(d.year, 11, 3, 4) + timedelta(days=1):
            return time(13, 0)
        if d.month == 12 and d.day == 24 and d.weekday() < 5:
            return time(13, 0)
        if d.month == 7 and d.day == 3 and d.weekday() < 4:
            return time(13, 0)
    return None


def is_session(mic: str, d: date) -> bool:
    if mic in ("FX", "CME"):
        return d.weekday() < 5 and d not in holidays(mic, d.year)
    return d.weekday() < 5 and d not in holidays(mic, d.year)


def session(mic: str, d: date) -> tuple[pd.Timestamp, pd.Timestamp] | None:
    """(open, close) in UTC for the trading date, or None when closed."""
    if not is_session(mic, d):
        return None
    if mic in ("FX", "CME"):
        prev = d - timedelta(days=1)
        o = datetime.combine(prev, time(22, 0), ZoneInfo("UTC"))
        return pd.Timestamp(o), pd.Timestamp(datetime.combine(d, time(22, 0), ZoneInfo("UTC")))
    if mic not in HOURS:
        o, c = time(0, 0), time(23, 59)
    else:
        o, c = HOURS[mic]
        c = _early_close(mic, d) or c
    z = ZoneInfo(tz_of(mic))
    return (pd.Timestamp(datetime.combine(d, o, z)).tz_convert("UTC"),
            pd.Timestamp(datetime.combine(d, c, z)).tz_convert("UTC"))


def is_open(mic: str, ts) -> bool:
    ts = pd.Timestamp(ts)
    ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
    if mic in ("FX", "CME"):                      # Sun 22:00 to Fri 22:00 UTC, minus 25 Dec / 1 Jan
        wd, hr = ts.weekday(), ts.hour
        if (wd == 5) or (wd == 4 and hr >= 22) or (wd == 6 and hr < 22):
            return False
        return ts.date() not in holidays("FX", ts.year)
    lo = ts.tz_convert(tz_of(mic)).date()
    s = session(mic, lo)
    return bool(s and s[0] <= ts < s[1])


def last_session(mic: str, ts) -> date:
    """Most recent trading date whose session has opened at ``ts``."""
    ts = pd.Timestamp(ts)
    ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
    d = ts.tz_convert(tz_of(mic)).date()
    for _ in range(14):
        s = session(mic, d)
        if s and s[0] <= ts:
            return d
        d -= timedelta(days=1)
    return d


def session_closed(mic: str, ts) -> bool:
    """True when ``last_session`` has finished (the close print is final-ish)."""
    d = last_session(mic, ts)
    s = session(mic, d)
    return bool(s and pd.Timestamp(ts).tz_convert("UTC") >= s[1])


def any_open(mics, ts) -> bool:
    return any(is_open(m, ts) for m in mics)


def fx_session_date(ts) -> date:
    """Trading date of an FX quote: the London calendar date, a weekend quote counts as Monday.

    Vendors label the hours after 17:00 New York differently (Twelve Data already uses the next
    day, Yahoo's daily bars the London date), so the label is derived from the timestamp. The
    history comes from Yahoo and uses the same dates."""
    t = pd.Timestamp(ts)
    d = (t.tz_localize("UTC") if t.tzinfo is None else t).tz_convert("Europe/London")
    return (d + pd.Timedelta(days=7 - d.day_of_week if d.day_of_week >= 5 else 0)).date()
