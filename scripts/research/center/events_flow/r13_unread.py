# ruff: noqa: E501
"""events_flow-r13: what of the ground is left alone for large days? Counted from the TIMES of the bars; no price of the closed part is parsed.

    python r13_unread.py <folder of r13_days.py table>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r13_days as D  # noqa: E402

B = D.BARS
LEGS = {"AUDUSD": ["AUDJPY", "USDJPY"], "USDCAD": ["USDJPY", "CADJPY"]}          # made from two files
CLOSED = {"currencies, same names": ["EURUSD", "USDCHF", "AUDUSD", "USDCAD"], "currencies, names withheld": ["GBPUSD", "NZDUSD", "USDNOK"],
          "indices, same names": ["JPXJPY", "AUXAUD", "ETXEUR"], "oil, same name": ["BCOUSD"], "gold, withheld": ["XAUGBP"], "small, withheld": ["USDCZK", "USDZAR"]}


def evenings(name: str, year: int) -> pd.DatetimeIndex:
    """Weekdays on which every file behind the name has a bar between 15:31 and 15:40 New York."""
    days = None
    for f in LEGS.get(name, [name]):
        if (f, year) not in HAVE:
            return pd.DatetimeIndex([])
        u = B.to_utc(B.stamps(f, year)) + pd.Timedelta("1min")
        ny = u[u.notna()].tz_localize("UTC").tz_convert(D.NY).tz_localize(None)
        m = ny.hour * 60 + ny.minute
        d = pd.DatetimeIndex(np.unique(ny[(m >= 931) & (m <= 940)].normalize()))
        days = d if days is None else days.intersection(d)
    return days[days.day_of_week < 5]


HAVE = set(B.files())


def judged(days: dict[int, pd.DatetimeIndex]) -> pd.Series:
    """Evenings that can be judged, by year: 40 days behind them, a hole of more than four days begins anew."""
    e = pd.DatetimeIndex(np.concatenate([np.asarray(x, "datetime64[ns]") for x in days.values()])).sort_values()
    run = (e.to_series().diff().dt.days > 4).cumsum()
    good = e[(run.groupby(run).cumcount() > D.LEAST).to_numpy()]
    return pd.Series(good.year).value_counts()


def main() -> None:
    t = pd.read_parquet(Path(sys.argv[1]) / "large_days.parquet")
    years = [y for y in B.HALVES["years_closed"] if y > 2003]
    rows = {}
    for g, names in CLOSED.items():
        for n in names:
            e = {y: evenings(n, y) if not (n == "ETXEUR" and y > 2018) else pd.DatetimeIndex([]) for y in years}
            rows[(g, n)] = judged(e).reindex(years).fillna(0).astype(int)
    table = pd.DataFrame(rows).T
    print("CLOSED YEARS from 2004 on: evenings with a price at 15:40 and 40 days behind them, by name and year (from the times of the bars)\n")
    print(table.to_string())
    market = D.learning()
    usable = {n: D.moves(market[n]).dropna(subset=["usual", "move"]) for n in D.GROUP}
    rate = {g: len(x) / sum(len(usable[n]) for n in x.name.unique()) for g, x in t.groupby("group")}
    print("\nlarge days among days that can be judged, learning half:", {g: round(v, 3) for g, v in rate.items()})
    print("\nEXPECTED in the closed years at the same rate:")
    for g in CLOSED:
        k = table.loc[g].to_numpy().sum()
        r = rate.get(g.split(",")[0], rate["currencies"])
        print(f"  {g:28s} {k} days, about {k * r:.0f} cases")
    y = t[t.day.dt.year >= 2004].assign(year=lambda x: x.day.dt.year)
    u = pd.DataFrame({n: x.index.year.value_counts() for n, x in usable.items()}).fillna(0)
    u, rich = u[u.index >= 2004], lambda x: x["BCOUSD"] > 60
    dates = y.groupby("year").day.nunique()
    per = {k: dates[u.index[m]].sum() / u[m].max(axis=1).sum() for k, m in (("all three", rich(u)), ("currencies alone", ~rich(u)))}
    eight = table.loc[["currencies, same names", "indices, same names", "oil, same name"]].droplevel(0).T
    one = eight[rich(eight)].max(axis=1).sum() * per["all three"] + eight[~rich(eight)].max(axis=1).sum() * per["currencies alone"]
    print(f"  separate dates, the same eight names: about {one:.0f}; the learning half has {dates.sum()}")
    print("  months of the learning cases:", t.day.dt.month.value_counts().sort_index().to_dict())


if __name__ == "__main__":
    main()
