# ruff: noqa: E501, UP031
"""momentum-r13: how often do the instruments of the minute ground make a large move, and what would a
single case have to pay? Sizes and dates of the moves only. Nothing that comes after a move is computed.

Learning part of round 12 only (``r12_lab.marks`` refuses the rest).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_lab import ABROAD, LARGE, NY, marks

SMALL = ["USDMXN", "USDSEK", "USDPLN", "USDHUF", "USDSGD", "USDTRY"]
GROUPS = {
    "large currencies": LARGE,
    "small currencies": SMALL,
    "indices abroad": ABROAD,
    "oil": ["BCOUSD"],
}


def closes(name: str) -> pd.Series:
    """Level at 16:30 New York on week days, log."""
    c = marks(name).c.dropna()
    ny = c.index.tz_localize("UTC").tz_convert(NY)
    c = pd.Series(c.to_numpy(), index=ny)
    c = c[(ny.hour == 16) & (ny.minute <= 30)]
    return c.groupby(c.index.normalize().tz_localize(None)).last()


def weekend(name: str) -> pd.DataFrame:
    """Gap from Friday 16:30 to Sunday 19:00 New York, against the usual day's move of the 60 days before."""
    day = closes(name)
    usual = day.diff().abs().rolling(60, min_periods=40).mean()
    c = marks(name).c.dropna()
    ny = c.index.tz_localize("UTC").tz_convert(NY).tz_localize(None)
    s = pd.Series(c.to_numpy(), index=ny)
    s = s[(ny.day_of_week == 6) & (ny.hour == 19) & (ny.minute <= 30)]
    sunday = s.groupby(s.index.normalize()).first()
    friday = day[day.index.day_of_week == 4]
    friday.index = friday.index + pd.Timedelta(days=2)
    t = pd.DataFrame({"gap": sunday - friday})
    t["usual"] = usual[usual.index.day_of_week == 4].set_axis(
        usual[usual.index.day_of_week == 4].index + pd.Timedelta(days=2)
    )
    return t.dropna()


def large_days(name: str) -> pd.DataFrame:
    day = closes(name)
    move = day.diff()
    usual = move.abs().rolling(60, min_periods=40).mean().shift(1)
    return pd.DataFrame({"gap": move, "usual": usual}).dropna()


def main() -> None:
    for what, f in (("weekend gap", weekend), ("day's move", large_days)):
        print(f"\n== {what}, learning years; 'usual' = mean move of a day in the 60 days before")
        for group, names in GROUPS.items():
            got = []
            for n in names:
                try:
                    got.append(f(n).assign(name=n))
                except Exception as e:  # a pair that is not among the files
                    print("  left out:", n, type(e).__name__)
            if not got:
                continue
            t = pd.concat(got)
            t["size"] = t.gap.abs() / t.usual
            years = t.index.year.nunique()
            line = [
                f"{group:17s} {t.name.nunique()} names, {years} years, usual day {1e4 * t.usual.median():.0f} bp, middle move {1e4 * t.gap.abs().median():.1f} bp"
            ]
            for cut in (0.5, 1, 2, 3, 4):
                x = t[t["size"] > cut]
                line.append(
                    f"over {cut}: {len(x) / years:.0f} a year on {x.index.normalize().nunique() / years:.0f} dates, middle size {1e4 * x.gap.abs().median():.0f} bp"
                    if len(x)
                    else f"over {cut}: none"
                )
            print("; ".join(line))


if __name__ == "__main__":
    main()
