# ruff: noqa: E501
"""events_flow-r13: what does a trade cost in the hours after a large day? Ask less bid in the six month files of USDJPY ticks that fall into
learning years (2011, 2013, 2014, 2016, 2018, 2021; the other six months belong to closed years and are not opened). Spread only: no
price after a day is set against the price of the day, no move is printed.

    python r13_spread.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
from r11_ticks import months, ticks  # noqa: E402
from r13_days import BARS, LARGE, NY, marks, moves, utc  # noqa: E402

is_open = BARS.is_open

CLOCK = [("15:50", 0), ("16:40", 0), ("19:00", 0), ("20:00", 0), ("03:00", 1), ("08:30", 1), ("15:50", 1)]


def main() -> None:
    day = moves(marks("USDJPY").c)
    size = (day.move.abs() / day.usual).dropna()
    rows, over = [], []
    for month in months():
        if not is_open("USDJPY", int(month[:4])):
            continue
        t = ticks(month)
        t.index = t.index - pd.Timedelta("9h")                       # Tokyo time back to UTC
        bp = 1e4 * np.log(t.ask / t.bid)
        d = size.index[size.index.strftime("%Y-%m") == month]
        for clock, plus in CLOCK:
            for x in d:
                if plus and x.day_of_week == 4:
                    continue                                         # the next day is a Saturday
                end = utc(pd.DatetimeIndex([x]), clock, NY, plus)[0]
                part = bp[end - pd.Timedelta("5min"): end]
                if len(part):
                    rows.append((month, clock + (" next day" if plus else ""), size[x] > LARGE, part.mean(), part.quantile(.95)))
        wild = bp.groupby(bp.index.floor("5min")).mean()
        mid = np.log(t.bid).groupby(t.index.floor("5min")).last().diff().abs()
        k = mid.rank(pct=True) > .99
        over.append((month, round(wild[~k].mean(), 2), round(wild[k.reindex(wild.index, fill_value=False)].mean(), 2)))
    r = pd.DataFrame(rows, columns=["month", "at", "large", "mean", "high"])
    r["years"] = np.where(r.month < "2014", "2011, 2013", "2014 to 2021")
    print("USDJPY, ask less bid in bp, mean of the five minutes before the clock time (New York); days counted in brackets\n")
    a = r.groupby(["years", "at", "large"])["mean"].agg(["mean", "size"]).unstack()
    order = [c + (" next day" if p else "") for c, p in CLOCK]
    for y in a.index.levels[0]:
        print(y)
        for o in order:
            x = a.loc[(y, o)]
            print(f"  {o:15s} after other days {x[('mean', False)]:.2f} ({x[('size', False)]:.0f}), after large days {x[('mean', True)]:.2f} ({x[('size', True)]:.0f}), ratio {x[('mean', True)] / x[('mean', False)]:.2f}")
    print("\nratio of the means over all clock times but 19:00, by month:", {m: round(x[x.large]["mean"].mean() / x[~x.large]["mean"].mean(), 2) for m, x in r[~r["at"].str.startswith("19")].groupby("month") if x.large.any()})
    print("five-minute stretches: usual spread, spread in the wildest hundredth of them:", over)


if __name__ == "__main__":
    main()
