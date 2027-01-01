"""momentum-r12 workshop, step B: is the fall of euro and franc in Europe's morning a cause or an
accident? Fifteen looks and the line stand on the round page, section 4 B, written before the run.
Return of the foreign currency SOLD against the dollar, bp, before cost; learning part only.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_lab import FRA, NY, against_dollar, days, look, window

PAIR = ["EURUSD", "USDCHF"]
LATE = [2014, 2016, 2018, 2021]


def sold(names: list[str], a: tuple, b: tuple) -> pd.Series:
    w = against_dollar(window(names, a, b, days()))
    return -w.mean(axis=1, skipna=False)


def less_drift(morning: pd.Series) -> pd.Series:
    """The morning less what the other fifteen and a half hours of the day bring in its length."""
    whole = sold(PAIR, ("19:00", NY, -1), ("16:45", NY))
    return morning - (whole - morning) * 6.25 / 15.5


def show(number: str, what: str, x: pd.Series) -> None:
    out = []
    for label, pick in (
        ("after 2013", x.index.year.isin(LATE)),
        ("before", ~x.index.year.isin(LATE)),
        ("all", x.notna()),
    ):
        y = x[pick].dropna()
        out.append(
            f"{label} {y.mean():.2f} (t {y.mean() / y.std() * np.sqrt(len(y)):.1f}, {len(y)})"
        )
    print(f"{number:>5} {what:<42}", " | ".join(out))
    look("cause of leg 3", what, "EUR CHF (14, 15: AUD, CAD) against the dollar", " | ".join(out))


def main() -> None:
    a, b = ("08:00", FRA), ("14:15", FRA)
    morning = sold(PAIR, a, b)
    show("1", "euro alone", sold(["EURUSD"], a, b))
    show("2", "franc alone", sold(["USDCHF"], a, b))
    show("3, 4", "less the drift of the other hours", less_drift(morning))
    false = {"5": ("02:00", "08:15"), "6": ("05:00", "11:15"), "7": ("11:00", "17:15"),
             "8": ("14:15", "20:30"), "9": ("08:00", "11:00"),
             "10": ("11:00", "14:15")}  # fmt: skip
    for k, (x, y) in false.items():
        show(k, f"{x} to {y} Frankfurt", sold(PAIR, (x, FRA), (y, FRA)))
    show("11", "the turn, bought 14:15 to 16:45", -sold(PAIR, b, ("16:45", FRA)))
    top = morning.quantile(0.99)
    show("12", "without the best hundredth of days", morning.where(morning < top))
    moved = [
        sold(PAIR, (x, FRA), (y, FRA))
        for x in ("07:00", "07:30", "08:00", "08:30", "09:00")
        for y in ("13:15", "13:45", "14:15", "14:45", "15:15")
    ]
    grid = pd.concat(moved, axis=1)
    show("13", "average of 25 neighbouring windows", grid.mean(axis=1, skipna=False))
    each = grid[grid.index.year.isin(LATE)].mean()
    print(
        "      the 25 after 2013: lowest, middle, highest",
        each.quantile([0, 0.5, 1]).round(2).tolist(),
    )
    syd, tor = "Australia/Sydney", "America/Toronto"
    show("14", "Australian dollar in its own hours",
         sold(["AUDUSD"], ("09:00", syd), ("16:00", syd)))  # fmt: skip
    show("15", "Canadian dollar in its own hours",
         sold(["USDCAD"], ("08:00", tor), ("16:00", tor)))  # fmt: skip


if __name__ == "__main__":
    main()
