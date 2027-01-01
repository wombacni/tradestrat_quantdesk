"""momentum-r12 workshop, step A, the breaking look: does any leg of the dollar's day bring more
before cost than its round trip costs, in the learning years after 2013? Legs, signs and line stand
on the round page, section 4, written before this was run. Learning part only, bid bars, bp.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_bars import STORE
from r12_lab import FRA, LARGE, LDN, NY, TYO, against_dollar, costs, days, look, window

FIXED = {
    "1 until Tokyo, sold": (-1, ("19:00", NY, -1), ("09:55", TYO)),
    "2 Tokyo to Europe, bought": (1, ("09:55", TYO), ("08:00", FRA)),
    "3 morning to 14:15, sold": (-1, ("08:00", FRA), ("14:15", FRA)),
    "4 after London, bought": (1, ("16:00", LDN), ("16:45", NY)),
}
RATE_LEGS = {
    "5 high rates by night, sold": (-1, ("19:00", NY, -1), ("07:00", NY)),
    "6 high rates by day, bought": (1, ("07:00", NY), ("16:45", NY)),
}
GROUPS = {
    "basket": LARGE,
    "euro, franc": ["EURUSD", "USDCHF"],
    "Australian, Canadian": ["AUDUSD", "USDCAD"],
}
AREA = {"EURUSD": "XM", "USDCHF": "CH", "AUDUSD": "AU", "USDCAD": "CA"}
PERIODS = {
    "2014, 16, 18, 21": [2014, 2016, 2018, 2021],
    "2009, 11, 13": [2009, 2011, 2013],
    "2000 to 2007": [2000, 2002, 2004, 2007],
}


def lead(d: pd.DatetimeIndex) -> pd.DataFrame:
    """Central bank's rate less America's, last known at the end of the month before."""
    r = pd.read_parquet(STORE / "bis_policy_rates/clean/policy_monthly.parquet")
    r = r[r.area.isin([*AREA.values(), "US"])]
    r = r.pivot_table(index="date", columns="area", values="rate")
    at = r.reindex(r.index.union(d - pd.Timedelta(days=1))).ffill()
    at = at.reindex(d - pd.Timedelta(days=1)).set_axis(d)
    # the figure dated at a month's end may be used from the next day on
    return pd.DataFrame({n: at[a] - at["US"] for n, a in AREA.items()})


def leg(name: str, group: list[str], d: pd.DatetimeIndex) -> pd.Series:
    """Daily return of a leg in bp, before cost, in the direction fixed on the page."""
    sign, a, b = (FIXED | RATE_LEGS)[name]
    w = against_dollar(window(group, a, b, d))
    if name in FIXED:
        return sign * w.mean(axis=1, skipna=False)
    x = lead(d)[group]
    x = x.sub(x.mean(axis=1), axis=0)
    x = x.div(x.abs().sum(axis=1).replace(0, np.nan), axis=0) * 2  # one unit long, one short
    return sign * (x * w).sum(axis=1, min_count=len(group))


def main() -> None:
    d = days()
    price = costs()
    for name in FIXED | RATE_LEGS:
        rows = []
        for g, group in GROUPS.items():
            r = leg(name, group, d).dropna()
            cost = price.loc[group].round_trip_bp.mean() * (1 if name in FIXED else 2)
            for p, years in PERIODS.items():
                x = r[r.index.year.isin(years)]
                m, se = x.mean(), x.std() / np.sqrt(len(x))
                rows.append((g, p, len(x), m, se, m / se, x.std(), cost, (m - cost) / se))
        t = pd.DataFrame(
            rows,
            columns=[
                "group",
                "years",
                "days",
                "bp",
                "error",
                "t",
                "swing",
                "cost",
                "cost off, in errors",
            ],
        ).round(2)
        print(f"\n== {name}\n{t.to_string(index=False)}")
        m = t.iloc[0]
        passed = m.bp > m.cost and m.t >= 1.28
        each = leg(name, LARGE, d).dropna()
        each = each.groupby(each.index.year).mean().round(1)
        print("by year:", " ".join(f"{y} {v}" for y, v in each.items()))
        print("PASSES" if passed else "does not pass")
        look("breaking look", name, "EUR CHF AUD CAD against the dollar",
             f"after 2013 basket {m.bp} (error {m.error}, cost {m.cost}) "
             f"{'passes' if passed else 'does not pass'}", 3)  # fmt: skip


if __name__ == "__main__":
    main()
