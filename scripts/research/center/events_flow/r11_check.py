"""events_flow-r11: are the minute bars sound? Clock, gaps, level by day, swings of the windows.

No signed return of any day or group is printed: only sizes of moves over ALL days together.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r11_bars import bars, price_at
from r11_calendar import calendar

WINDOWS = {
    "A 3:00-9:55": ("03:00", "09:55"),
    "B 7:30-9:55": ("07:30", "09:55"),
    "C 9:55-12:00": ("09:55", "12:00"),
}


def moment(days: pd.DatetimeIndex, clock: str) -> pd.DatetimeIndex:
    return days + pd.Timedelta(clock + ":00")


def clock_test(s: pd.Series) -> None:
    """Mean size of a one-minute move by minute; the US figures of 8:30 New York must jump."""
    step = (np.log(s).diff().abs() * 1e4)[
        pd.Series(s.index).diff().eq(pd.Timedelta("1min")).to_numpy()
    ]
    utc = step.index - pd.Timedelta(hours=9) - pd.Timedelta(minutes=1)  # start of the bar
    ny = utc.tz_localize("UTC").tz_convert("America/New_York")
    summer = (ny.tz_localize(None) - utc) == pd.Timedelta(hours=-4)
    minute = ny.hour * 60 + ny.minute
    for half, pick in (("summer", summer), ("winter", ~summer)):
        part = step[pick].groupby(np.asarray(minute)[pick]).mean()
        noon = part.loc[8 * 60 : 9 * 60 + 15]
        print(
            f"  {half}: largest New York minute 8:00-9:15 {divmod(noon.idxmax(), 60)}, "
            f"{noon.max():.2f} against usual {noon.median():.2f}"
        )
    tokyo = step.index - pd.Timedelta(minutes=1)
    tm = tokyo.hour * 60 + tokyo.minute
    for half, pick in (("summer", summer), ("winter", ~summer)):
        part = step[pick].groupby(np.asarray(tm)[pick]).mean().loc[9 * 60 + 30 : 10 * 60 + 20]
        top = part.sort_values(ascending=False).head(3)
        print(
            f"  {half}: largest Tokyo minutes 9:30-10:20",
            {f"{k // 60}:{k % 60:02d}": round(v, 2) for k, v in top.items()},
            "usual",
            round(part.median(), 2),
        )


def main(pair: str, first: int, last: int) -> None:
    s = bars(pair, first, last)
    days = calendar().index
    days = days[(days.year >= first) & (days.year <= last)]
    print(pair, first, last, "bars", len(s), "first", s.index[0], "last", s.index[-1])
    clock_test(s)
    rows = {}
    for year, group in days.groupby(days.year).items():
        row = {"days": len(group)}
        morning = s[(s.index.year == year) & (s.index.hour == 9)]
        row["bars 9:00-9:59 a day"] = round(len(morning) / len(group), 1)
        for name, (a, b) in WINDOWS.items():
            use = group[group.day_of_week > 0] if name.startswith("A") else group
            move = 1e4 * np.log(price_at(s, moment(use, b)) / price_at(s, moment(use, a)))
            row["no " + name[0]] = int(np.isnan(move).sum())
            row["swing " + name[0]] = round(float(np.nanstd(move)), 1)
        rows[year] = row
    print(pd.DataFrame(rows).T.to_string())
    level(pair, s, first, last)


def level(pair: str, s: pd.Series, first: int, last: int) -> None:
    fred = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "ext/fx_rates/clean/fred.parquet")
    code = {"USDJPY": "DEXJPUS", "EURUSD": "DEXUSEU", "GBPUSD": "DEXUSUK", "AUDUSD": "DEXUSAL"}[
        pair
    ]
    f = fred[fred.series == code].value
    f.index = pd.DatetimeIndex(f.index)
    f = f[(f.index.year >= first) & (f.index.year <= last)].dropna()
    noon = (
        (f.index + pd.Timedelta(hours=12))
        .tz_localize("America/New_York")
        .tz_convert("Asia/Tokyo")
        .tz_localize(None)
    )
    gap = pd.Series(1e4 * np.log(price_at(s, noon) / f.to_numpy()), index=f.index)
    out = gap.groupby(gap.index.year).agg(
        [
            "count",
            "median",
            lambda x: x.abs().median(),
            lambda x: x.abs().quantile(0.99),
            lambda x: x.abs().max(),
        ]
    )
    out.columns = ["days", "middle gap", "middle size", "99 of 100 under", "largest"]
    print("noon New York against the Federal Reserve's rate, hundredths of a per cent")
    print(out.round(1).to_string())
    print("worst:", gap.abs().sort_values(ascending=False).head(6).round(0).to_dict())


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
