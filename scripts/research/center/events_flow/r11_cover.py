"""events_flow-r11: which days of 2022 to October 2026 have no bar at 3:00 or 9:55 Tokyo time?

ONLY THE TIMES of the bars are loaded (the first column and no other), so no price can be seen.
The same count on 2021, an open year, stands beside it.
"""

from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r11_bars import FOLDER
from r11_calendar import calendar

NEW = FOLDER.parent / "ef_fx_minutes_now"
MINUTES = {"3:00": "3h", "9:55": "9h55min"}


def stamps(path: Path) -> pd.DatetimeIndex:
    """Starts of the bars in the file's clock: column 0 alone is parsed."""
    with zipfile.ZipFile(path) as z:
        inner = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        raw = io.BytesIO(z.read(inner))
    times = pd.read_csv(raw, sep=";", header=None, usecols=[0], names=["t"], dtype=str)
    return pd.DatetimeIndex(pd.to_datetime(times.t, format="%Y%m%d %H%M%S"))


def ends_in_tokyo(stamp: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Ends of the bars, Tokyo time; the clock of the read: London less five hours."""
    there = (stamp + pd.Timedelta("5h")).tz_localize(
        "Europe/London", ambiguous="NaT", nonexistent="NaT"
    )
    end = there.tz_convert("Asia/Tokyo").tz_localize(None) + pd.Timedelta("1min")
    return end[end.notna()].sort_values().unique()


def age(ends: pd.DatetimeIndex, moments: pd.DatetimeIndex) -> np.ndarray:
    """Minutes since the last bar ended at each moment."""
    at = ends.searchsorted(moments, side="right") - 1
    good = at >= 0
    out = np.full(len(moments), np.inf)
    out[good] = (moments[good] - ends[at[good]]).total_seconds() / 60
    return out


def table() -> tuple[pd.DataFrame, pd.DatetimeIndex]:
    names = json.loads((NEW / "closed.json").read_text())["names"]
    paths = [FOLDER / "raw" / "USDJPY_M1_2021.zip"]
    paths += [NEW / "raw" / f"USDJPY_M1_{n}.zip" for n in names]
    parts = [stamps(p) for p in paths]
    ends = ends_in_tokyo(parts[0].append(parts[1:]))
    cal = calendar(2021, 2026)
    days = cal.index[(cal.index.day_of_week > 0) & (cal.index <= "2026-10-31")]
    out = pd.DataFrame({"pay": cal.pay[days]}, index=days)
    for name, clock in MINUTES.items():
        out[name] = age(ends, days + pd.Timedelta(clock))
    a = ends.searchsorted(days + pd.Timedelta("3h"), side="right")
    b = ends.searchsorted(days + pd.Timedelta("9h55min"), side="right")
    out["bars of 415"] = b - a
    return out, ends


def main() -> None:
    days, ends = table()
    late = days[["3:00", "9:55"]] > 5
    days["none"] = late.any(axis=1)
    out = []
    by = days.groupby(days.index.year)
    out.append("asked days and days without a price at 3:00, at 9:55, at either, by year")
    count = pd.DataFrame(
        {
            "asked": by.size(),
            "no 3:00": late["3:00"].groupby(days.index.year).sum(),
            "no 9:55": late["9:55"].groupby(days.index.year).sum(),
            "either": by.none.sum(),
            "payment days asked": by.pay.sum(),
            "payment days without": (days.none & days.pay).groupby(days.index.year).sum(),
            "other days without": (days.none & ~days.pay).groupby(days.index.year).sum(),
        }
    )
    out.append(count.to_string())
    gone = days[days.none].copy()
    gone["minutes since the last bar, 3:00"] = gone["3:00"].round(0)
    gone["at 9:55"] = gone["9:55"].round(0)
    show = gone.drop(columns=["3:00", "9:55", "none"])
    out.append("\nthe days without a price")
    out.append(show.to_string())
    out.append("\nby month: asked, without")
    month = days.groupby(days.index.to_period("M")).none.agg(["size", "sum"])
    out.append(month[month["sum"] > 0].T.to_string())
    files = []
    for name, clock in MINUTES.items():
        lost = days.index[late[name]]
        moment = (lost + pd.Timedelta(clock) - pd.Timedelta("1min")).tz_localize("Asia/Tokyo")
        place = moment.tz_convert("Europe/London").tz_localize(None) - pd.Timedelta("5h")
        files.append(pd.DataFrame({"file": place.strftime("%Y%m"), "pay": days.pay[lost]}))
    lost = pd.concat(files).groupby("file").pay.agg(["size", "sum"])
    lost.columns = ["days", "of them payment days"]
    out.append("\nby the month of the file in which the missing hour lies")
    out.append(lost.T.to_string())
    hours = ends[(ends.year == 2023) & (ends.day_of_week < 5)]
    full = pd.Series(1, index=hours - pd.Timedelta("1min"))
    grid = full.groupby([full.index.month, full.index.hour]).size().unstack(fill_value=0)
    weekdays = pd.Series(1, pd.bdate_range("2023-01-01", "2023-12-31"))
    grid = grid.div(weekdays.groupby(weekdays.index.month).size() * 60, axis=0)
    out.append("\n2023, Monday to Friday: share of minutes with a bar, by month and Tokyo hour, %")
    out.append((100 * grid).round(0).astype(int).to_string())
    text = "\n".join(out) + "\n"
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
