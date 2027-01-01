"""events_flow-r11: cases, days without a reading and why, and chances. To 2014 only.

Moves are used for their size over all days together (by year). No mean, no split by payment day.
"""

from __future__ import annotations

import sys
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r11_bars import bars, price_at
from r11_calendar import PAY_DAYS, calendar, working_days

LAST = 2014
WINDOWS = {"A": ("03:00", "09:55"), "B": ("07:30", "09:55"), "C": ("09:55", "12:00")}
STALE = {"03:00": "5min", "07:30": "15min", "09:55": "5min", "12:00": "5min"}


def reading(s: pd.Series, days: pd.DatetimeIndex, window: str) -> np.ndarray:
    a, b = (price_at(s, days + pd.Timedelta(c + ":00"), STALE[c]) for c in WINDOWS[window])
    return 1e4 * np.log(b / a)


def normal(x: float) -> float:
    return 0.5 * (1 + erf(x / sqrt(2)))


def main(first: int) -> None:
    s = bars("USDJPY", 2000, LAST)
    cal = calendar(2000, LAST)
    cal = cal[cal.index >= s.index[0].normalize() + pd.Timedelta(days=1)]
    for w in WINDOWS:
        use = cal[cal.index.day_of_week > 0] if w == "A" else cal
        size = pd.Series(np.abs(reading(s, use.index, w)), index=use.index)
        move = pd.Series(reading(s, use.index, w), index=use.index)
        none = use[size.isna()]
        print(f"\n== {w} {WINDOWS[w]}  days asked {len(use)}, payment days {int(use.pay.sum())}")
        print(
            "no reading, payment days by year",
            none[none.pay].groupby(none[none.pay].index.year).size().to_dict(),
        )
        print(
            "no reading, other days by year  ",
            none[~none.pay].groupby(none[~none.pay].index.year).size().to_dict(),
        )
        have = use[size.notna() & (use.index.year >= first)]
        swing = move[have.index].groupby(have.index.year).std()
        print("swing by year", swing.round(0).astype(int).to_dict())
        cells = have.groupby([have.index.year, have.index.day_of_week]).pay.agg(["sum", "size"])
        cells["other"] = cells["size"] - cells["sum"]
        cells = cells[(cells["sum"] > 0) & (cells["other"] > 0)]
        sd = swing.reindex(cells.index.get_level_values(0)).to_numpy()
        weight = cells["sum"] / cells["sum"].sum()
        error = sqrt(float((weight**2 * sd**2 * (1 / cells["sum"] + 1 / cells["other"])).sum()))
        print(
            f"from {first}: payment days {int(cells['sum'].sum())}, "
            f"other {int(cells['other'].sum())}, expected error of the extra {error:.2f}"
        )
        for true in (0.6, 2.5, 3.5, 5.0, 7.0):
            need = max(2.0 * error, 3.0)
            print(
                f"   true extra {true}: chance of 2 errors {100 * normal(true / error - 2):.0f}, "
                f"of 2 errors and 3.0 {100 * normal((true - need) / error):.0f}"
            )
    due = [
        pd.Timestamp(m.year, m.month, n)
        for m in pd.period_range("2000-07", f"{LAST}-12", freq="M")
        for n in PAY_DAYS
        if n <= m.days_in_month
    ]
    work = set(working_days(2000, LAST))
    quiet = pd.DatetimeIndex([d for d in due if d not in work and d.day_of_week < 5])
    print(
        "\npayment dates on a Japanese holiday, Tuesday to Friday:",
        int((quiet.day_of_week > 0).sum()),
        "with reading A",
        int(np.isfinite(reading(s, quiet[quiet.day_of_week > 0], "A")).sum()),
    )


if __name__ == "__main__":
    main(int(sys.argv[1]))
