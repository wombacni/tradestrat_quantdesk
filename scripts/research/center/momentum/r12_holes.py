"""momentum-r12: holes and clock of every file, from the times of the bars alone.

For each file: bars, minutes that stand twice, Monday-to-Friday days without a bar, hours that are
missing although the same hour is usually full, and the clock: at which minute of the file's own
clock do the weeks begin and end, apart for the weeks in which America and Europe both keep winter
time, both summer time, and the weeks between the two changes.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_bars import files, stamps, units


def season(days: pd.DatetimeIndex) -> np.ndarray:
    noon = days.normalize() + pd.Timedelta("12h")
    us, eu = (
        np.array([t.dst() != pd.Timedelta(0) for t in noon.tz_localize(z)], bool)
        for z in ("America/New_York", "Europe/London")
    )
    return np.where(us & eu, "summer", np.where(us | eu, "mixed", "winter"))


def clock(t: pd.DatetimeIndex) -> dict:
    """Usual file minute of the first and last bar around each weekend, by season."""
    gap = np.diff(t.values) > np.timedelta64(30, "h")
    out = {}
    for label, x in (("open", t[1:][gap]), ("close", t[:-1][gap])):
        kinds = season(x) if len(x) else np.array([])
        for kind in ("winter", "summer", "mixed"):
            pick = x[kinds == kind]
            if len(pick):
                minute = int(np.median(pick.hour * 60 + pick.minute))
                out[f"{label}_{kind}"] = f"{minute // 60:02d}:{minute % 60:02d}"
    return out


def grid_of(t: pd.DatetimeIndex) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Bars by day and hour of the file's clock, and the usual number (same weekday, 13 weeks)."""
    u = t.unique()
    work = pd.bdate_range(u[0].normalize(), u[-1].normalize())
    grid = pd.Series(1, index=u).groupby([u.normalize(), u.hour]).size().unstack(fill_value=0)
    grid = grid.reindex(work, fill_value=0).reindex(columns=range(24), fill_value=0)
    usual = pd.concat(
        g.rolling(13, center=True, min_periods=4).median()
        for _, g in grid.groupby(grid.index.day_of_week)
    )
    return grid, usual.sort_index()


def holes(t: pd.DatetimeIndex) -> dict:
    grid, usual = grid_of(t)
    alive = grid.sum(axis=1) > 0
    gone = ((grid < 0.2 * usual) & (usual >= 45))[alive].sum(axis=1)
    month = gone.groupby(gone.index.to_period("M")).sum()
    busy = (usual >= 20)[alive].to_numpy()
    return {
        "days_without": int((~alive).sum()),
        "hours_missing": int(gone.sum()),
        "worst_month": str(month.idxmax()) if month.max() else "",
        "its_hours": int(month.max()),
        "hours_a_day": int((usual.median() >= 20).sum()),
        "fill_pct": round(100 * grid[alive].to_numpy()[busy].mean() / 60, 1) if busy.any() else 0,
    }


def main() -> None:
    out = Path(sys.argv[1])
    done = pd.read_csv(out) if out.exists() else pd.DataFrame()
    have = set() if done.empty else set(zip(done.name, done.year, strict=True))
    rows = []
    for name, year in files():
        if (name, year) in have:
            continue
        raw = stamps(name, year)
        t = raw.sort_values()
        row = {"name": name, "year": year, "units": "+".join(units(name)), "bars": len(t)}
        row |= {"first": str(t[0])[:16], "last": str(t[-1])[:16]}
        row["twice"] = int(t.duplicated().sum())
        row["out_of_order"] = int((np.diff(raw.values) < np.timedelta64(0, "s")).sum())
        rows.append(row | holes(t) | clock(t))
    table = pd.concat([done, pd.DataFrame(rows)], ignore_index=True)
    table.sort_values(["name", "year"]).to_csv(out, index=False)
    print(len(table), "files")


if __name__ == "__main__":
    main()
